"""Build the whole Service Cloud demo scenario from ONE JSON spec: validate -> insert -> verify -> links.

Usage:
  python build_service_demo.py --org demos2026 --spec spec.json --validate-only   # no DML: errors + plan table
  python build_service_demo.py --org demos2026 --spec spec.json

Claude only writes the creative content (spec format: ../references/spec-format.md). Everything else — Ids,
dependency order, SLA start times per scenario, milestone traffic light (completed / running / overdue), backdated
CreatedDate, owner (agent vs queue), MessagingEndUser reuse, WhatsApp key format, conversation sequence, email threading,
incident / swarm / voice call / CSAT / callback / return order, verification and final links — lives here.
Fix new failures HERE, once, and log them in ../CHANGELOG.md.
"""
import argparse, datetime, json, os, re, sys, time, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(__file__))
from sf_org import Org
import org_profile

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'runs')
UTC = datetime.timezone.utc
# scenario -> defaults. sla_h = hours ago the SLA clock started (also CreatedDate when audit fields are on);
# owner = agent | queue; ms = milestone policy: first (only the first one completed in time), due (every milestone
# already past its target completed in time, the rest running), all (all completed, then the case is closed), None.
# ent = False -> the case has no Entitlement (history). overdue = phone_breach is the only case that must show red.
SCENARIOS = {
    'whatsapp_bot': {'Origin': 'WhatsApp', 'Status': 'Working', 'Priority': 'High', 'sla_h': 3, 'owner': 'agent', 'ms': 'first'},
    'email': {'Origin': 'Email', 'Status': 'Waiting on Customer', 'Priority': 'Medium', 'sla_h': 20, 'owner': 'agent', 'ms': 'due'},
    'phone_breach': {'Origin': 'Phone', 'Status': 'Escalated', 'Priority': 'Critical', 'sla_h': 50, 'owner': 'agent',
                     'IsEscalated': True, 'ms': 'first', 'overdue': True},
    'web_queue': {'Origin': 'Website', 'Status': 'New', 'Priority': 'High', 'sla_h': 0.3, 'owner': 'queue', 'ms': None},
    'closed': {'Origin': 'Email', 'Status': 'Closed', 'Priority': 'Low', 'sla_h': 30, 'owner': 'agent', 'ms': 'all'},
    'incident': {'Origin': 'Website', 'Status': 'New', 'Priority': 'High', 'sla_h': 1.5, 'owner': 'queue', 'ms': None},
    'history': {'Origin': 'Phone', 'Status': 'Closed', 'Priority': 'Medium', 'sla_h': 24 * 90, 'owner': 'agent', 'ms': None,
                'ent': False},
}
CORE = ('whatsapp_bot', 'email', 'phone_breach', 'web_queue')
ACTOR = {'bot': 'Bot', 'cliente': 'EndUser', 'enduser': 'EndUser', 'customer': 'EndUser', 'agente': 'Agent',
         'agent': 'Agent', 'system': 'System', 'sistema': 'System', 'escalate': 'System', 'escalamiento': 'System'}


def now():
    return datetime.datetime.now(UTC).replace(microsecond=0)


def iso(dt):
    return dt.strftime('%Y-%m-%dT%H:%M:%S.000+0000')


def parse(s):
    return datetime.datetime.strptime(s[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=UTC)


def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '-', s).strip('-')[:200]


