#!/usr/bin/env python
"""CLI del skill pc-crm-salesforce-demo-automotive-builder.

Carga un escenario de demo descripto en JSON (ver references/scenario-format.md) contra una
org de Salesforce, de forma revisable (preflight), re-ejecutable (estado por org) y
reversible (teardown).

  python demo.py preflight <escenario.json> --org <alias> [--phase X] [--anchor YYYY-MM-DD]
  python demo.py run       <escenario.json> --org <alias> [--phase X] [--anchor YYYY-MM-DD] [--dry-run]
  python demo.py refresh   <escenario.json> --org <alias> --anchor YYYY-MM-DD   (corre las fechas)
  python demo.py teardown  <escenario.json> --org <alias> [--dry-run]
  python demo.py status    <escenario.json> --org <alias>

El estado queda junto al escenario: <escenario>.<org>.state.json. La cache de describes en
.sfcache/<org>/.
"""
import argparse
import base64
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_APEX_CHARS = 30000          # tamano maximo por lote de Apex anonimo (margen sobre ~32k)
COUNTRY_NAMES = {'AR': 'Argentina', 'CL': 'Chile', 'MX': 'Mexico', 'GT': 'Guatemala', 'CO': 'Colombia',
                 'PE': 'Peru', 'UY': 'Uruguay', 'PY': 'Paraguay', 'BO': 'Bolivia', 'EC': 'Ecuador',
                 'BR': 'Brazil', 'US': 'United States', 'ES': 'Spain', 'CR': 'Costa Rica', 'PA': 'Panama'}
TEARDOWN_PREP = {'Order': {'Status': 'Draft'}}
# Objetos que no se actualizan al re-ejecutar (VersionData no se puede reescribir en un ContentVersion)
NO_RERUN_UPDATE = {'ContentVersion', 'OpportunityLineItem'}  # OLI: no se edita si la Opp esta sincronizada con una Quote
# El describe los marca obligatorios pero la plataforma los completa sola (validado 2026-10-06)
AUTO_FILLED = {'ContentVersion': {'ContentDocumentId'}, 'Case': {'BusinessHoursId'},
               'Entitlement': {'BusinessHoursId'}, 'WorkOrder': {'BusinessHoursId'}}
TYPE_MAP = {'date': 'date', 'datetime': 'datetime', 'double': 'decimal', 'currency': 'decimal',
            'percent': 'decimal', 'int': 'int', 'boolean': 'bool', 'base64': 'base64'}

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')


# ---------------------------------------------------------------- sf CLI helpers
def sf(cmd):
    """Run an sf command with --json; return the parsed dict (never raises on CLI errors)."""
    p = subprocess.run('sf ' + cmd + ' --json', shell=True, capture_output=True)
    out = p.stdout.decode('utf-8', errors='replace')
    i = out.find('{')
    if i < 0:
        return {'status': 1, 'message': (out + p.stderr.decode('utf-8', errors='replace')).strip()[:500]}
    try:
        return json.loads(out[i:])
    except ValueError as e:
        return {'status': 1, 'message': 'JSON ilegible del CLI: %s' % e}


def query(org, soql):
    r = sf('data query -o %s -q "%s"' % (org, soql.replace('"', '\\"')))
    if r.get('status') != 0:
        raise RuntimeError('SOQL fallo (%s): %s' % (soql, r.get('message')))
    return r['result']['records']


