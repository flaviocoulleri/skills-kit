"""Build the whole demo-sales scenario from ONE JSON spec: validate -> insert -> verify -> logo -> replicate.

Usage:
  python build_demo.py --org demos2026 --spec spec.json --validate-only   # no DML: errors + plan table
  python build_demo.py --org demos2026 --spec spec.json [--replicate coworker] [--allow-big]

Claude only writes the creative content (spec format: ../references/spec-format.md). Everything else
— dependency order, Ids, pricebook, Draft-then-status Orders, QuoteLineItem.Product2Id, BusinessHours,
RetailStore for Visits, VisitorId, Campaign "All Email Marketing", homonym Contact, files, logo.jpg,
USD sanity, verification, coworker copy, final links — is handled here. Fix new failures HERE, once.
"""
import argparse, base64, datetime, json, os, re, sys, types
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(__file__))
from replicate_to_coworker import Org, Replicator
import org_profile

SIZE_MAX = {'b2c': 5000, 'auto': 80000, 'inmueble': 300000, 'pyme': 50000, 'mediana': 300000, 'grande': 2000000}
SIZE_MIN = {'b2c': 50, 'auto': 8000, 'inmueble': 30000, 'pyme': 500, 'mediana': 5000, 'grande': 20000}
RISK_DAYS = 21   # a "_risk" opportunity must have no activity newer than this (shows as stalled in Pipeline Forecasting)
BUYER_ROLES = ('Decision Maker', 'Economic Buyer', 'Economic Decision Maker')
REL_REF = re.compile(r'^(account|parent|lead|contact:\d+|opp:(\d+|chosen)|order:(\d+|linked)|case:\d+)$')