class Build:
    def __init__(self, a):
        self.a = a
        self.prof = org_profile.load(a.org)
        self.spec = json.load(open(a.spec, encoding='utf-8'))
        self.errors, self.warn, self.created, self.ids = [], [], [], {}
        self.o = None
        self.links_extra = {}

    def org(self):
        if not self.o:
            self.o = Org(self.a.org)
        return self.o

    # ---------------- validation / normalization ----------------
    def fields(self, obj):
        od = self.prof['objects'].get(obj)
        if not od:
            self.errors.append(f'{obj} not available in org {self.prof["alias"]} (refresh the cache with org_profile.py --refresh)')
            return {}
        return od['fields']

    def has(self, obj, field):
        return field in ((self.prof['objects'].get(obj) or {}).get('fields') or {})

    def norm(self, obj, rec, where):
        fs, out = self.fields(obj), {}
        for k, v in rec.items():
            if k.startswith('_') or v is None:
                continue
            f = fs.get(k)
            if not f:
                self.errors.append(f'{where}: field {obj}.{k} does not exist / not createable')
                continue
            if f.get('pl') and f['t'] == 'picklist' and v not in f['pl']:
                self.errors.append(f'{where}: {obj}.{k}="{v}" not in picklist {f["pl"]}')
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

    def pick(self, lst, key, val, where, label):
        hit = [x for x in lst if x[key].lower() == str(val).lower()]
        if not hit:
            self.errors.append(f'{where}: {label} "{val}" not found — options: {[x[key] for x in lst][:30]}')
            return None
        return hit[0]

    def check_turns(self, conv, where, need):
        actors = [ACTOR.get(str(t[0]).lower()) for t in conv]
        if None in actors:
            self.errors.append(f'{where}: actors must be one of {sorted(set(ACTOR))}')
        for a in need:
            if a not in actors:
                self.errors.append(f'{where}: needs at least one turn of actor {a}')

    def prepare(self):
        s, p = self.spec, self.prof
        self.audit = self.has('Case', 'CreatedDate')
        if not self.audit:
            self.warn.append('running user cannot set audit fields (CreatedDate): cases will show "created today"; '
                             'history cases keep their SLA start in the past but CreatedDate/ClosedDate = now')
        self.acc_id = s.get('account_id')
        if not self.acc_id:
            self.errors.append('account_id is required (the Account is reused, never created)')
        # agent + queue + channel
        me = p['me']
        users = p['agents'] + [{'id': me['id'], 'n': me['name']}]
        if s.get('agent'):
            ag = self.pick(users, 'n', s['agent'], 'agent', 'Service user')
            self.agent = ag or {'id': me['id'], 'n': me['name']}
        else:
            self.agent = {'id': me['id'], 'n': me['name']}
        if not me['service_user'] and self.agent['id'] == me['id']:
            self.warn.append(f'agent {me["name"]} has no Service Cloud User license: cases are owned by them but they '
                             'cannot accept Omni-Channel work — consider "agent": "Brenda Service" or another SDO-Service user')
        if 'service_planner_users' in p and self.agent['n'] not in p['service_planner_users']:
            self.warn.append(f'agent {self.agent["n"]} has no ServicePlannerUser permission set: Service Assistant will not '
                             f'show on the case for them (users with it: {p["service_planner_users"][:8]})')
        qdev = s.get('queue', 'SDO_Service_Priority')
        self.queue = self.pick(p['queues'], 'dev', qdev, 'queue', 'Case queue')
        wa = [c for c in p['channels'] if c['type'] == 'WhatsApp']
        self.channel = self.pick(p['channels'], 'dev', s['channel'], 'channel', 'Messaging channel') if s.get('channel') else (wa[-1] if wa else None)
        # contacts
        self.contacts = []
        for i, c in enumerate(s.get('contacts', [])):
            if c.get('_id'):
                self.contacts.append({'_id': c['_id']})
                continue
            n = self.norm('Contact', c, f'contacts[{i}]')
            self.require('Contact', n, f'contacts[{i}]', auto=('AccountId',))
            for k in ('FirstName', 'Email', 'Phone'):
                if not n.get(k):
                    self.errors.append(f'contacts[{i}]: {k} is required by this skill (WhatsApp key / email thread / voice call)')
            self.contacts.append(n)
        if not self.contacts:
            self.errors.append('at least 1 contact is required')
        # entitlement — BasicSupportProcess (hours: FR 2-4 h, Solution 24 h, Close 32-40 h) gives a readable traffic light;
        # Premium Service expires everything in 10-90 min, so every case ended up red (corrida Clínica Pasteur).
        e = s.get('entitlement') or {}
        if e.get('_id'):
            self.ent = {'_id': e['_id']}
            self.bh = None
        else:
            dflt = 'BasicSupportProcess' if any(x['n'] == 'BasicSupportProcess' for x in p['sla']) else 'Premium Service'
            sla = self.pick(p['sla'], 'n', e.get('_sla', dflt), 'entitlement._sla', 'SLA process')
            bhs = p['business_hours']
            bh = self.pick(bhs, 'n', e['_business_hours'], 'entitlement._business_hours', 'Business hours') if e.get('_business_hours') \
                else next((b for b in bhs if b['default']), bhs[0] if bhs else None)
            self.bh = bh['id'] if bh else None
            today = datetime.date.today()
            self.ent = self.norm('Entitlement', {'StartDate': str(today - datetime.timedelta(days=180)),
                                                 'EndDate': str(today + datetime.timedelta(days=185)), **e}, 'entitlement')
            if sla:
                self.ent['SlaProcessId'] = sla['id']
            if self.bh:
                self.ent['BusinessHoursId'] = self.bh
            self.ent['_sla_name'] = sla['n'] if sla else '?'
            self.require('Entitlement', self.ent, 'entitlement', auto=('AccountId',))
        # knowledge
        self.kb = []
        for i, k in enumerate(s.get('knowledge', [])):
            if k.get('_id'):
                hit = [x for x in p['articles'] if x['id'] == k['_id']]
                if not hit:
                    self.errors.append(f'knowledge[{i}]: published article {k["_id"]} not found (search with org_profile.py --kb)')
                    continue
                self.kb.append({'_reuse': hit[0]})
                continue
            # User rule 2026-10-14: this skill never creates Knowledge articles, only reuses published ones.
            self.errors.append(f'knowledge[{i}]: creating Knowledge articles is disabled for this skill. '
                               'Reuse a published article with {"_id": ...} (search with org_profile.py --kb) or leave "knowledge" empty.')
        # quick text
        self.qts = [self.norm('QuickText', q, f'quicktext[{i}]') for i, q in enumerate(s.get('quicktext', []))]
        # cases
        rt = (p['objects'].get('Case') or {}).get('rt', {}).get(s.get('case_rt', 'SDO_Service_Case'))
        self.cases, seen = [], set()
        for i, c in enumerate(s.get('cases', [])):
            where = f'cases[{i}]'
            sc = c.get('_scenario')
            if sc not in SCENARIOS:
                self.errors.append(f'{where}: _scenario must be one of {list(SCENARIOS)}')
                continue
            seen.add(sc)
            d = SCENARIOS[sc]
            base = {k: v for k, v in d.items() if k[0].isupper()}
            n = self.norm('Case', {**base, **c}, where)
            if rt:
                n['RecordTypeId'] = rt
            for k in ('Subject', 'Description'):
                if not n.get(k):
                    self.errors.append(f'{where}: {k} is required by this skill')
            ci = c.get('_contact', 0)
            if ci >= len(self.contacts):
                self.errors.append(f'{where}: _contact {ci} out of range')
            if sc == 'history':
                sla_h = float(c.get('_days_ago', 90)) * 24
            else:
                sla_h = float(c.get('_sla_hours_ago', d['sla_h']))
            start = now() - datetime.timedelta(hours=sla_h)
            n['SlaStartDate'] = iso(start)
            if self.audit:
                n['CreatedDate'] = iso(start)
            use_ent = d.get('ent', True)
            if use_ent and self.bh and 'BusinessHoursId' in self.fields('Case'):
                n['BusinessHoursId'] = self.bh
            n.pop('ClosedDate', None)
            final_status = n.get('Status')
            if sc == 'history' and self.audit and self.has('Case', 'ClosedDate'):
                n['ClosedDate'] = iso(start + datetime.timedelta(hours=float(c.get('_resolution_hours', 20))))
            elif final_status == 'Closed' and use_ent:
                # Closed milestones exit the entitlement process and can no longer be completed: insert open, complete, close.
                n['Status'] = 'Working'
            owner = c.get('_owner', d['owner'])
            n['OwnerId'] = (self.queue or {}).get('id') if owner == 'queue' else self.agent['id']
            conv = c.get('_conversation') or []
            if sc == 'whatsapp_bot':
                if not self.channel:
                    self.errors.append(f'{where}: no active WhatsApp messaging channel in the org')
                if len(conv) < 4:
                    self.errors.append(f'{where}: _conversation needs >= 4 turns (bot, customer, escalation, agent)')
                self.check_turns(conv, f'{where}._conversation', ('System', 'Agent'))
            if sc == 'email' and len(c.get('_emails') or []) < 2:
                self.errors.append(f'{where}: _emails needs >= 2 messages (inbound + reply)')
            for j in c.get('_kb', []):
                if j >= len(s.get('knowledge', [])):
                    self.errors.append(f'{where}: _kb index {j} out of range')
            tasks = []
            for j, t in enumerate(c.get('_tasks', [])):
                tn = self.norm('Task', t, f'{where}._tasks[{j}]')
                tn['ActivityDate'] = str(datetime.date.today() - datetime.timedelta(days=int(t.get('_days_ago', 0))))
                tn.setdefault('Status', 'Completed' if t.get('_days_ago', 0) > 0 else 'Not Started')
                tn['OwnerId'] = self.agent['id']
                tasks.append(tn)
            call = c.get('_call')
            if call:
                if not p.get('voice'):
                    self.errors.append(f'{where}._call: no Service Cloud Voice call center to copy (no inbound VoiceCall in the org)')
                self.fields('VoiceCall')
                if len(call.get('transcript') or []) < 2:
                    self.errors.append(f'{where}._call: transcript needs >= 2 turns')
                self.check_turns(call.get('transcript') or [], f'{where}._call.transcript', ('EndUser', 'Agent'))
            csat = c.get('_csat')
            if csat:
                self.fields('SurveyInvitation')
                csat['_survey_rec'] = self.pick(p.get('surveys', []), 'n', csat.get('_survey', 'Customer Satisfaction'),
                                                f'{where}._csat._survey', 'Survey')
                if not self.has('SurveyInvitation', 'Score__c'):
                    self.warn.append(f'{where}._csat: SurveyInvitation.Score__c does not exist here; only the invitation is created')
            cb = c.get('_callback')
            if cb:
                cb['_rec'] = self.norm('ContactRequest', {'RequestReason': 'Case', 'Status': 'New', 'PreferredChannel': 'Phone',
                                                          **cb}, f'{where}._callback')
            ret = c.get('_return')
            if ret:
                ret['_rec'] = self.norm('ReturnOrder', {'Status': 'Submitted', **ret}, f'{where}._return')
                ret['_lines'] = []
                for j, it in enumerate(ret.get('_items') or []):
                    ln = self.norm('ReturnOrderLineItem', {'QuantityReturned': 1, **it}, f'{where}._return._items[{j}]')
                    ln['_product'] = it.get('_product')
                    if not it.get('_product'):
                        self.errors.append(f'{where}._return._items[{j}]: _product (ProductCode or Name) is required')
                    ret['_lines'].append(ln)
                if not ret['_lines']:
                    self.errors.append(f'{where}._return: needs >= 1 item in _items')
            self.cases.append({'sc': sc, 'rec': n, 'contact': ci, 'conv': conv, 'emails': c.get('_emails') or [],
                               'kb': c.get('_kb', []), 'comments': c.get('_comments', []), 'tasks': tasks,
                               'bot': c.get('_bot_name', self.spec.get('bot_name', 'Asistente virtual')),
                               'status': final_status, 'ent': use_ent, 'mpol': d['ms'], 'call': call, 'csat': csat,
                               'callback': cb, 'ret': ret})
        miss = [x for x in CORE if x not in seen]
        if miss:
            self.warn.append(f'scenarios not covered: {miss} (the base demo has one case per core scenario)')
        self.by_sc = {}
        for c in self.cases:
            self.by_sc.setdefault(c['sc'], []).append(c)
        # incident (Incident Management): links every `incident` case + the scenarios in _link
        inc = s.get('incident')
        self.incident = None
        if inc:
            n = self.norm('Incident', {'Status': 'In Progress', 'Impact': 'High', 'Urgency': 'High', 'Priority': 'Critical',
                                       'ReportedMethod': 'Case', **inc}, 'incident')
            self.require('Incident', n, 'incident')
            for sc in inc.get('_link', []):
                if sc not in self.by_sc:
                    self.errors.append(f'incident._link: no case with scenario "{sc}"')
            if not self.by_sc.get('incident'):
                self.warn.append('incident: no cases with _scenario "incident" — the incident will only link the _link scenarios')
            self.incident = {'rec': n, 'hours': float(inc.get('_hours_ago', 2)), 'link': inc.get('_link', [])}
        # swarm (Swarming) on one case
        sw = s.get('swarm')
        self.swarm = None
        if sw:
            n = self.norm('Swarm', {'Status': 'In Progress', 'UsageType': 'Swarming', 'CollaborationTool': 'None', **sw}, 'swarm')
            target = sw.get('_case', 'phone_breach')
            if target not in self.by_sc:
                self.errors.append(f'swarm._case: no case with scenario "{target}"')
            members = [self.pick(users, 'n', m, 'swarm._members', 'Service user') for m in sw.get('_members', [])]
            if not members:
                self.errors.append('swarm._members: at least 1 user (name of an active Service user)')
            self.swarm = {'rec': n, 'case': target, 'members': [m for m in members if m], 'hours': float(sw.get('_hours_ago', 20))}

    def plan(self):
        rows = [('Account (reusada)', 1, self.acc_id or '?'),
                ('Contact', len(self.contacts), ', '.join(c.get('_id') or f"{c.get('FirstName')} {c.get('LastName')}" for c in self.contacts)),
                ('Entitlement', 1, self.ent.get('_id') or f"{self.ent.get('Name')} — SLA {self.ent.get('_sla_name')}"),
                ('Knowledge', len(self.kb), ' | '.join(k['_reuse']['t'] + ' (reusado)' for k in self.kb)),
                ('QuickText', len(self.qts), ', '.join(q.get('Name', '?') for q in self.qts))]
        for c in self.cases:
            r = c['rec']
            own = 'cola ' + self.queue['dev'] if self.queue and r['OwnerId'] == self.queue['id'] else self.agent['n']
            age = (now() - parse(r['SlaStartDate'])).total_seconds() / 3600
            age = f'{age / 24:.0f} d' if age >= 48 else f'{age:.1f} h'
            rows.append((f"Case [{c['sc']}]", 1, f"{r.get('Subject')} — {r.get('Origin')}/{c['status']}/{r.get('Priority')} — {own} — hace {age}"))
            if c['sc'] == 'whatsapp_bot':
                rows.append(('  MessagingSession', 1, f"{self.channel['dev'] if self.channel else '?'} — {len(c['conv'])} mensajes, bot→agente"))
            if c['emails']:
                rows.append(('  EmailMessage', len(c['emails']), ''))
            if c['kb']:
                rows.append(('  CaseArticle', len(c['kb']), ''))
            if c['comments'] or c['tasks']:
                rows.append(('  CaseComment / Task', f"{len(c['comments'])} / {len(c['tasks'])}", ''))
            if c['call']:
                rows.append(('  VoiceCall', 1, f"{len(c['call'].get('transcript') or [])} turnos de transcripción, {c['call'].get('minutes', 6)} min"))
            if c['csat']:
                rows.append(('  SurveyInvitation (CSAT)', 1, f"puntaje {c['csat'].get('score')} — {(c['csat'].get('_survey_rec') or {}).get('n')}"))
            if c['callback']:
                rows.append(('  ContactRequest', 1, (c['callback'].get('RequestDescription') or '')[:80]))
            if c['ret']:
                rows.append(('  ReturnOrder', len(c['ret']['_lines']), ', '.join(str(x['_product']) for x in c['ret']['_lines'])))
        if self.incident:
            linked = len(self.by_sc.get('incident', [])) + sum(len(self.by_sc.get(x, [])) for x in self.incident['link'])
            rows.append(('Incident', 1, f"{self.incident['rec'].get('Subject')} — {linked} casos vinculados"))
        if self.swarm:
            rows.append(('Swarm', 1, f"{self.swarm['rec'].get('Name')} — caso {self.swarm['case']} — "
                                     f"{', '.join(m['n'] for m in self.swarm['members'])}"))
        w = max(len(r[0]) for r in rows)
        print('PLAN')
        for r in rows:
            print(f'  {r[0]:<{w}}  {str(r[1]):>5}  {r[2]}')
        print(f"  Agente: {self.agent['n']} | Cola: {(self.queue or {}).get('dev')} | Canal WhatsApp: {(self.channel or {}).get('dev')}"
              f" | CreatedDate retrodatado: {'sí' if self.audit else 'no'}")
        print('  Macros existentes (se muestran, no se crean):', self.prof['macros'])

    # ---------------- execution ----------------
    def ins(self, obj, body, label):
        rid, err = self.org().create(obj, body)
        if rid:
            self.created.append((obj, rid, label))
        else:
            self.errors.append(f'{label}: {err}')
        return rid

    def ins_many(self, obj, items):
        res = self.org().create_many(obj, [b for b, _ in items]) if items else []
        out = []
        for (b, label), (rid, err) in zip(items, res):
            if rid:
                self.created.append((obj, rid, label))
            else:
                self.errors.append(f'{label}: {err}')
            out.append(rid)
        return out

    def execute(self):
        o = self.org()
        acc = o.q(f"SELECT Id, Name FROM Account WHERE Id='{self.acc_id}'")
        if not acc:
            self.errors.append(f'Account {self.acc_id} not found in {self.a.org}')
            return
        self.acc_name = acc[0]['Name']
        # 1 contacts
        new = [(dict(c, AccountId=self.acc_id), f'contact {c.get("LastName")}') for c in self.contacts if '_id' not in c]
        ids = iter(self.ins_many('Contact', new))
        self.contact_ids = [c['_id'] if '_id' in c else next(ids) for c in self.contacts]
        cq = {r['Id']: r for r in o.q("SELECT Id, FirstName, LastName, Email, Phone, MobilePhone FROM Contact WHERE Id IN ('"
                                      + "','".join(x for x in self.contact_ids if x) + "')")}
        self.contact_rows = [cq.get(x, {}) for x in self.contact_ids]
        # 2 entitlement
        if '_id' in self.ent:
            self.ent_id = self.ent['_id']
        else:
            body = {k: v for k, v in self.ent.items() if not k.startswith('_')}
            self.ent_id = self.ins('Entitlement', dict(body, AccountId=self.acc_id), 'entitlement')
        # 3 knowledge — only reused published articles
        self.kb_ids = [(k['_reuse']['id'], k['_reuse']['ka'], k['_reuse']['t']) for k in self.kb]
        # 4 quick text
        self.ins_many('QuickText', [(q, f'quicktext {q.get("Name")}') for q in self.qts])
        # 5 cases
        items = []
        for c in self.cases:
            r = dict(c['rec'], AccountId=self.acc_id)
            if self.contact_ids[c['contact']]:
                r['ContactId'] = self.contact_ids[c['contact']]
            if self.ent_id and c['ent']:
                r['EntitlementId'] = self.ent_id
            items.append((r, f"case [{c['sc']}] {r.get('Subject')}"))
        for c, rid in zip(self.cases, self.ins_many('Case', items)):
            c['id'] = rid
        # demos2026 auto-assigns the Account's Entitlement on insert: history cases would show 3 overdue milestones.
        # Clearing EntitlementId removes their CaseMilestone and keeps the backdated ClosedDate (verified 2026-10-23).
        for c in self.cases:
            if c.get('id') and not c['ent']:
                cur = o.q(f"SELECT EntitlementId FROM Case WHERE Id='{c['id']}'")
                if cur and cur[0]['EntitlementId']:
                    err = o.update('Case', c['id'], {'EntitlementId': None})
                    if err:
                        self.warn.append(f"case [{c['sc']}]: could not clear the auto-assigned Entitlement: {err}")
        # 6 per-case children
        for c in self.cases:
            if not c.get('id'):
                continue
            cid, who = c['id'], self.contact_ids[c['contact']]
            arts = [(({'CaseId': cid, 'KnowledgeArticleId': self.kb_ids[j][1]}), f'case-article {j}') for j in c['kb'] if self.kb_ids[j][1]]
            self.ins_many('CaseArticle', arts)
            self.ins_many('CaseComment', [({'ParentId': cid, 'CommentBody': t, 'IsPublished': False}, 'case comment') for t in c['comments']])
            self.ins_many('Task', [(dict(t, WhatId=cid, **({'WhoId': who} if who else {})), f'task {t.get("Subject")}') for t in c['tasks']])
            if c['emails']:
                self.emails(c)
            if c['sc'] == 'whatsapp_bot' and self.channel:
                self.messaging(c)
            if c['call']:
                self.voice_call(c)
            if c['callback']:
                self.callback(c)
            if c['ret']:
                self.return_order(c)
        # 7 SLA traffic light, then final status (closing + automation that moves Status when a milestone completes)
        self.milestones()
        for c in self.cases:
            if c['csat'] and c.get('id'):
                self.csat(c)
        # 8 incident + swarm
        if self.incident:
            self.make_incident()
        if self.swarm:
            self.make_swarm()

    def emails(self, c):
        ct = self.contact_rows[c['contact']]
        support = self.spec.get('support_email', 'soporte@' + slug(self.acc_name).lower().replace('-', '') + '.com')
        sla_start = parse(c['rec']['SlaStartDate'])
        items = []
        for j, m in enumerate(c['emails']):
            inbound = m.get('in', j % 2 == 0)
            when = min(sla_start + datetime.timedelta(hours=float(m.get('hours_after', j * 3))), now() - datetime.timedelta(minutes=5))
            items.append(({'ParentId': c['id'], 'Incoming': inbound, 'Status': '1' if inbound else '3',
                           'FromAddress': ct.get('Email') if inbound else support,
                           'FromName': f"{ct.get('FirstName', '')} {ct.get('LastName', '')}".strip() if inbound else self.agent['n'],
                           'ToAddress': support if inbound else ct.get('Email'),
                           'Subject': m.get('subject') or ('RE: ' if j else '') + c['rec']['Subject'],
                           'TextBody': m['body'], 'HtmlBody': '<p>' + m['body'].replace('\n', '<br>') + '</p>',
                           'MessageDate': iso(when)}, f'email {j}'))
        self.ins_many('EmailMessage', items)

    def end_user(self, ch, key, c):
        o = self.org()
        ex = o.q(f"SELECT Id FROM MessagingEndUser WHERE MessagingChannelId='{ch['id']}' AND MessagingPlatformKey='{key}' LIMIT 1")
        if ex:
            o.update('MessagingEndUser', ex[0]['Id'], {'AccountId': self.acc_id, 'ContactId': self.contact_ids[c['contact']]})
            return ex[0]['Id']
        return self.ins('MessagingEndUser', {'Name': key, 'MessagingChannelId': ch['id'], 'MessageType': 'WhatsApp',
                                             'MessagingPlatformKey': key, 'AccountId': self.acc_id,
                                             'ContactId': self.contact_ids[c['contact']]}, 'messaging end user')

    def messaging(self, c):
        o, ct = self.org(), self.contact_rows[c['contact']]
        key = re.sub(r'\D', '', ct.get('MobilePhone') or ct.get('Phone') or '')
        if len(key) < 8:
            self.errors.append('whatsapp_bot: contact has no usable phone for the WhatsApp key')
            return
        start = parse(c['rec']['SlaStartDate'])
        times = [start + datetime.timedelta(minutes=2 * j) for j in range(len(c['conv']) + 1)]
        esc = next(j for j, t in enumerate(c['conv']) if ACTOR[str(t[0]).lower()] == 'System')
        # A MessagingEndUser holds a single session (DUPLICATE_VALUE on ChannelEndUserFormula, seen 2026-10-23 when the
        # contact was reused from an earlier run): fall back to the other active WhatsApp channels.
        chans = [self.channel] + [x for x in self.prof['channels'] if x['type'] == 'WhatsApp' and x['id'] != self.channel['id']]
        ms, errs = None, []
        for ch in chans:
            meu = self.end_user(ch, key, c)
            if not meu:
                return
            ms, err = o.create('MessagingSession', {'MessagingChannelId': ch['id'], 'MessagingEndUserId': meu, 'Status': 'Ended',
                                                    'Origin': 'InboundInitiated', 'AgentType': 'BotToAgent', 'CaseId': c['id'],
                                                    'OwnerId': self.agent['id'], 'StartTime': iso(times[0]),
                                                    'AcceptTime': iso(times[esc + 1]), 'EndTime': iso(times[-1])})
            if ms:
                self.created.append(('MessagingSession', ms, 'messaging session'))
                if ch['id'] != self.channel['id']:
                    self.warn.append(f"messaging session created on channel {ch['dev']}: the contact already has a session on {self.channel['dev']}")
                break
            errs.append(f"{ch['dev']}: {err}")
            if 'DUPLICATE_VALUE' not in (err or ''):
                break
        if not ms:
            self.errors.append('messaging session: ' + ' | '.join(errs) + ' — use a new contact (new phone) for the whatsapp_bot case')
            return
        c['ms'] = ms
        name = f"{ct.get('FirstName', '')} {ct.get('LastName', '')}".strip()
        items = []
        for j, (actor, text) in enumerate(c['conv']):
            at = ACTOR[str(actor).lower()]
            e = {'ConversationId': ms, 'Seq': j + 1, 'EntryTime': iso(times[j]), 'ActorType': at,
                 'EntryType': 'BotEscalated' if at == 'System' else 'Text', 'Message': text,
                 'ActorName': {'Bot': c['bot'], 'EndUser': name, 'Agent': self.agent['n'], 'System': 'Sistema'}[at]}
            if at == 'Agent':
                e['ActorId'] = self.agent['id']
            items.append((e, f'conversation entry {j + 1}'))
        self.ins_many('ConversationEntry', items)
        self.fix_stray_messaging_case(c)

    def fix_stray_messaging_case(self, c):
        # demos2026: una automatización crea "Support WhatsApp Conversation with <Contacto>" (Origin SMS) y repunta
        # MessagingSession.CaseId a ese caso. Se espera a que aparezca, se devuelve CaseId y se borra el caso extra.
        o = self.org()
        for _ in range(6):
            cur = o.q(f"SELECT CaseId FROM MessagingSession WHERE Id = '{c['ms']}'")
            stray = cur[0]['CaseId'] if cur else None
            if stray and stray != c['id']:
                o.update('MessagingSession', c['ms'], {'CaseId': c['id']})
                sub = o.q(f"SELECT Subject FROM Case WHERE Id = '{stray}'")
                if sub and sub[0]['Subject'].startswith('Support WhatsApp Conversation'):
                    o.call('DELETE', f'/sobjects/Case/{stray}')
                    self.warn.append(f'Caso extra de la automatización de WhatsApp borrado ({stray}); sesión repuntada al caso whatsapp_bot')
                return
            time.sleep(5)

    def voice_call(self, c):
        # Service Cloud Voice: VoiceCall copiando el call center de una llamada real de la org; la transcripción va en
        # ConversationEntry con ConversationId = VoiceCall (verificado 2026-10-23). Al insertar se crea un EngagementAttendee.
        v, call, ct = self.prof['voice'], c['call'], self.contact_rows[c['contact']]
        start = parse(c['rec']['SlaStartDate']) + datetime.timedelta(hours=float(call.get('hours_after', 0.05)))
        dur = int(float(call.get('minutes', 6)) * 60)
        frm = '+' + re.sub(r'\D', '', ct.get('MobilePhone') or ct.get('Phone') or '')
        body = {'CallCenterId': v['call_center'], 'VendorType': v['vendor'], 'CallType': 'Inbound', 'FromPhoneNumber': frm,
                'ToPhoneNumber': self.spec.get('support_phone') or v['to'], 'CallStartDateTime': iso(start),
                'CallAcceptDateTime': iso(start + datetime.timedelta(seconds=25)),
                'CallEndDateTime': iso(start + datetime.timedelta(seconds=dur)), 'CallDurationInSeconds': dur,
                'RelatedRecordId': c['id'], 'OwnerId': self.agent['id'], 'CallDisposition': 'completed',
                'Description': call.get('description') or c['rec'].get('Subject')}
        if self.has('VoiceCall', 'Case__c'):
            body['Case__c'] = c['id']
        if self.has('VoiceCall', 'Contact__c') and self.contact_ids[c['contact']]:
            body['Contact__c'] = self.contact_ids[c['contact']]
        vc = self.ins('VoiceCall', body, 'voice call')
        if not vc:
            return
        c['vc'] = vc
        name = f"{ct.get('FirstName', '')} {ct.get('LastName', '')}".strip()
        turns = call['transcript']
        step = max(10, (dur - 30) // max(1, len(turns)))
        items = []
        for j, (actor, text) in enumerate(turns):
            at = ACTOR[str(actor).lower()]
            e = {'ConversationId': vc, 'Seq': j + 1, 'EntryTime': iso(start + datetime.timedelta(seconds=30 + step * j)),
                 'ActorType': at, 'EntryType': 'Text', 'Message': text,
                 'ActorName': {'EndUser': name, 'Agent': self.agent['n'], 'Bot': c['bot'], 'System': 'Sistema'}[at]}
            if at == 'Agent':
                e['ActorId'] = self.agent['id']
            items.append((e, f'voice transcript {j + 1}'))
        self.ins_many('ConversationEntry', items)

    def callback(self, c):
        ct = self.contact_rows[c['contact']]
        body = dict(c['callback']['_rec'], WhatId=c['id'], OwnerId=self.agent['id'])
        if self.contact_ids[c['contact']]:
            body['WhoId'] = self.contact_ids[c['contact']]
        body.setdefault('PreferredPhone', ct.get('MobilePhone') or ct.get('Phone'))
        c['cr'] = self.ins('ContactRequest', body, 'contact request (callback)')

    def return_order(self, c):
        o, ret = self.org(), c['ret']
        ro = self.ins('ReturnOrder', dict(ret['_rec'], CaseId=c['id'], AccountId=self.acc_id,
                                          **({'ContactId': self.contact_ids[c['contact']]} if self.contact_ids[c['contact']] else {})),
                      'return order')
        if not ro:
            return
        c['ro'] = ro
        items = []
        for ln in ret['_lines']:
            key = str(ln['_product']).replace("'", "\\'")
            hit = o.q(f"SELECT Id FROM Product2 WHERE IsActive=true AND (ProductCode='{key}' OR Name='{key}') LIMIT 1") or \
                o.q(f"SELECT Id FROM Product2 WHERE IsActive=true AND Name LIKE '%{key}%' LIMIT 1")
            if not hit:
                self.errors.append(f'return order: product "{ln["_product"]}" not found (ProductCode or Name)')
                continue
            items.append(({k: v for k, v in ln.items() if not k.startswith('_')} | {'ReturnOrderId': ro, 'Product2Id': hit[0]['Id']},
                          f'return line {ln["_product"]}'))
        self.ins_many('ReturnOrderLineItem', items)

    def milestones(self):
        """SLA traffic light. Completing a milestone fires the org's milestone actions (they can move Case.Status), and a
        closed case exits the process (its milestones can't be completed any more) — so: complete, then re-apply Status."""
        o, t_now = self.org(), now()
        for c in self.cases:
            if not c.get('id') or not (c['ent'] and self.ent_id):
                continue
            if c['mpol']:
                ms = o.q(f"SELECT Id, MilestoneType.Name, StartDate, TargetDate FROM CaseMilestone WHERE CaseId='{c['id']}' "
                         'ORDER BY TargetDate')
                if c['mpol'] == 'first':
                    # BasicSupportProcess only adds First Response for some priorities: never complete another milestone instead
                    pick = [m for m in ms if re.search(r'first response|primera respuesta', m['MilestoneType']['Name'], re.I)][:1]
                elif c['mpol'] == 'due':
                    pick = [m for m in ms if parse(m['TargetDate']) < t_now]
                else:
                    pick = ms
                for m in pick:
                    st, tg = parse(m['StartDate']), parse(m['TargetDate'])
                    if c['mpol'] == 'first':
                        done = st + min(datetime.timedelta(minutes=3), (tg - st) / 2)
                    else:
                        done = tg - min(datetime.timedelta(minutes=30), (tg - st) / 4)
                    done = max(st + datetime.timedelta(minutes=1), min(done, t_now - datetime.timedelta(minutes=1)))
                    err = o.update('CaseMilestone', m['Id'], {'CompletionDate': iso(done)})
                    if err:
                        self.warn.append(f"case [{c['sc']}] milestone {m['MilestoneType']['Name']}: {err}")
            cur = o.q(f"SELECT Status FROM Case WHERE Id='{c['id']}'")
            if cur and cur[0]['Status'] != c['status']:
                err = o.update('Case', c['id'], {'Status': c['status']})
                if err:
                    self.errors.append(f"case [{c['sc']}]: could not set Status={c['status']}: {err}")

    def csat(self, c):
        cs = c['csat']
        if not cs.get('_survey_rec'):
            return
        body = {'Name': (f"CSAT {cs.get('score', '')}/5 — " + c['rec']['Subject'])[:80], 'SurveyId': cs['_survey_rec']['id']}
        if self.contact_ids[c['contact']]:
            body['ParticipantId'] = self.contact_ids[c['contact']]
            if self.prof.get('networks'):
                # sin CommunityId falla con "Select the Experience Cloud site that this participant belongs to"
                body['CommunityId'] = self.prof['networks'][0]['id']
        if self.has('SurveyInvitation', 'Case__c'):
            body['Case__c'] = c['id']
        if self.has('SurveyInvitation', 'Score__c') and cs.get('score') is not None:
            body['Score__c'] = cs['score']
        inv = self.ins('SurveyInvitation', body, 'survey invitation (CSAT)')
        if inv:
            c['si'] = inv
            self.ins('SurveySubject', {'Name': 'Caso', 'ParentId': inv, 'SubjectId': c['id']}, 'survey subject')

    def make_incident(self):
        inc = self.incident
        st = now() - datetime.timedelta(hours=inc['hours'])
        rec = dict(inc['rec'])
        for k in ('DetectedDateTime', 'StartDateTime'):
            if self.has('Incident', k):
                rec.setdefault(k, iso(st))
        iid = self.ins('Incident', rec, 'incident')
        if not iid:
            return
        self.incident['id'] = iid
        linked = self.by_sc.get('incident', []) + [c for sc in inc['link'] for c in self.by_sc.get(sc, [])]
        self.ins_many('CaseRelatedIssue', [({'CaseId': c['id'], 'RelatedIssueId': iid, 'RelationshipType': 'Root Cause'},
                                            f"incident link [{c['sc']}]") for c in linked if c.get('id')])

    def make_swarm(self):
        sw = self.swarm
        case = self.by_sc[sw['case']][0]
        if not case.get('id'):
            return
        st = max(parse(case['rec']['SlaStartDate']), now() - datetime.timedelta(hours=sw['hours']))
        sid = self.ins('Swarm', dict(sw['rec'], RelatedRecordId=case['id'], OwnerId=self.agent['id'], StartedDateTime=iso(st)), 'swarm')
        if not sid:
            return
        sw['id'] = sid
        self.ins_many('SwarmMember', [({'Name': f"Miembro del enjambre — {m['n']}"[:80], 'RelatedRecordId': case['id'], 'SwarmId': sid,
                                        'Status': 'In Progress', 'OwnerId': m['id'],
                                        'AssignedDateTime': iso(st + datetime.timedelta(minutes=5 + 7 * j))}, f"swarm member {m['n']}")
                                      for j, m in enumerate(sw['members'])])

    # ---------------- verification ----------------
    def verify(self):
        o = self.org()
        cids = [c['id'] for c in self.cases if c.get('id')]
        if not cids:
            return
        inn = "('" + "','".join(cids) + "')"
        rows = {r['Id']: r for r in o.q('SELECT Id, CaseNumber, Subject, Status, Origin, OwnerId, EntitlementId, ContactId, SlaStartDate, '
                                        f'Priority, CreatedDate, ClosedDate FROM Case WHERE Id IN {inn}')}
        mil = {}
        for m in o.q(f'SELECT CaseId, MilestoneType.Name, TargetDate, IsCompleted, IsViolated FROM CaseMilestone WHERE CaseId IN {inn}'):
            mil.setdefault(m['CaseId'], []).append(m)
        cnt = lambda soql: {r['k']: r['n'] for r in o.q(soql)}
        arts = cnt(f'SELECT CaseId k, COUNT(Id) n FROM CaseArticle WHERE CaseId IN {inn} GROUP BY CaseId')
        ems = cnt(f'SELECT ParentId k, COUNT(Id) n FROM EmailMessage WHERE ParentId IN {inn} GROUP BY ParentId')
        t_now = now()
        self.summary = []
        for c in self.cases:
            r = rows.get(c.get('id'))
            if not r:
                continue
            c['number'] = r['CaseNumber']
            for k in ('Subject', 'Status', 'Origin', 'OwnerId', 'Priority', 'SlaStartDate'):
                if not r.get(k):
                    self.errors.append(f"verify case {r['CaseNumber']}: {k} did not persist")
            if r['Status'] != c['status']:
                self.errors.append(f"verify case {r['CaseNumber']} [{c['sc']}]: Status is {r['Status']}, expected {c['status']}")
            if c['ent'] and self.ent_id and r.get('EntitlementId') != self.ent_id:
                self.errors.append(f"verify case {r['CaseNumber']}: EntitlementId did not persist")
            if self.audit and parse(r['CreatedDate']) > t_now - datetime.timedelta(minutes=5) and c['sc'] != 'web_queue':
                self.warn.append(f"case {r['CaseNumber']} [{c['sc']}]: CreatedDate was not backdated")
            ms_ = mil.get(c['id'], [])
            done = [m['MilestoneType']['Name'] for m in ms_ if m['IsCompleted'] and not m['IsViolated']]
            overdue = [m['MilestoneType']['Name'] for m in ms_ if m['IsViolated'] or
                       (not m['IsCompleted'] and parse(m['TargetDate']) < t_now)]
            running = [m['MilestoneType']['Name'] for m in ms_ if not m['IsCompleted'] and parse(m['TargetDate']) >= t_now]
            if c['ent'] and self.ent_id and not ms_:
                self.warn.append(f"case {r['CaseNumber']}: no CaseMilestone created — check the SLA process entry criteria")
            if ms_ and SCENARIOS[c['sc']].get('overdue') and not overdue:
                self.warn.append(f"case {r['CaseNumber']} ({c['sc']}): no milestone overdue yet — raise _sla_hours_ago")
            if ms_ and not SCENARIOS[c['sc']].get('overdue') and overdue:
                self.warn.append(f"case {r['CaseNumber']} ({c['sc']}): milestones overdue {overdue} — only phone_breach should be red; "
                                 'lower _sla_hours_ago or use the BasicSupportProcess SLA')
            if c['kb'] and arts.get(c['id'], 0) < len([j for j in c['kb'] if self.kb_ids[j][1]]):
                self.errors.append(f"verify case {r['CaseNumber']}: CaseArticle missing")
            if c['emails'] and ems.get(c['id'], 0) < len(c['emails']):
                self.errors.append(f"verify case {r['CaseNumber']}: EmailMessage missing")
            for key, label, n_exp in (('ms', 'messaging session', len(c['conv'])), ('vc', 'voice call', len((c['call'] or {}).get('transcript') or []))):
                if c.get(key):
                    tot = len(o.q(f"SELECT Id FROM ConversationEntry WHERE ConversationId='{c[key]}'"))
                    if tot < n_exp:
                        self.errors.append(f"verify {label}: {tot}/{n_exp} conversation entries")
            if c['call'] and not c.get('vc'):
                self.errors.append(f"verify case {r['CaseNumber']}: VoiceCall missing")
            if c['ret'] and c.get('ro'):
                n = len(o.q(f"SELECT Id FROM ReturnOrderLineItem WHERE ReturnOrderId='{c['ro']}'"))
                if n < len(c['ret']['_lines']):
                    self.errors.append(f"verify return order: {n}/{len(c['ret']['_lines'])} lines")
            self.summary.append({'scenario': c['sc'], 'case': r['CaseNumber'], 'status': r['Status'], 'origin': r['Origin'],
                                 'created': r['CreatedDate'][:16], 'closed': (r.get('ClosedDate') or '')[:16] or None,
                                 'milestones': {'completed': done, 'running': running, 'overdue': overdue}})
        if self.incident and self.incident.get('id'):
            n = len(o.q(f"SELECT Id FROM CaseRelatedIssue WHERE RelatedIssueId='{self.incident['id']}'"))
            exp = len(self.by_sc.get('incident', [])) + sum(len(self.by_sc.get(x, [])) for x in self.incident['link'])
            if n < exp:
                self.errors.append(f'verify incident: {n}/{exp} linked cases')
        if self.swarm and self.swarm.get('id'):
            n = len(o.q(f"SELECT Id FROM SwarmMember WHERE SwarmId='{self.swarm['id']}'"))
            if n < len(self.swarm['members']):
                self.errors.append(f"verify swarm: {n}/{len(self.swarm['members'])} members")

    def report(self):
        o = self.org()
        app = next((a for a in self.prof['console_apps'] if a['dev'] == 'SDO_Service_Console'), None) or \
            next((a for a in self.prof['console_apps'] if a['dev'] == 'LightningService'), None)
        links = {'account': o.link('Account', self.acc_id)}
        if app:
            links['console'] = f"{o.light}/lightning/app/{app['id']}"
        dash = o.q("SELECT Id FROM Dashboard WHERE DeveloperName = 'Service_Executive_Dashboard' LIMIT 1") or \
            o.q("SELECT Id FROM Dashboard WHERE Title LIKE '%Service Executive Dashboard%' LIMIT 1")
        if dash:
            links['service_executive_dashboard'] = f"{o.light}/lightning/r/Dashboard/{dash[0]['Id']}/view"
        else:
            self.warn.append('No se encontró el Service Executive Dashboard en la org')
        # Omni Supervisor (hoy "Command Center para Servicio") es un directCmpReference: /lightning/n/... y
        # /lightning/page/omnisupervisor no abren; el hash base64 de {"componentDef":"omni:supervisorPanel"} sí (verificado 2026-10-13)
        links['omni_supervisor'] = (f"{o.light}/one/one.app#"
                                    "eyJjb21wb25lbnREZWYiOiJvbW5pOnN1cGVydmlzb3JQYW5lbCIsImF0dHJpYnV0ZXMiOnt9LCJzdGF0ZSI6e319")
        seen = {}
        for c in self.cases:
            if c.get('id'):
                seen[c['sc']] = seen.get(c['sc'], 0) + 1
                multi = len(self.by_sc[c['sc']]) > 1
                links[f"case_{c['sc']}" + (f"_{seen[c['sc']]}" if multi else '')] = o.link('Case', c['id'])
            for key, obj, name in (('ms', 'MessagingSession', 'messaging_session'), ('vc', 'VoiceCall', 'voice_call'),
                                   ('si', 'SurveyInvitation', 'csat_invitation'), ('cr', 'ContactRequest', 'callback_request'),
                                   ('ro', 'ReturnOrder', 'return_order')):
                if c.get(key):
                    links[name] = o.link(obj, c[key])
        if getattr(self, 'ent_id', None):
            links['entitlement'] = o.link('Entitlement', self.ent_id)
        if self.incident and self.incident.get('id'):
            links['incident'] = o.link('Incident', self.incident['id'])
        if self.swarm and self.swarm.get('id'):
            links['swarm'] = o.link('Swarm', self.swarm['id'])
        for j, (vid, ka, t) in enumerate(getattr(self, 'kb_ids', [])):
            if vid:
                links[f'knowledge_{j}'] = o.link('Knowledge__kav', vid)
        counts = {}
        for obj, _, _ in self.created:
            counts[obj] = counts.get(obj, 0) + 1
        out = {'errors': self.errors, 'warnings': self.warn, 'counts': counts, 'cases': getattr(self, 'summary', []),
               'agent': self.agent['n'], 'queue': (self.queue or {}).get('dev'), 'macros': self.prof['macros'],
               'service_assistant': self.agent['n'] in self.prof.get('service_planner_users', []),
               'links': links, 'created': [{'obj': a, 'id': b, 'label': c} for a, b, c in self.created]}
        os.makedirs(RUNS, exist_ok=True)
        path = os.path.join(RUNS, f'{self.acc_id}.json')
        if os.path.exists(path):  # never overwrite an earlier run of the same Account: it's the only record of what it created
            stamp = datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y%m%d-%H%M%S')
            os.replace(path, os.path.join(RUNS, f'{self.acc_id}_{stamp}.json'))
        json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        out.pop('created')
        print(json.dumps(out, ensure_ascii=False, indent=1))


def cleanup(org, path):
    """Delete everything a run created (runs/<AccountId>.json), children first. For test runs only."""
    o = Org(org)
    run = json.load(open(path, encoding='utf-8'))
    order = ['SurveySubject', 'SurveyInvitation', 'SwarmMember', 'Swarm', 'CaseRelatedIssue', 'Incident', 'ReturnOrderLineItem',
             'ReturnOrder', 'ContactRequest', 'ConversationEntry', 'VoiceCall', 'MessagingSession', 'EmailMessage', 'Task',
             'CaseComment', 'CaseArticle', 'Case', 'QuickText', 'Entitlement', 'MessagingEndUser', 'Contact']
    recs = sorted(run['created'], key=lambda x: order.index(x['obj']) if x['obj'] in order else 99)
    for r in recs:
        if r['obj'] == 'VoiceCall':  # VoiceCall can't be deleted while its auto-created EngagementAttendee exists
            for ea in o.q(f"SELECT Id FROM EngagementAttendee WHERE EngagementId='{r['id']}'"):
                o.call('DELETE', f"/sobjects/EngagementAttendee/{ea['Id']}")
        res = o.call('DELETE', f"/sobjects/{r['obj']}/{r['id']}")
        print(r['obj'], r['id'], 'ok' if res == {} else str(res)[:200])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--spec')
    ap.add_argument('--validate-only', action='store_true')
    ap.add_argument('--cleanup', metavar='RUN_JSON', help='delete every record listed in a runs/<AccountId>.json (test runs)')
    a = ap.parse_args()
    if a.cleanup:
        cleanup(a.org, a.cleanup)
        return
    if not a.spec:
        ap.error('--spec is required')
    b = Build(a)
    b.prepare()
    b.plan()
    if b.warn:
        print('WARNINGS'); [print('  - ' + w) for w in b.warn]
    if b.errors:
        print('ERRORS'); [print('  - ' + e) for e in b.errors]
        sys.exit(1)
    if a.validate_only:
        print('VALID')
        return
    try:
        b.execute()
        b.verify()
    except Exception as e:  # always write runs/<AccountId>.json so --cleanup can undo a half-built scenario
        b.errors.append(f'crash: {type(e).__name__}: {e}')
        raise
    finally:
        b.report()


if __name__ == '__main__':
    main()