class Describes:
    def __init__(self, org, cache_dir):
        self.org, self.dir, self.mem = org, os.path.join(cache_dir, org), {}
        os.makedirs(self.dir, exist_ok=True)

    def get(self, sobject):
        if sobject in self.mem:
            return self.mem[sobject]
        path = os.path.join(self.dir, sobject + '.json')
        d = None
        if os.path.exists(path):
            d = json.load(open(path, encoding='utf-8'))
        else:
            r = sf('sobject describe -s %s -o %s' % (sobject, self.org))
            if r.get('status') == 0:
                res = r['result']
                d = {'fields': {f['name']: {
                    'type': f['type'], 'createable': f['createable'], 'updateable': f['updateable'],
                    'nillable': f['nillable'], 'defaulted': f['defaultedOnCreate'],
                    'restricted': f.get('restrictedPicklist', False),
                    'values': [v['value'] for v in (f.get('picklistValues') or []) if v.get('active')]}
                    for f in res['fields']}, 'createable': res['createable']}
                json.dump(d, open(path, 'w', encoding='utf-8'))
        self.mem[sobject] = d
        return d


# ---------------------------------------------------------------- scenario resolution
class Ctx:
    def __init__(self, scen, org, anchor, desc, state):
        self.scen, self.org, self.desc, self.state = scen, org, desc, state
        self.anchor = anchor
        self.tz = scen.get('timezone')
        self.offset = scen.get('utc_offset')            # fallback "-03:00" si no hay tzdata
        self.consts = {}
        self.rts = None
        self.errors, self.warnings, self.notes = [], [], []
        self.absent = {}                                   # campos opcionales ausentes, por objeto
        self.skipped_objs = {}                             # objetos opcionales ausentes -> cantidad
        self.optional_refs = {}                            # key -> campos '?' con @referencia (se omiten si no resuelven)

    def org_cfg(self):
        return (self.scen.get('orgs') or {}).get(self.org, {})

    def const(self, name):
        if name in self.consts:
            return self.consts[name]
        spec = dict(self.scen.get('constants', {}))
        spec.update(self.org_cfg().get('constants', {}))
        if name not in spec:
            raise KeyError('constante $c:%s no definida' % name)
        v = spec[name]
        if isinstance(v, dict) and 'soql' in v:
            rows = query(self.org, v['soql'])
            if not rows:
                raise KeyError('constante $c:%s: la SOQL no devolvio filas' % name)
            v = rows[0].get(v.get('field', 'Id'))
        self.consts[name] = v
        return v

    def rt(self, spec):
        if self.rts is None:
            self.rts = {(r['SobjectType'], r['DeveloperName']): r['Id'] for r in
                        query(self.org, 'SELECT Id, SobjectType, DeveloperName FROM RecordType WHERE IsActive = true')}
        obj, dev = spec.split('.', 1)
        if (obj, dev) not in self.rts:
            raise KeyError('record type %s no existe o esta inactivo' % spec)
        return self.rts[(obj, dev)]

    def to_utc(self, d, hh, mm):
        local = dt.datetime(d.year, d.month, d.day, hh, mm)
        if self.tz:
            try:
                import zoneinfo
                return local.replace(tzinfo=zoneinfo.ZoneInfo(self.tz)).astimezone(dt.timezone.utc)
            except Exception:
                pass
        off = self.offset or '+00:00'
        sign = -1 if off.startswith('-') else 1
        h, m = off.lstrip('+-').split(':')
        return (local - sign * dt.timedelta(hours=int(h), minutes=int(m))).replace(tzinfo=dt.timezone.utc)

    def value(self, v):
        """Resolve special values. Returns (value, oneOf_candidates_or_None)."""
        if isinstance(v, dict) and '$oneOf' in v:
            out = []
            for x in v['$oneOf']:
                try:
                    out.append(self.value(x)[0])
                except Exception:
                    pass                       # p. ej. un record type que no existe en esta org
            if not out:
                raise ValueError('ninguna alternativa de %s se resuelve en %s' % (v['$oneOf'], self.org))
            return None, out
        if not isinstance(v, str) or not v.startswith('$') or v == '$me':
            return v, None                     # $me lo resuelve el Apex (UserInfo.getUserId())
        if v.startswith('$c:'):
            return self.const(v[3:]), None
        if v.startswith('$rt:'):
            return self.rt(v[4:]), None
        m = re.match(r'^\$d:([+-]\d+)$', v)
        if m:
            return (self.anchor + dt.timedelta(days=int(m.group(1)))).isoformat(), None
        m = re.match(r'^\$dt:([+-]\d+)@(\d{1,2}):(\d{2})$', v)
        if m:
            d = self.anchor + dt.timedelta(days=int(m.group(1)))
            return self.to_utc(d, int(m.group(2)), int(m.group(3))).strftime('%Y-%m-%dT%H:%M:%S.000Z'), None
        raise ValueError('valor especial desconocido: %s' % v)