class Build:
    def __init__(self, a):
        self.a = a
        self.prof = org_profile.load(a.org)
        self.spec = json.load(open(a.spec, encoding='utf-8'))
        self.errors, self.warn, self.created, self.ids = [], [], [], {}
        self.size = self.spec.get('size', 'pyme')
        self.fx = float(self.spec.get('fx') or 1)
        self.cur = self.spec.get('currency', 'USD')
        self.pbe = {e['id']: e for e in self.prof['pricebook']}
        self.pbe_by_name = {e['n'].lower(): e for e in self.prof['pricebook']}

    # ---------------- validation / normalization ----------------
    def fields(self, obj):
        od = self.prof['objects'].get(obj)
        if not od:
            self.errors.append(f'{obj} not available in org {self.prof["alias"]}')
            return {}
        return od['fields']

    def norm(self, obj, rec, where):
        """Resolve label:keys, drop _directives, validate fields/picklists/lengths. Returns clean dict."""
        fs, out = self.fields(obj), {}
        for k, v in rec.items():
            if k.startswith('_') or v is None:
                continue
            if k.startswith('label:'):
                lab = k[6:]
                hits = [n for n, f in fs.items() if f['l'] == lab] or [n for n, f in fs.items() if f['l'].lower() == lab.lower()]
                if len(hits) != 1:
                    self.errors.append(f'{where}: label "{lab}" -> {hits or "not found"} (use the API name)')
                    continue
                k = hits[0]
            f = fs.get(k)
            if not f or f.get('ro'):
                self.errors.append(f'{where}: field {obj}.{k} does not exist / not createable')
                continue
            if f.get('pl') and f.get('restricted') and f['t'] == 'picklist' and v not in f['pl']:
                self.errors.append(f'{where}: {obj}.{k}="{v}" not in picklist {f["pl"]}')
                continue
            if f['t'] == 'multipicklist' and f.get('restricted'):
                bad = [x for x in str(v).split(';') if x not in f['pl']]
                if bad:
                    self.errors.append(f'{where}: {obj}.{k} values {bad} not in {f["pl"]}')
                    continue
            if f.get('len') and isinstance(v, str) and len(v) > f['len']:
                self.warn.append(f'{where}: {obj}.{k} truncated to {f["len"]}')
                v = v[:f['len']]
            out[k] = v
        return out

    def require(self, obj, rec, where, auto=()):
        miss = [n for n, f in self.fields(obj).items() if f.get('req') and n not in rec and n not in auto]
        if miss:
            self.errors.append(f'{where}: missing required {obj} fields {miss}')

    def line_price(self, ln, where):
        e = self.pbe.get(ln.get('pbe')) or self.pbe_by_name.get(str(ln.get('product', '')).lower())
        if not e:
            self.errors.append(f'{where}: product {ln.get("pbe") or ln.get("product")} not in standard pricebook (search with org_profile.py --products)')
            return None
        price = ln.get('usd', e['price'])
        if 'usd' not in ln and self.cur != 'USD' and e['price'] >= 10000:
            self.errors.append(f'{where}: "{e["n"]}" list price {e["price"]} looks like {self.cur}, not USD — give "usd" (≈ {round(e["price"] / self.fx, 2)})')
        return {'pbe': e['id'], 'product2': e['p'], 'name': e['n'], 'qty': ln.get('qty', 1), 'price': price}

    def check_amount(self, label, usd):
        mx, mn = SIZE_MAX.get(self.size, 2000000), SIZE_MIN.get(self.size, 0)
        if usd > mx and not self.a.allow_big:
            self.errors.append(f'{label}: USD {usd:,.0f} too high for size "{self.size}" (max {mx:,}) — amounts must be real USD (fx {self.fx} {self.cur}/USD)')
        elif usd < mn:
            self.warn.append(f'{label}: USD {usd:,.0f} looks low for size "{self.size}"')

    def norm_acts(self, lst, target):
        out = []
        for i, x in enumerate(lst):
            kind = x.get('_kind', 'Task')
            n = self.norm(kind, x, f'activities.{target}[{i}]')
            if x.get('_summary'):   # meeting notes: Resumen / Decisiones / Próximos pasos -> Description
                sm = x['_summary']
                parts = [f"Resumen: {sm.get('resumen', '')}"]
                for key, title in (('decisiones', 'Decisiones'), ('proximos_pasos', 'Próximos pasos'), ('riesgos', 'Riesgos')):
                    if sm.get(key):
                        parts.append(f'{title}:\n' + '\n'.join(f'- {v}' for v in sm[key]))
                n['Description'] = '\n\n'.join(parts)[:32000]
            if kind == 'Task':
                d = n.get('ActivityDate')
                n.setdefault('Status', 'Completed' if d and d < str(datetime.date.today()) else 'Not Started')
            elif 'StartDateTime' in n and 'EndDateTime' not in n and 'DurationInMinutes' not in n:
                n['DurationInMinutes'] = 60
            out.append((kind, n))
        return out

    @staticmethod
    def act_date(n):
        return (n.get('ActivityDate') or n.get('StartDateTime') or n.get('ActivityDateTime') or '')[:10]

    def prepare(self):
        s, ids = self.spec, self.prof['ids']
        self.acts, self.parent = {}, None
        if s.get('parent_account'):
            self.parent = self.norm('Account', s['parent_account'], 'parent_account')
            self.require('Account', self.parent, 'parent_account')
        self.acc = self.norm('Account', s['account'], 'account')
        self.require('Account', self.acc, 'account', auto=('Name',) if 'LastName' in self.acc else ())
        self.lead = self.norm('Lead', s['lead'], 'lead') if s.get('lead') else None
        if self.lead:
            self.require('Lead', self.lead, 'lead')
        self.extra_leads = []
        for i, l in enumerate(s.get('extra_leads', [])):
            n = self.norm('Lead', l, f'extra_leads[{i}]')
            self.require('Lead', n, f'extra_leads[{i}]')
            self.extra_leads.append(n)
        self.contacts, self.contact_meta = [], []
        for i, c in enumerate(s.get('contacts', [])):
            raw = c   # the _from_lead branch rebuilds c without its _directives
            if c.get('_from_lead') and self.lead:
                base = {k: self.lead.get(k) for k in ('Salutation', 'FirstName', 'LastName', 'Title') if self.lead.get(k)}
                if self.lead.get('Phone'):
                    base['Phone'] = self.lead['Phone'][:-1]
                if self.lead.get('Email') and '@' in self.lead['Email']:
                    lp, dom = self.lead['Email'].split('@', 1)
                    base['Email'] = lp[:-1] + '@' + dom
                c = {**base, **{k: v for k, v in c.items() if not k.startswith('_')}, '_from_lead': True}
            n = self.norm('Contact', c, f'contacts[{i}]')
            n['_homonym'] = bool(c.get('_from_lead'))
            self.require('Contact', n, f'contacts[{i}]', auto=('AccountId',))
            self.contacts.append(n)
            meta = {'reports_to': raw.get('_reports_to'), 'acr_roles': raw.get('_acr_roles')}
            if meta['acr_roles']:
                self.norm('AccountContactRelation', {'Roles': meta['acr_roles']}, f'contacts[{i}]._acr_roles')
            self.contact_meta.append(meta)
        nc = len(self.contacts)
        for i, m in enumerate(self.contact_meta):
            r = m['reports_to']
            if r is not None and (not isinstance(r, int) or not 0 <= r < nc or r == i):
                self.errors.append(f'contacts[{i}]._reports_to={r}: must be the index of another contact (0..{nc - 1})')
        self.opps, self.opp_meta, self.chosen = [], [], None
        for i, o in enumerate(s['opportunities']):
            n = self.norm('Opportunity', o, f'opportunities[{i}]')
            roles = []
            for j, r in enumerate(o.get('_roles', [])):
                c = r.get('contact')
                if not isinstance(c, int) or not 0 <= c < nc:
                    self.errors.append(f'opportunities[{i}]._roles[{j}]: "contact" must be a contact index (0..{nc - 1})')
                    continue
                roles.append((c, self.norm('OpportunityContactRole', {k: v for k, v in r.items() if k != 'contact'}, f'opportunities[{i}]._roles[{j}]')))
            comps = [self.norm('OpportunityCompetitor', c, f'opportunities[{i}]._competitors[{j}]') for j, c in enumerate(o.get('_competitors', []))]
            self.opp_meta.append({'roles': roles, 'competitors': comps, 'risk': bool(o.get('_risk'))})
            if o.get('_activities'):
                self.acts[f'opp{i}'] = self.norm_acts(o['_activities'], f'opportunities[{i}]')
            n['Pricebook2Id'] = ids['std_pricebook']
            lines = [x for x in (self.line_price(ln, f'opportunities[{i}].lines') for ln in o.get('_lines', [])) if x]
            if o.get('_chosen'):
                self.chosen = i
                if ids.get('campaign_aem') and 'CampaignId' not in n:
                    n['CampaignId'] = ids['campaign_aem']
            if lines:
                n.pop('Amount', None)
                total = sum(l['qty'] * l['price'] for l in lines)
            else:
                total = float(n.get('Amount') or 0)
            self.check_amount(f'opportunity "{n.get("Name")}"', total)
            self.require('Opportunity', n, f'opportunities[{i}]', auto=('AccountId',))
            self.opps.append((n, lines, total))
        if self.chosen is None:
            self.chosen = 0
            self.warn.append('no opportunity has "_chosen": true — using the first one')
        chosen_lines = self.opps[self.chosen][1]
        if not chosen_lines:
            self.errors.append('the chosen opportunity needs "_lines" (products)')
        if nc:   # deal intelligence / relationship map need buying-committee roles
            ch_roles = self.opp_meta[self.chosen]['roles']
            if len(ch_roles) < 3:
                self.warn.append(f'chosen opportunity has {len(ch_roles)} contact roles — give ≥3 "_roles" for the relationship map')
            if not any(r.get('Role') in BUYER_ROLES for _, r in ch_roles):
                self.warn.append('chosen opportunity has no Decision Maker / Economic Buyer role')
            if not any(m['reports_to'] is not None for m in self.contact_meta):
                self.warn.append('no contact has "_reports_to" — the relationship map will show no hierarchy')
        if not any(m['risk'] for m in self.opp_meta):
            self.warn.append('no opportunity has "_risk": true — Pipeline Forecasting will show no stalled deal')
        cutoff = str(datetime.date.today() - datetime.timedelta(days=RISK_DAYS))
        for i, m in enumerate(self.opp_meta):
            if m['risk']:
                if i == self.chosen:
                    self.errors.append(f'opportunities[{i}]: the chosen opportunity cannot be "_risk"')
                recent = [self.act_date(n) for _, n in self.acts.get(f'opp{i}', []) if self.act_date(n) > cutoff]
                if recent:
                    self.errors.append(f'opportunities[{i}] is "_risk" but has activities after {cutoff}: {recent} — risk deals must look stalled')
        self.orders = []
        for i, o in enumerate(s.get('orders', [])):
            n = self.norm('Order', o, f'orders[{i}]')
            final = n.pop('Status', 'Draft')
            n['Status'] = 'Draft'
            n['Pricebook2Id'] = ids['std_pricebook']
            n.setdefault('EffectiveDate', str(datetime.date.today()))
            if o.get('_items'):
                items = [x for x in (self.line_price(ln, f'orders[{i}].items') for ln in o['_items']) if x]
            elif o.get('_linked'):
                items = [dict(l) for l in chosen_lines]
            else:
                items = [dict(chosen_lines[j % max(1, len(chosen_lines))], qty=max(1, (i + j) % 5 + 1)) for j in range(min(2, len(chosen_lines)))]
            if o.get('_linked') and 'OpportunityId' in self.fields('Order'):
                n['_link_opp'] = True
            self.check_amount(f'order {i}', sum(l['qty'] * l['price'] for l in items))
            self.require('Order', n, f'orders[{i}]', auto=('AccountId',))
            self.orders.append((n, items, final, bool(o.get('_linked'))))
        self.cases = []
        for i, c in enumerate(s.get('cases', [])):
            n = self.norm('Case', c, f'cases[{i}]')
            if 'BusinessHoursId' in self.fields('Case') and ids.get('business_hours'):
                n.setdefault('BusinessHoursId', ids['business_hours'])
            self.require('Case', n, f'cases[{i}]', auto=('AccountId',))
            self.cases.append(n)
        v = s.get('visits') or {}
        self.store = self.norm('RetailStore', v.get('store') or {'Name': (self.acc.get('Name') or 'Sede') + ' - Sede principal'}, 'visits.store') if v.get('list') else None
        self.visits = []
        for i, x in enumerate(v.get('list', [])):
            n = self.norm('Visit', x, f'visits[{i}]')
            n['VisitorId'] = ids.get('user_flavio') or ids['running_user']
            if not ids.get('user_flavio'):
                self.warn.append('User "Flavio Coulleri" not found — VisitorId = running user')
            self.require('Visit', n, f'visits[{i}]', auto=('PlaceId', 'AccountId'))
            self.visits.append(n)
        self.quote = None
        if s.get('quote'):
            self.quote = self.norm('Quote', s['quote'], 'quote')
            self.quote['Pricebook2Id'] = ids['std_pricebook']
        for target, lst in (s.get('activities') or {}).items():
            self.acts[target] = self.norm_acts(lst, target)
        if not any(k == 'Event' and n.get('Description', '').startswith('Resumen:') for k, n in self.acts.get('opportunity', [])):
            self.warn.append('chosen opportunity has no Event with "_summary" — no meeting notes to show')
        self.files = s.get('files') or {}
        self.aplan = None
        ap = s.get('account_plan')
        if ap:
            n = self.norm('AccountPlan', ap, 'account_plan')
            if ap.get('_rt'):
                rt = ((self.prof['objects'].get('AccountPlan') or {}).get('rt') or {}).get(ap['_rt'])
                if rt:
                    n['RecordTypeId'] = rt
                else:
                    self.errors.append(f'account_plan._rt "{ap["_rt"]}" not found (see ACCOUNT PLAN RT in org_profile.py)')
            objs = []
            for j, ob in enumerate(ap.get('_objectives', [])):
                on = self.norm('AccountPlanObjective', ob, f'account_plan._objectives[{j}]')
                ms = []
                for k, m in enumerate(ob.get('_measures', [])):
                    w = f'account_plan._objectives[{j}]._measures[{k}]'
                    rel = m.get('_related', [])
                    for ref in rel:
                        if not REL_REF.match(ref):
                            self.errors.append(f'{w}._related "{ref}": use account | parent | lead | contact:N | opp:N | opp:chosen | order:N | order:linked | case:N')
                        elif ref == 'parent' and not self.parent:
                            self.errors.append(f'{w}._related "parent" but there is no "parent_account"')
                        else:
                            kind, _, idx = ref.partition(':')
                            size = {'contact': nc, 'opp': len(self.opps), 'order': len(self.orders), 'case': len(self.cases)}.get(kind)
                            if idx.isdigit() and int(idx) >= size:
                                self.errors.append(f'{w}._related "{ref}": index out of range (there are {size})')
                    ms.append((self.norm('AccountPlanObjectiveMeasure', m, w), rel))
                objs.append((on, ms))
            self.aplan = (n, objs)

    def plan(self):
        cn = lambda c: f"{c.get('FirstName', '')} {c.get('LastName', '')}".strip()
        rows = [('Cuenta matriz', 1, self.parent.get('Name'))] if self.parent else []
        rows += [('Account', 1, self.acc.get('Name') or cn(self.acc)),
                 ('Lead', 1 if self.lead else 0, cn(self.lead or {})),
                 ('Leads extra (ICP)', len(self.extra_leads), ', '.join(f"{cn(l)} ({l.get('Rating') or l.get('Calificacion_Agente_IA__c') or '-'})" for l in self.extra_leads)),
                 ('Contact', len(self.contacts), ', '.join(cn(c) + (f" → {cn(self.contacts[m['reports_to']])}" if m['reports_to'] is not None and m['reports_to'] < len(self.contacts) else '')
                                                          for c, m in zip(self.contacts, self.contact_meta)))]
        for i, (o, lines, tot) in enumerate(self.opps):
            local = f' (≈ {self.cur} {tot * self.fx:,.0f})' if self.cur != 'USD' else ''
            m = self.opp_meta[i]
            extra = ''.join([f" — roles: {', '.join(cn(self.contacts[c]) + '=' + r.get('Role', '?') for c, r in m['roles'])}" if m['roles'] else '',
                             f" — vs {', '.join(c.get('CompetitorName', '') for c in m['competitors'])}" if m['competitors'] else '',
                             ' — ⚠ RIESGO' if m['risk'] else ''])
            rows.append(('Opportunity' + (' ★' if i == self.chosen else ''), 1, f"{o.get('Name')} — {o.get('StageName')} — USD {tot:,.0f}{local}{extra}"))
        rows += [('Line items (opp/quote)', len(self.opps[self.chosen][1]), ', '.join(f"{l['name']} x{l['qty']} @USD {l['price']:,.2f}" for l in self.opps[self.chosen][1])),
                 ('Order', len(self.orders), ', '.join(f"{st}: USD {sum(l['qty'] * l['price'] for l in it):,.0f}" for _, it, st, _ in self.orders)),
                 ('Case', len(self.cases), ', '.join(c.get('Subject', '') for c in self.cases)),
                 ('Visit', len(self.visits), ', '.join(v.get('Status', '') for v in self.visits)),
                 ('Quote', 1 if self.quote else 0, (self.quote or {}).get('Name', '')),
                 ('Activities', sum(len(v) for v in self.acts.values()), ', '.join(f'{k}:{len(v)}' for k, v in self.acts.items())),
                 ('Files', sum(len(v) for v in self.files.values()) + 1, 'logo.jpg + ' + ', '.join(f'{k}:{len(v)}' for k, v in self.files.items()))]
        if self.aplan:
            n, objs = self.aplan
            rows.append(('Account Plan', 1, f"{n.get('Name')} — " + '; '.join(f"{o.get('Name')} ({len(ms)} medidas)" for o, ms in objs)))
        print('\n| Objeto | Cant. | Detalle |\n|---|---|---|')
        for r in rows:
            print(f'| {r[0]} | {r[1]} | {r[2]} |')

    # ---------------- execution ----------------
    def ins(self, obj, body, label):
        body = {k: v for k, v in body.items() if not k.startswith('_')}
        dropped = []
        for attempt in range(6):
            r = self.o.call('POST', f'/sobjects/{obj}', body)
            if isinstance(r, dict) and r.get('id'):
                self.created.append((obj, r['id'], label, dropped))
                return r['id']
            err = r[0] if isinstance(r, list) and r else {'message': str(r)}
            if err.get('errorCode') == 'DUPLICATES_DETECTED' and not self.o.dup_allow:
                self.o.dup_allow = True
                r = self.o.call('POST', f'/sobjects/{obj}', body)
                self.o.dup_allow = False
                if isinstance(r, dict) and r.get('id'):
                    self.warn.append(f'{obj} "{label}": duplicate rule bypassed (allowSave) — normal for the Lead-homonym Contact; for others it means the name already exists in the org')
                    self.created.append((obj, r['id'], label, dropped))
                    return r['id']
            bad = [f for f in err.get('fields') or [] if f in body and f not in ('Name', 'LastName', 'AccountId', 'OpportunityId', 'QuoteId', 'OrderId')]
            if not bad:
                break
            for f in bad:
                body.pop(f)
                dropped.append(f)
        self.errors.append(f'INSERT {obj} "{label}": {str(err)[:300]}')
        return None

    def ins_many(self, obj, items):
        """items=[(body,label)] -> one /composite/sobjects call; failures retried one-by-one via ins()."""
        clean = [({k: v for k, v in b.items() if not k.startswith('_')}, l) for b, l in items]
        ids = self.o.create_many(obj, [b for b, _ in clean]) if clean else []
        out = []
        for (b, l), i in zip(clean, ids):
            if i:
                self.created.append((obj, i, l, []))
                out.append(i)
            else:
                out.append(self.ins(obj, b, l))
        return out

    def file_body(self, parent, title, text):
        return ({'Title': title, 'PathOnClient': re.sub(r'[^\w .-]', '', title) + '.txt',
                 'FirstPublishLocationId': parent, 'VersionData': base64.b64encode(text.encode('utf-8')).decode()}, title)

    def file(self, parent, title, text):
        self.ins('ContentVersion', {'Title': title, 'PathOnClient': re.sub(r'[\\/:*?"<>|]', '', title) + '.txt',
                                    'FirstPublishLocationId': parent, 'VersionData': base64.b64encode(text.encode('utf-8')).decode()}, title)

    def acts_for(self, target, what=None, who=None):
        for kind in ('Task', 'Event'):
            items = []
            for k, n in self.acts.get(target, []):
                if k != kind:
                    continue
                b = dict(n)
                if what:
                    b['WhatId'] = what
                if who:
                    b['WhoId'] = who
                items.append((b, f"{target}: {n.get('Subject', '')}"))
            self.ins_many(kind, items)

    def execute(self):
        self.o = Org(self.a.org)
        self.o.dup_allow = False
        if self.parent:
            pid = self.ids['parent'] = self.ins('Account', self.parent, 'parent_account')
            if pid:
                self.acc['ParentId'] = pid
        acc = self.ids['account'] = self.ins('Account', self.acc, 'account')
        if not acc:
            return
        lg = self.spec['account'].get('_logo')
        if lg:
            try:
                import account_logo
                ns = types.SimpleNamespace(url=lg.get('url'), mode=lg.get('mode', 'company'), name=lg.get('name') or self.acc.get('Name', ''),
                                           domain=lg.get('domain'), query=lg.get('query'), color=lg.get('color', '#0176D3'),
                                           gender=lg.get('gender', 'male'), age=lg.get('age', '35-50'))
                jpg, src = account_logo.find_image(ns)
                path = os.path.join(os.environ.get('TEMP', '.'), f'logo_{acc}.jpg')
                open(path, 'wb').write(jpg)
                account_logo.upload(self.o, acc, jpg)
                self.ids['logo'] = {'source': src, 'preview': path}
            except Exception as e:
                self.warn.append(f'logo failed: {e}')
        if self.lead:
            self.ids['lead'] = self.ins('Lead', self.lead, 'lead')
        if self.extra_leads:
            self.ids['extra_leads'] = self.ins_many('Lead', [(l, f"{l.get('FirstName', '')} {l.get('LastName', '')}") for l in self.extra_leads])
        self.acts_for('account', what=acc)
        if self.ids.get('lead'):
            self.acts_for('lead', who=self.ids['lead'])
        self.ids['opps'] = self.ins_many('Opportunity', [({**o, 'AccountId': acc}, o.get('Name')) for o, _, _ in self.opps])
        for i, oid in enumerate(self.ids['opps']):
            if oid:
                self.acts_for(f'opp{i}', what=oid)
        ch = self.ids['opps'][self.chosen]
        obodies = []
        for n, items, final, linked in self.orders:
            b = {**n, 'AccountId': acc}
            if n.get('_link_opp') and ch:
                b['OpportunityId'] = ch
            obodies.append((b, n.get('Asunto__c') or n.get('Description') or 'order'))
        self.ids['order_ids'] = self.ins_many('Order', obodies)
        oitems = []
        for (n, items, final, linked), oid in zip(self.orders, self.ids['order_ids']):
            if linked:
                self.ids['linked_order'] = oid
            if oid:
                oitems += [({'OrderId': oid, 'PricebookEntryId': l['pbe'], 'Quantity': l['qty'], 'UnitPrice': l['price']}, l['name']) for l in items]
        self.ins_many('OrderItem', oitems)
        for (n, _, final, _), oid in zip(self.orders, self.ids['order_ids']):
            if oid and final != 'Draft':
                r = self.o.call('PATCH', f'/sobjects/Order/{oid}', {'Status': final})
                if isinstance(r, list):
                    self.warn.append(f'order {oid} -> {final}: {str(r)[:150]}')
        self.ids['cases'] = self.ins_many('Case', [({**c, 'AccountId': acc}, c.get('Subject')) for c in self.cases])
        if self.store:
            sid = self.ins('RetailStore', {**self.store, 'AccountId': acc}, self.store.get('Name'))
            if sid:
                self.ins_many('Visit', [({**v, 'PlaceId': sid, 'AccountId': acc}, v.get('Status')) for v in self.visits])
        files = [self.file_body(acc, f['title'], f['body']) for f in self.files.get('account', [])]
        if self.ids.get('linked_order'):
            files += [self.file_body(self.ids['linked_order'], f['title'], f['body']) for f in self.files.get('order', [])]
        self.ins_many('ContentVersion', files)
        self.ids['contacts'] = self.ins_many('Contact', [({**c, 'AccountId': acc}, f"{c.get('FirstName', '')} {c.get('LastName', '')}") for c in self.contacts])
        self.relationships(acc)
        if ch:
            self.ins_many('OpportunityLineItem', [({'OpportunityId': ch, 'PricebookEntryId': l['pbe'], 'Quantity': l['qty'], 'UnitPrice': l['price']}, l['name'])
                                                  for l in self.opps[self.chosen][1]])
            self.acts_for('opportunity', what=ch)
            if self.quote:
                qb = {**self.quote, 'OpportunityId': ch}
                if 'ContactId' in self.fields('Quote') and self.ids['contacts'] and self.ids['contacts'][0]:
                    qb.setdefault('ContactId', self.ids['contacts'][0])
                elif 'ContactId' in self.fields('Quote') and 'LastName' in self.acc:
                    pc = self.o.q(f"SELECT PersonContactId FROM Account WHERE Id='{acc}'")
                    if pc and pc[0].get('PersonContactId'):
                        qb.setdefault('ContactId', pc[0]['PersonContactId'])
                qid = self.ids['quote'] = self.ins('Quote', qb, self.quote.get('Name'))
                if qid:
                    self.ins_many('QuoteLineItem', [({'QuoteId': qid, 'PricebookEntryId': l['pbe'], 'Product2Id': l['product2'], 'Quantity': l['qty'], 'UnitPrice': l['price']}, l['name'])
                                                    for l in self.opps[self.chosen][1]])
                    self.acts_for('quote', what=qid)
                    self.ins_many('ContentVersion', [self.file_body(qid, f['title'], f['body']) for f in self.files.get('quote', [])])
        if self.aplan:
            self.account_plan(acc)

    def relationships(self, acc):
        """Buying committee: ReportsTo hierarchy, AccountContactRelation roles, OpportunityContactRoles, competitors."""
        cids = self.ids.get('contacts') or []
        for i, m in enumerate(self.contact_meta):
            r = m['reports_to']
            if r is not None and cids[i] and cids[r]:
                res = self.o.call('PATCH', f'/sobjects/Contact/{cids[i]}', {'ReportsToId': cids[r]})
                if isinstance(res, list):
                    self.warn.append(f'contact {i} ReportsTo: {str(res)[:150]}')
        roles = {cids[i]: m['acr_roles'] for i, m in enumerate(self.contact_meta) if m['acr_roles'] and cids[i]}
        if roles:
            for r in self.o.q(f"SELECT Id, ContactId FROM AccountContactRelation WHERE AccountId='{acc}' AND ContactId IN ('" + "','".join(roles) + "')"):
                res = self.o.call('PATCH', f"/sobjects/AccountContactRelation/{r['Id']}", {'Roles': roles[r['ContactId']]})
                if isinstance(res, list):
                    self.warn.append(f"ACR roles {r['ContactId']}: {str(res)[:150]}")
        ocr, comp = [], []
        for (o, _, _), oid, m in zip(self.opps, self.ids.get('opps') or [], self.opp_meta):
            if not oid:
                continue
            ocr += [({**r, 'OpportunityId': oid, 'ContactId': cids[c]}, f"{o.get('Name')}: {r.get('Role')}") for c, r in m['roles'] if cids[c]]
            comp += [({**c, 'OpportunityId': oid}, f"{o.get('Name')}: {c.get('CompetitorName')}") for c in m['competitors']]
        self.ins_many('OpportunityContactRole', ocr)
        self.ins_many('OpportunityCompetitor', comp)

    def ref_id(self, ref):
        kind, _, idx = ref.partition(':')
        ids = self.ids
        if kind in ('account', 'parent', 'lead'):
            return ids.get(kind)
        if ref == 'opp:chosen':
            return (ids.get('opps') or [None] * (self.chosen + 1))[self.chosen]
        if ref == 'order:linked':
            return ids.get('linked_order')
        lst = {'contact': ids.get('contacts'), 'opp': ids.get('opps'), 'order': ids.get('order_ids'), 'case': ids.get('cases')}[kind] or []
        return lst[int(idx)] if int(idx) < len(lst) else None

    def account_plan(self, acc):
        n, objs = self.aplan
        apid = self.ids['account_plan'] = self.ins('AccountPlan', {**n, 'AccountId': acc}, n.get('Name'))
        if not apid:
            return
        oids = self.ins_many('AccountPlanObjective', [({**o, 'AccountPlanId': apid}, o.get('Name')) for o, _ in objs])
        meas, rels = [], []
        for (o, ms), oid in zip(objs, oids):
            if oid:
                meas += [({**m, 'AccountPlanObjectiveId': oid}, m.get('Name')) for m, _ in ms]
                rels += [r for _, r in ms]
        mids = self.ins_many('AccountPlanObjectiveMeasure', meas)
        links = []
        for mid, refs in zip(mids, rels):
            for ref in refs:
                rid = self.ref_id(ref)
                if mid and rid:
                    links.append(({'AccountPlanObjectiveMeasureId': mid, 'ReferenceRecordId': rid}, ref))
                elif mid:
                    self.warn.append(f'account plan measure: related "{ref}" was not created')
        self.ins_many('AccountPlanObjMeasRela', links)

    def verify(self):
        o = self.o
        for obj, rid, label, dropped in self.created:
            if dropped:
                self.warn.append(f'{obj} "{label}": fields dropped by the org: {dropped}')
        if not self.ids.get('account'):
            return
        acc = self.ids['account']
        logo = o.q(f"SELECT Id FROM ContentDocumentLink WHERE LinkedEntityId='{acc}' AND ContentDocument.Title='logo' AND ContentDocument.FileExtension='jpg'")
        if not logo:
            self.warn.append('logo.jpg not linked to the Account')
        for r in o.q(f"SELECT Name, Amount FROM Opportunity WHERE AccountId='{acc}'"):
            self.check_amount(f'[post] opportunity "{r["Name"]}"', r['Amount'] or 0)

    def report(self, rep=None):
        L = self.prof['lightning']
        u = lambda obj, i: f'{L}/lightning/r/{obj}/{i}/view' if i else None
        out = {'errors': self.errors, 'warnings': self.warn,
               'counts': {k: sum(1 for c in self.created if c[0] == k) for k in sorted({c[0] for c in self.created})},
               'links': {'Lead': u('Lead', self.ids.get('lead')), 'Cuenta': u('Account', self.ids.get('account')),
                         'Oportunidad': u('Opportunity', (self.ids.get('opps') or [None] * (self.chosen + 1))[self.chosen]),
                         'Quote': u('Quote', self.ids.get('quote')),
                         'Cuenta matriz': u('Account', self.ids.get('parent')),
                         'Plan de cuenta': u('AccountPlan', self.ids.get('account_plan')),
                         'Oportunidad en riesgo': u('Opportunity', next((oid for oid, m in zip(self.ids.get('opps') or [], self.opp_meta) if m['risk']), None)),
                         'Leads': f'{L}/lightning/o/Lead/list?filterName=Recent' if self.ids.get('extra_leads') else None},
               'ids': {k: v for k, v in self.ids.items() if k != 'logo'}, 'logo': self.ids.get('logo')}
        if rep:
            out['coworker'] = rep
        os.makedirs(os.path.join(org_profile.CACHE_DIR, '..', 'runs'), exist_ok=True)
        json.dump(out, open(os.path.join(org_profile.CACHE_DIR, '..', 'runs', f"{self.ids.get('account', 'failed')}.json"), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(json.dumps(out, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--spec', required=True)
    ap.add_argument('--validate-only', action='store_true')
    ap.add_argument('--replicate', help='target alias for the Cowork copy, e.g. coworker')
    ap.add_argument('--allow-big', action='store_true')
    a = ap.parse_args()
    b = Build(a)
    b.prepare()
    b.plan()
    if b.errors:
        print('\nVALIDATION ERRORS (nothing was written):')
        for e in b.errors:
            print(' -', e)
        sys.exit(2)
    for w in b.warn:
        print(' warn:', w)
    if a.validate_only:
        print('\nVALID — run again without --validate-only to create.')
        return
    import time
    t0 = time.time()
    b.execute()
    b.verify()
    b.warn.append(f'build {time.time() - t0:.0f}s')
    t1 = time.time()
    rep = None
    if a.replicate and b.ids.get('account'):
        s, t = b.o, Org(a.replicate)
        s.dup_allow = True
        r = Replicator(s, t, False)
        r.run(b.ids['account'], b.ids.get('lead'), '', [x for x in b.ids.get('extra_leads') or [] if x])
        errs = [x for x in r.report if x[2] == 'ERROR']
        rep = {'errors': errs, 'Cuenta': f"{t.light}/lightning/r/Account/{r.map.get(b.ids['account'])}/view"}
        if b.ids.get('lead') in r.map:
            rep['Lead'] = f"{t.light}/lightning/r/Lead/{r.map[b.ids['lead']]}/view"
        ch = b.ids['opps'][b.chosen]
        if ch in r.map:
            rep['Oportunidad'] = f"{t.light}/lightning/r/Opportunity/{r.map[ch]}/view"
        if b.ids.get('quote') in r.map:
            rep['Quote'] = f"{t.light}/lightning/r/Quote/{r.map[b.ids['quote']]}/view"
        if b.ids.get('account_plan') in r.map:
            rep['Plan de cuenta'] = f"{t.light}/lightning/r/AccountPlan/{r.map[b.ids['account_plan']]}/view"
    if rep:
        b.warn.append(f'coworker copy {time.time() - t1:.0f}s')
    b.report(rep)


if __name__ == '__main__':
    main()