def prepare_fields(ctx, key, sobject, fields, mode):
    """Validate + adapt a field map against the describe. mode = 'create' | 'update'."""
    d = ctx.desc.get(sobject)
    out, types = {}, {}
    for raw, val in fields.items():
        optional = raw.startswith('?')
        f = raw.lstrip('?')
        meta = d['fields'].get(f)
        if meta is None and f.endswith('CountryCode'):
            alt = f[:-4]                                   # BillingCountryCode -> BillingCountry
            if alt in d['fields']:
                ctx.notes.append('%s: %s -> %s (la org no tiene picklists de pais)' % (key, f, alt))
                f, meta = alt, d['fields'][alt]
                val = COUNTRY_NAMES.get(val, val) if isinstance(val, str) else val
        elif meta is None and f.endswith('StateCode') and f[:-4] in d['fields']:
            f = f[:-4]
            meta = d['fields'][f]
        if meta is None:
            if optional:
                ctx.absent.setdefault(sobject, set()).add(f)     # se resume en una linea por objeto
            else:
                ctx.errors.append('%s: el campo %s.%s no existe en %s' % (key, sobject, f, ctx.org))
            continue
        perm = 'createable' if mode == 'create' else 'updateable'
        if not meta[perm]:
            (ctx.warnings if optional else ctx.errors).append('%s: %s.%s no es %s' % (key, sobject, f, perm))
            continue
        try:
            v, choices = ctx.value(val)
        except Exception as e:
            (ctx.warnings if optional else ctx.errors).append('%s: %s.%s: %s' % (key, sobject, f, e))
            continue
        if meta['type'] in ('picklist', 'multipicklist') and meta['values']:
            if choices is not None:
                ok = [c for c in choices if c in meta['values']]
                if not ok:
                    ctx.errors.append('%s: ninguno de %s es valor valido de %s.%s (validos: %s)' % (key, choices, sobject, f, ' | '.join(meta['values'][:20])))
                    continue
                v = ok[0]
            elif v is not None:
                bad = [x for x in str(v).split(';') if x not in meta['values']]
                if bad:
                    msg = '%s: %s no es valor de %s.%s (validos: %s)' % (key, bad, sobject, f, ' | '.join(meta['values'][:20]))
                    (ctx.errors if meta['restricted'] else ctx.warnings).append(msg)
                    if meta['restricted']:
                        continue
        elif choices is not None:
            v = choices[0]
        if meta['type'] == 'base64' and isinstance(v, str):
            v = base64.b64encode(v.encode('utf-8')).decode('ascii')   # se escribe el texto plano
        out[f] = v
        types[f] = TYPE_MAP.get(meta['type'], 'string')
        if optional and isinstance(v, str) and v.startswith('@'):
            ctx.optional_refs.setdefault(key, set()).add(f)
    return out, types


def required_missing(ctx, sobject, fields):
    d = ctx.desc.get(sobject)
    miss = [n for n, m in d['fields'].items()
            if m['createable'] and not m['nillable'] and not m['defaulted'] and m['type'] != 'boolean' and n not in fields
            and n not in AUTO_FILLED.get(sobject, ())]
    if 'LastName' in fields and 'Name' in miss:      # Person Account: el Name sale de First/LastName
        miss.remove('Name')
    return miss


def plan(ctx, phases):
    """Return [(phase_name, [prepared_record], [cleanup_soql])] with ctx.errors/warnings filled."""
    skip_objs = set(ctx.org_cfg().get('skip', []))
    skipped_keys, result = set(), []
    # campos que otro registro "update: @key" modifica despues: no se reenvian al re-ejecutar
    later = {}
    for ph in phases:
        for r in ph.get('records', []):
            u = r.get('update')
            if isinstance(u, str) and u.startswith('@'):
                fs = set(f.lstrip('?') for f in r.get('fields', {})) | {f.lstrip('?') for st in r.get('then', []) for f in st}
                later.setdefault(u[1:], set()).update(fs)
    for ph in phases:
        recs = []
        for r in ph.get('records', []):
            key, obj = r['key'], r['sobject']
            if obj in skip_objs or r.get('skipOrgs') and ctx.org in r['skipOrgs']:
                skipped_keys.add(key)
                ctx.notes.append('%s: omitido en %s por configuracion' % (key, ctx.org))
                continue
            d = ctx.desc.get(obj)
            if d is None:
                skipped_keys.add(key)
                if r.get('optional'):
                    ctx.skipped_objs[obj] = ctx.skipped_objs.get(obj, 0) + 1
                else:
                    ctx.errors.append('%s: el objeto %s no existe en %s' % (key, obj, ctx.org))
                continue
            refs = re.findall(r'@([A-Za-z0-9_]+)', json.dumps([r.get('fields'), r.get('then'), r.get('update')]))
            if any(k in skipped_keys for k in refs):
                skipped_keys.add(key)
                ctx.warnings.append('%s: omitido porque depende de un registro omitido' % key)
                continue
            is_update = 'update' in r
            fields, types = prepare_fields(ctx, key, obj, r.get('fields', {}), 'update' if is_update else 'create')
            if not is_update:
                miss = required_missing(ctx, obj, fields)
                if miss:
                    ctx.errors.append('%s: faltan obligatorios de %s: %s' % (key, obj, ', '.join(miss)))
            steps = []
            for st in r.get('then', []):
                sf_, st_ = prepare_fields(ctx, key + ' (then)', obj, st, 'update')
                steps.append({'fields': sf_, 'types': st_})
            step_fields = {f for st in steps for f in st['fields']} | set(r.get('insertOnly', [])) | later.get(key, set())
            upd = {f: v for f, v in fields.items()
                   if ctx.desc.get(obj)['fields'][f]['updateable'] and f not in step_fields}
            if obj in NO_RERUN_UPDATE:
                upd = {}
            rec = {'key': key, 'sobject': obj, 'fields': fields, 'types': types, 'then': steps,
                   'updateFields': upd, 'restore': bool(r.get('restore'))}
            if ctx.optional_refs.get(key):
                rec['optionalFields'] = sorted(ctx.optional_refs[key])
            if is_update:
                try:
                    u = r['update']
                    rec['updateRef'] = u if u.startswith('@') else ctx.value(u)[0]
                except Exception as e:
                    ctx.errors.append('%s: update: %s' % (key, e))
                rec['kind'] = 'update'
            if r.get('match'):
                rec['match'] = re.sub(r'\$c:([A-Za-z0-9_]+)', lambda m: str(ctx.const(m.group(1))), r['match'])
            recs.append(rec)
        cleanup = [re.sub(r'\$c:([A-Za-z0-9_]+)', lambda m: str(ctx.const(m.group(1))), c) for c in ph.get('cleanup', [])]
        result.append((ph['name'], recs, cleanup))
    return result


# ---------------------------------------------------------------- state
def state_path(scen_path, org):
    base = os.path.splitext(scen_path)[0]
    return '%s.%s.state.json' % (base, org)


def load_state(scen_path, org):
    p = state_path(scen_path, org)
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    return {'org': org, 'records': {}, 'restore': {}, 'seq': 0}


def save_state(scen_path, org, st):
    json.dump(st, open(state_path(scen_path, org), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def prune_state(org, st):
    """Drop state entries whose records no longer exist in the org."""
    by_obj = {}
    for k, v in st['records'].items():
        by_obj.setdefault(v['sobject'], []).append((k, v['id']))
    for obj, items in by_obj.items():
        alive = set()
        for i in range(0, len(items), 150):
            ids = "','".join(x[1] for x in items[i:i + 150])
            try:
                alive |= {r['Id'] for r in query(org, "SELECT Id FROM %s WHERE Id IN ('%s')" % (obj, ids))}
            except RuntimeError:
                alive |= {x[1] for x in items[i:i + 150]}
        for k, i in items:
            if i not in alive and i[:15] not in {a[:15] for a in alive}:
                del st['records'][k]


# ---------------------------------------------------------------- apex execution
def apex_literal(payload):
    s = json.dumps(payload, ensure_ascii=True)
    return s.replace('\\', '\\\\').replace("'", "\\'")


def run_apex(org, template, payload, out_path):
    src = open(os.path.join(HERE, template), encoding='utf-8').read().replace('/*PAYLOAD*/', apex_literal(payload))
    open(out_path, 'w', encoding='ascii').write(src)
    r = sf('apex run -o %s -f "%s"' % (org, out_path))
    res = r.get('result') or r.get('data') or {}
    if not res.get('compiled', False):
        return None, 'COMPILE: %s (linea %s)' % (res.get('compileProblem') or r.get('message'), res.get('line'))
    lines = [l.split('|DEBUG|')[-1] for l in (res.get('logs') or '').split('\n') if '|USER_DEBUG|' in l]
    err = None if res.get('success') else 'EXCEPTION: %s' % res.get('exceptionMessage')
    return lines, err


def batches(recs, refs, cleanup):
    """Split records so each Apex file stays under MAX_APEX_CHARS."""
    base = len(open(os.path.join(HERE, 'loader.apex'), encoding='utf-8').read()) + len(apex_literal({'refs': refs, 'cleanup': cleanup})) + 500
    out, cur, size = [], [], base
    for r in recs:
        n = len(apex_literal(r))
        if cur and size + n > MAX_APEX_CHARS:
            out.append(cur)
            cur, size = [], base
        cur.append(r)
        size += n
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- commands
def load_scenario(path):
    return json.load(open(path, encoding='utf-8'))


def make_ctx(args, scen, st):
    anchor = args.anchor or st.get('anchor') or scen.get('anchor') or dt.date.today().isoformat()
    cache = os.path.join(os.path.dirname(os.path.abspath(args.scenario)), '.sfcache')
    return Ctx(scen, args.org, dt.date.fromisoformat(anchor), Describes(args.org, cache), st)


def select_phases(scen, name):
    phs = scen['phases']
    if name:
        phs = [p for p in phs if p['name'] == name]
        if not phs:
            sys.exit('No existe la fase %s' % name)
    return phs


def report(ctx, planned, verbose=False):
    """Salida compacta por default (ahorra tokens): totales, omisiones resumidas y solo errores/avisos."""
    total = sum(len(r) for _, r, _ in planned)
    print('== Preflight %s @ %s (ancla %s, tz %s): %d registros en %d fases' % (
        ctx.scen.get('scenario'), ctx.org, ctx.anchor, ctx.tz or ctx.offset, total, len(planned)))
    if verbose:
        for name, recs, cleanup in planned:
            objs = {}
            for r in recs:
                objs[r['sobject']] = objs.get(r['sobject'], 0) + 1
            print('  fase %-14s %3d registros  %s%s' % (name, len(recs), ', '.join('%s x%d' % kv for kv in objs.items()),
                                                        '  +%d limpiezas' % len(cleanup) if cleanup else ''))
        for n in ctx.notes:
            print('  NOTA     ' + n)
    elif ctx.notes:
        print('  NOTA     %d adaptaciones a la org (p. ej. %s)' % (len(ctx.notes), ctx.notes[0]))
    if ctx.skipped_objs:
        print('  OMITIDO  objetos opcionales que la org no tiene: ' + ', '.join('%s(%d)' % kv for kv in sorted(ctx.skipped_objs.items())))
    if ctx.absent:
        if verbose:
            for o, fs in sorted(ctx.absent.items()):
                print('  OMITIDO  %s: %s' % (o, ', '.join(sorted(fs))))
        else:
            print('  OMITIDO  campos opcionales ausentes: ' + ', '.join('%s(%d)' % (o, len(fs)) for o, fs in sorted(ctx.absent.items())))
    for w in ctx.warnings:
        print('  AVISO    ' + w)
    for e in ctx.errors:
        print('  ERROR    ' + e)
    print('== %d errores, %d avisos' % (len(ctx.errors), len(ctx.warnings)))


def cmd_preflight(args):
    scen, st = load_scenario(args.scenario), load_state(args.scenario, args.org)
    ctx = make_ctx(args, scen, st)
    planned = plan(ctx, select_phases(scen, args.phase))
    report(ctx, planned, getattr(args, 'verbose', False))
    return ctx, planned, st


def cmd_run(args, refresh=False):
    ctx, planned, st = cmd_preflight(args)
    if ctx.errors:
        sys.exit('Preflight con errores: no se escribio nada.')
    prune_state(args.org, st)
    st['anchor'] = ctx.anchor.isoformat()
    workdir = os.path.join(os.path.dirname(os.path.abspath(args.scenario)), '.apex')
    os.makedirs(workdir, exist_ok=True)
    total_fail = 0
    for name, recs, cleanup in planned:
        refs = {k: v['id'] for k, v in st['records'].items()}
        send = []
        for r in recs:
            r = dict(r)
            known = st['records'].get(r['key'])
            if r.get('kind') == 'update':
                if known:                      # ya aplicado en una corrida anterior
                    continue
                r['updateFields'] = r['fields']
                r['runThen'] = True
            elif known:
                r['id'] = known['id']          # re-ejecucion / refresh: update de lo editable
                r['runThen'] = False
                if known.get('matched'):
                    r['updateFields'] = {}
            else:
                r['runThen'] = True
            for k in ('kind',):
                r.pop(k, None)
            send.append(r)
        groups = batches(send, refs, cleanup) or [[]]
        for gi, grp in enumerate(groups):
            refs = {k: v['id'] for k, v in st['records'].items()}
            payload = {'refs': refs, 'records': grp, 'cleanup': cleanup if gi == len(groups) - 1 else []}
            out = os.path.join(workdir, '%s_%s_%d.apex' % (args.org, name, gi + 1))
            if args.dry_run:
                apex_literal(payload)
                open(out, 'w', encoding='ascii').write(
                    open(os.path.join(HERE, 'loader.apex'), encoding='utf-8').read().replace('/*PAYLOAD*/', apex_literal(payload)))
                print('  [dry-run] %s (%d registros, %d chars)' % (out, len(grp), os.path.getsize(out)))
                continue
            lines, err = run_apex(args.org, 'loader.apex', payload, out)
            if lines is None:
                save_state(args.scenario, args.org, st)
                sys.exit('Fase %s lote %d: %s — nada de este lote se escribio.' % (name, gi + 1, err))
            matched = set()
            for l in lines:
                if l.startswith('INFO_MATCH:'):
                    matched.add(l[11:].split('=')[0])
                elif l.startswith('RESULT_ID:'):
                    k, obj, i, mode = l[10:].split('=')
                    kind = next((x.get('kind') for x in recs if x['key'] == k), None)
                    if k not in st['records']:
                        st['seq'] += 1
                        st['records'][k] = {'id': i, 'sobject': obj, 'seq': st['seq'],
                                            'matched': k in matched or kind == 'update'}
                elif l.startswith('RESTORE:'):
                    k, js = l[8:].split('=', 1)
                    rk = st['records'].get(k)
                    obj = next((x['sobject'] for x in recs if x['key'] == k), None)
                    if k not in st['restore']:
                        st['restore'][k] = {'sobject': obj, 'id': rk['id'] if rk else None, 'fields': json.loads(js)}
                if l.startswith(('FAIL', 'SUMMARY', 'INFO_CLEANUP', 'INFO_SKIP')):
                    print('  [%s] %s' % (name, l))
                    if l.startswith('FAIL'):
                        total_fail += 1
            for k, v in st['restore'].items():
                if v['id'] is None and k in st['records']:
                    v['id'] = st['records'][k]['id']
            if err:
                print('  [%s] %s' % (name, err))
                total_fail += 1
            save_state(args.scenario, args.org, st)
    print('== %s: %d registros en estado, %d fallas. Estado: %s' % (
        'refresh' if refresh else 'run', len(st['records']), total_fail, state_path(args.scenario, args.org)))


def cmd_teardown(args):
    st = load_state(args.scenario, args.org)
    prune_state(args.org, st)
    own = sorted([v for v in st['records'].values() if not v.get('matched')], key=lambda v: -v['seq'])
    restore = [v for v in st['restore'].values() if v.get('id')]
    print('== Teardown %s: %d registros a borrar, %d a restaurar' % (args.org, len(own), len(restore)))
    if args.dry_run:
        for v in own:
            print('  borraria %s %s' % (v['sobject'], v['id']))
        return
    workdir = os.path.join(os.path.dirname(os.path.abspath(args.scenario)), '.apex')
    os.makedirs(workdir, exist_ok=True)
    ids = [v['id'] for v in own]
    chunks = [ids[i:i + 400] for i in range(0, len(ids), 400)] or [[]]
    for ci, ch in enumerate(chunks):
        payload = {'ids': ch, 'prep': TEARDOWN_PREP, 'restore': restore if ci == 0 else []}
        lines, err = run_apex(args.org, 'teardown.apex', payload, os.path.join(workdir, '%s_teardown_%d.apex' % (args.org, ci + 1)))
        if lines is None:
            sys.exit('Teardown lote %d: %s' % (ci + 1, err))
        for l in lines:
            if l.startswith(('FAIL', 'SUMMARY', 'RESULT_RESTORED')):
                print('  ' + l)
    prune_state(args.org, st)
    if not st['records'] or all(v.get('matched') for v in st['records'].values()):
        st['records'], st['restore'] = {}, {}
    save_state(args.scenario, args.org, st)
    print('== Quedan %d registros en el estado' % len(st['records']))


def cmd_status(args):
    st = load_state(args.scenario, args.org)
    prune_state(args.org, st)
    by = {}
    for v in st['records'].values():
        by[v['sobject']] = by.get(v['sobject'], 0) + 1
    print('== %s @ %s (ancla %s): %d registros vivos' % (args.scenario, args.org, st.get('anchor'), len(st['records'])))
    for k, n in sorted(by.items()):
        print('  %-28s %d' % (k, n))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['preflight', 'run', 'refresh', 'teardown', 'status'])
    ap.add_argument('scenario')
    ap.add_argument('--org', required=True)
    ap.add_argument('--phase')
    ap.add_argument('--anchor', help='fecha ancla YYYY-MM-DD para $d/$dt (default: la del estado, la del escenario u hoy)')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--verbose', action='store_true', help='detalle por fase y por campo omitido')
    args = ap.parse_args()
    if args.command == 'preflight':
        cmd_preflight(args)
    elif args.command == 'run':
        cmd_run(args)
    elif args.command == 'refresh':
        if not args.anchor:
            sys.exit('refresh necesita --anchor')
        cmd_run(args, refresh=True)
    elif args.command == 'teardown':
        cmd_teardown(args)
    else:
        cmd_status(args)


if __name__ == '__main__':
    main()
