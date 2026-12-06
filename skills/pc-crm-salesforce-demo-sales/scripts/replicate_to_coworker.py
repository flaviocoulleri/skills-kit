"""Copy a demo-sales run (Account + everything hanging from it) from the main org to the Cowork org.

Cowork doesn't work in demos2026, so every scenario is rebuilt in `coworker` (demos2026.3) to ask
questions there. This script does it in one go, remapping every Id.

Usage:
  python replicate_to_coworker.py --source demos2026 --target coworker --account 001... [--lead 00Q...]
                                  [--suffix " (copia)"] [--dry-run] [--force]

Copies: Account, Contacts, Lead, Opportunities + OpportunityLineItems, Orders + OrderItems, Cases,
Quotes + QuoteLineItems, RetailStores + Visits, Tasks/Events (on any copied record) and Files
(ContentVersion, including logo.jpg). Products missing in the target are created by ProductCode/Name
with a standard PricebookEntry. RecordTypes are matched by DeveloperName, Campaigns by Name,
user lookups (VisitorId…) go to the running target user, OwnerId is left to the target default.
Fields missing/non-createable in the target are skipped; values the target rejects (restricted
picklists, etc.) are dropped field-by-field and the record retried. Duplicate rules are bypassed
(allowSave). Result map saved to replica_<account>.json.
"""
import argparse, base64, json, os, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
try:
    import requests
except ImportError:
    requests = None
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache')

API = 'v62.0'
SKIP = {'Id', 'OwnerId', 'CreatedById', 'CreatedDate', 'LastModifiedById', 'LastModifiedDate', 'SystemModstamp',
        'IsDeleted', 'MasterRecordId', 'LastActivityDate', 'LastViewedDate', 'LastReferencedDate', 'Jigsaw',
        'JigsawCompanyId', 'PhotoUrl', 'IsConverted', 'ConvertedAccountId', 'ConvertedContactId',
        'ConvertedOpportunityId', 'ConvertedDate', 'IsClosed', 'IsWon', 'TotalPrice', 'ListPrice', 'Subtotal',
        'TotalAmount', 'ContractId', 'IsReductionOrder', 'OriginalOrderItemId', 'OriginalOrderId',
        'RecurrenceActivityId', 'IsRecurrence', 'RecurrenceType', 'RecurrenceInterval', 'RecurrenceStartDateTime',
        'RecurrenceEndDateOnly', 'RecurrenceDayOfWeekMask', 'RecurrenceDayOfMonth', 'RecurrenceInstance',
        'RecurrenceMonthOfYear', 'RecurrenceTimeZoneSidKey', 'RecurrenceStartDateOnly', 'IsReminderSet',
        'ReminderDateTime', 'IsArchived', 'IsGroupEvent', 'GroupEventType', 'ActivityDateTime_Converted',
        'IsSyncing', 'SyncedQuoteId', 'IndividualId', 'PersonIndividualId', 'ContactPointAddressId',
        'Pricebook2Id', 'PricebookEntryId', 'Product2Id', 'CurrencyIsoCode'}


def sfj(cmd):
    o = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8').stdout
    return json.loads(o[o.find('{'):])['result']


class Org:
    """Auth is cached in cache/auth_<alias>.json (sf CLI costs ~8s per call); refreshed on 401."""
    def __init__(self, alias, use_profile=True):
        self.alias, self._desc, self.use_profile = alias, {}, use_profile
        self.sess = requests.Session() if requests else None
        p = os.path.join(CACHE_DIR, f'auth_{alias}.json')
        a = json.load(open(p)) if os.path.exists(p) else None
        if not a or time.time() - a.get('ts', 0) > 5400:
            a = self._login(p)
        self.tok, self.inst, self.user = a['tok'], a['inst'], a['user']
        self.light = self.inst.replace('.my.salesforce.com', '.lightning.force.com')

    def _login(self, p):
        t = sfj(f'sf org auth show-access-token -o "{self.alias}" --json')
        d = sfj(f'sf org display -o "{self.alias}" --json')
        a = {'tok': t.get('accessToken') or t.get('token'), 'inst': d['instanceUrl'].rstrip('/'), 'user': d['username'], 'ts': time.time()}
        os.makedirs(CACHE_DIR, exist_ok=True)
        json.dump(a, open(p, 'w'))
        return a

    def _relogin(self):
        a = self._login(os.path.join(CACHE_DIR, f'auth_{self.alias}.json'))
        self.tok = a['tok']

    def call(self, m, p, b=None, raw=False, _retry=True):
        url = p if p.startswith('http') else f'{self.inst}/services/data/{API}{p}'
        h = {'Authorization': 'Bearer ' + self.tok, 'Content-Type': 'application/json'}
        if getattr(self, 'dup_allow', True):
            h['Sforce-Duplicate-Rule-Header'] = 'allowSave=true'
        if self.sess:
            r = self.sess.request(m, url, data=json.dumps(b) if b is not None else None, headers=h, timeout=300)
            if r.status_code == 401 and _retry:
                self._relogin()
                return self.call(m, p, b, raw, False)
            if raw and r.ok:
                return r.content
            try:
                return r.json() if r.content else {}
            except ValueError:
                return [{'errorCode': str(r.status_code), 'message': r.text[:300], 'fields': []}]
        req = urllib.request.Request(url, method=m, data=json.dumps(b).encode() if b is not None else None, headers=h)
        try:
            r = urllib.request.urlopen(req, timeout=300)
            data = r.read()
            return data if raw else (json.loads(data) if data else {})
        except urllib.error.HTTPError as e:
            t = e.read()
            try:
                return json.loads(t)
            except ValueError:
                return [{'errorCode': str(e.code), 'message': t[:300].decode('utf-8', 'replace'), 'fields': []}]

    def create_many(self, obj, bodies):
        """Bulk insert via /composite/sobjects (200 per call). Returns list of id-or-None, aligned with bodies."""
        out = []
        for i in range(0, len(bodies), 200):
            ch = [{'attributes': {'type': obj}, **b} for b in bodies[i:i + 200]]
            r = self.call('POST', '/composite/sobjects', {'allOrNone': False, 'records': ch})
            if not isinstance(r, list) or (r and 'success' not in r[0]):
                out += [None] * len(ch)
            else:
                out += [x.get('id') if x.get('success') else None for x in r]
        return out

    def q(self, soql):
        out, u = [], '/query?q=' + urllib.parse.quote(soql)
        while u:
            r = self.call('GET', u)
            if isinstance(r, list):
                raise RuntimeError(f'{soql[:120]} -> {r}')
            out += r['records']
            u = (r.get('nextRecordsUrl') or '').replace(f'/services/data/{API}', '') or None
        return out

    def desc(self, o):
        if o not in self._desc and self.use_profile:
            pp = os.path.join(CACHE_DIR, f'{self.alias}.json')
            if not os.path.exists(pp):
                import org_profile
                org_profile.build(self.alias)
            od = (json.load(open(pp, encoding='utf-8'))['objects'].get(o) or {}).get('fields')
            if od:
                self._desc[o] = {n: {'name': n, 'type': f['t'], 'createable': not f.get('ro'), 'calculated': False,
                                     'referenceTo': f.get('ref') or []} for n, f in od.items()}
        if o not in self._desc:
            d = self.call('GET', f'/sobjects/{o}/describe')
            self._desc[o] = {f['name']: f for f in d.get('fields', [])} if isinstance(d, dict) else {}
        return self._desc[o]


def ids_in(ids):
    return "('" + "','".join(ids) + "')" if ids else "('000000000000000')"


class Replicator:
    def __init__(self, s, t, dry):
        self.s, self.t, self.dry = s, t, dry
        self.map = {}          # source id -> target id
        self.report = []
        self.t_user = t.q(f"SELECT Id FROM User WHERE Username='{t.user}'")[0]['Id']
        self.t_std_pb = t.q('SELECT Id FROM Pricebook2 WHERE IsStandard=true')[0]['Id']
        self.rt_cache = {}

    # ---------- helpers ----------
    def select_all(self, obj, where):
        fields = [n for n, f in self.s.desc(obj).items() if f['type'] not in ('address', 'location') and not f.get('calculated')]
        if obj == 'Account' and 'PersonEmail' in fields and 'IsPersonAccount' not in fields:
            fields.append('IsPersonAccount')  # not createable -> absent from the profile cache, but needed
        if 'Id' not in fields:
            fields.insert(0, 'Id')
        return self.s.q(f"SELECT {','.join(fields)} FROM {obj} WHERE {where}")

    def rt(self, obj, src_rt):
        if not src_rt:
            return None
        key = (obj, src_rt)
        if key not in self.rt_cache:
            dev = self.s.q(f"SELECT DeveloperName FROM RecordType WHERE Id='{src_rt}'")
            tgt = self.t.q(f"SELECT Id FROM RecordType WHERE SobjectType='{obj}' AND DeveloperName='{dev[0]['DeveloperName']}'") if dev else []
            self.rt_cache[key] = tgt[0]['Id'] if tgt else None
        return self.rt_cache[key]

    def build(self, obj, rec, extra=None):
        sd, td = self.s.desc(obj), self.t.desc(obj)
        out = {}
        for n, v in rec.items():
            if n == 'attributes' or v is None or n in SKIP or n not in td or n not in sd:
                continue
            tf = td[n]
            if not tf.get('createable') or tf.get('calculated'):
                continue
            if tf['type'] == 'reference':
                if n == 'RecordTypeId':
                    v = self.rt(obj, v)
                elif v in self.map:
                    v = self.map[v]
                elif 'User' in (tf.get('referenceTo') or []) and v.startswith('005'):
                    v = self.t_user
                elif n == 'CampaignId':
                    if ('camp', v) not in self.rt_cache:
                        nm = self.s.q(f"SELECT Name FROM Campaign WHERE Id='{v}'")
                        tg = self.t.q("SELECT Id FROM Campaign WHERE Name='" + nm[0]['Name'].replace("'", "\\'") + "'") if nm else []
                        self.rt_cache[('camp', v)] = tg[0]['Id'] if tg else None
                    v = self.rt_cache[('camp', v)]
                else:
                    v = None
                if not v:
                    continue
            out[n] = v
        if obj == 'Account':
            if rec.get('IsPersonAccount'):
                out.pop('Name', None)
            else:
                for k in list(out):
                    if k.startswith('Person') or k.endswith('__pc') or k in ('FirstName', 'LastName', 'MiddleName', 'Suffix', 'Salutation'):
                        out.pop(k)
        out.update(extra or {})
        return out

    def insert(self, obj, src_id, body, label=''):
        if self.dry:
            self.map[src_id] = 'DRY-' + src_id
            self.report.append((obj, label, 'dry', len(body)))
            return 'DRY-' + src_id
        dropped = []
        for _ in range(8):
            r = self.t.call('POST', f'/sobjects/{obj}', body)
            if isinstance(r, dict) and r.get('id'):
                self.map[src_id] = r['id']
                self.report.append((obj, label, r['id'], f'dropped {dropped}' if dropped else ''))
                return r['id']
            err = r[0] if isinstance(r, list) and r else {'message': str(r), 'fields': []}
            bad = [f for f in err.get('fields') or [] if f in body]
            if not bad:  # try to find a field named in the message
                bad = [k for k in body if k in (err.get('message') or '')][:1]
            if not bad:
                break
            for f in bad:
                body.pop(f, None)
                dropped.append(f)
        self.report.append((obj, label, 'ERROR', str(err)[:250]))
        return None

    def insert_many(self, obj, items):
        """items = [(src_id, body, label)] — one bulk call, failed ones retried one-by-one (field-drop logic)."""
        if not items:
            return
        if self.dry:
            for sid, b, l in items:
                self.insert(obj, sid, b, l)
            return
        ids = self.t.create_many(obj, [b for _, b, _ in items])
        for (sid, b, l), tid in zip(items, ids):
            if tid:
                self.map[sid] = tid
                self.report.append((obj, l, tid, ''))
            else:
                self.insert(obj, sid, b, l)

    # ---------- products ----------
    def target_pbe(self, src_pbe_id, cache={}):
        if src_pbe_id in cache:
            return cache[src_pbe_id]
        s = self.s.q(f"SELECT UnitPrice, Product2.Name, Product2.ProductCode, Product2.Family, Product2.Description, Product2Id FROM PricebookEntry WHERE Id='{src_pbe_id}'")[0]
        p = s['Product2']
        code = (p.get('ProductCode') or '').replace("'", "\\'")
        name = p['Name'].replace("'", "\\'")
        tp = self.t.q(f"SELECT Id FROM Product2 WHERE IsActive=true AND (ProductCode='{code}' OR Name='{name}') LIMIT 1") if code else \
            self.t.q(f"SELECT Id FROM Product2 WHERE IsActive=true AND Name='{name}' LIMIT 1")
        if self.dry:
            cache[src_pbe_id] = ('DRY-PBE', 'DRY-P', s['UnitPrice'])
            self.report.append(('Product2', p['Name'], 'exists' if tp else 'would create', ''))
            return cache[src_pbe_id]
        if tp:
            pid = tp[0]['Id']
        else:
            pid = self.t.call('POST', '/sobjects/Product2', {k: v for k, v in {'Name': p['Name'], 'ProductCode': p.get('ProductCode'), 'Family': p.get('Family'),
                                                                               'Description': p.get('Description'), 'IsActive': True}.items() if v})
            if isinstance(pid, list):  # Family not valid in target, retry minimal
                pid = self.t.call('POST', '/sobjects/Product2', {'Name': p['Name'], 'ProductCode': p.get('ProductCode'), 'IsActive': True})
            pid = pid['id']
            self.report.append(('Product2', p['Name'], pid, 'created'))
        pbe = self.t.q(f"SELECT Id FROM PricebookEntry WHERE Product2Id='{pid}' AND Pricebook2Id='{self.t_std_pb}' LIMIT 1")
        if pbe:
            pbe_id = pbe[0]['Id']
        else:
            pbe_id = self.t.call('POST', '/sobjects/PricebookEntry', {'Pricebook2Id': self.t_std_pb, 'Product2Id': pid, 'UnitPrice': s['UnitPrice'], 'IsActive': True})['id']
        cache[src_pbe_id] = (pbe_id, pid, s['UnitPrice'])
        return cache[src_pbe_id]

    def lines(self, obj, parent_field, recs):
        items = []
        for rec in recs:
            pbe, pid, _ = self.target_pbe(rec['PricebookEntryId'])
            extra = {parent_field: self.map.get(rec[parent_field]), 'PricebookEntryId': pbe}
            if obj == 'QuoteLineItem':
                extra['Product2Id'] = pid
            items.append((rec['Id'], self.build(obj, rec, extra), rec.get('Description') or obj))
        self.insert_many(obj, items)

    # ---------- main ----------
    def run(self, acc_id, lead_id, suffix, extra_leads=()):
        acc = self.select_all('Account', f"Id='{acc_id}'")[0]
        par = acc.get('ParentId')
        if par:   # holding of the demo account: reuse by name in the target or copy it first, so ParentId remaps
            p = self.select_all('Account', f"Id='{par}'")[0]
            pname = p['Name'] + suffix
            hit = [] if self.dry else self.t.q("SELECT Id FROM Account WHERE Name='" + pname.replace("'", "\\'") + "' LIMIT 1")
            if hit:
                self.map[par] = hit[0]['Id']
            else:
                self.insert('Account', par, self.build('Account', p, {'Name': pname}), pname)
        extra = {}
        if suffix:
            if acc.get('IsPersonAccount'):
                extra['LastName'] = (acc.get('LastName') or '') + suffix
            else:
                extra['Name'] = acc['Name'] + suffix
        self.insert('Account', acc_id, self.build('Account', acc, extra), acc['Name'])

        contacts = self.select_all('Contact', f"AccountId='{acc_id}' AND IsPersonAccount=false")
        self.insert_many('Contact', [(c['Id'], self.build('Contact', {k: v for k, v in c.items() if k != 'ReportsToId'}), f"{c.get('FirstName','')} {c['LastName']}")
                                     for c in contacts])
        for c in contacts:   # ReportsTo points to sibling contacts: second pass once all of them exist
            if not self.dry and c.get('ReportsToId') in self.map and self.map.get(c['Id']):
                self.t.call('PATCH', f"/sobjects/Contact/{self.map[c['Id']]}", {'ReportsToId': self.map[c['ReportsToId']]})
        if contacts and not self.dry:
            for r in self.s.q(f"SELECT ContactId, Roles FROM AccountContactRelation WHERE AccountId='{acc_id}' AND IsDirect=true AND Roles != null"):
                tc = self.map.get(r['ContactId'])
                tr = self.t.q(f"SELECT Id FROM AccountContactRelation WHERE ContactId='{tc}' AND IsDirect=true LIMIT 1") if tc else []
                if tr:
                    self.t.call('PATCH', f"/sobjects/AccountContactRelation/{tr[0]['Id']}", {'Roles': r['Roles']})
        for lid in [x for x in [lead_id, *extra_leads] if x]:
            l = self.select_all('Lead', f"Id='{lid}'")[0]
            self.insert('Lead', lid, self.build('Lead', l), f"{l.get('FirstName','')} {l['LastName']}")

        opps = self.select_all('Opportunity', f"AccountId='{acc_id}'")
        self.insert_many('Opportunity', [(o['Id'], self.build('Opportunity', o, {'Pricebook2Id': self.t_std_pb}), o['Name']) for o in opps])
        opp_ids = [o['Id'] for o in opps]
        self.lines('OpportunityLineItem', 'OpportunityId', self.select_all('OpportunityLineItem', f'OpportunityId IN {ids_in(opp_ids)}'))
        for obj in ('OpportunityContactRole', 'OpportunityCompetitor'):
            if self.s.desc(obj) and self.t.desc(obj):
                self.insert_many(obj, [(r['Id'], self.build(obj, r), obj) for r in self.select_all(obj, f'OpportunityId IN {ids_in(opp_ids)}')])

        orders = self.select_all('Order', f"AccountId='{acc_id}'")
        self.insert_many('Order', [(o['Id'], self.build('Order', o, {'Status': 'Draft', 'Pricebook2Id': self.t_std_pb}), o.get('OrderNumber') or o['Id']) for o in orders])
        self.lines('OrderItem', 'OrderId', self.select_all('OrderItem', f"OrderId IN {ids_in([o['Id'] for o in orders])}"))
        for o in orders:  # restore real status after items exist
            if not self.dry and o.get('Status') and o['Status'] != 'Draft' and self.map.get(o['Id']):
                r = self.t.call('PATCH', f"/sobjects/Order/{self.map[o['Id']]}", {'Status': o['Status']})
                if isinstance(r, list):
                    self.report.append(('Order', 'status ' + o['Status'], 'WARN', str(r)[:150]))

        self.insert_many('Case', [(c['Id'], self.build('Case', c), c.get('Subject') or 'Case') for c in self.select_all('Case', f"AccountId='{acc_id}'")])

        quotes = self.select_all('Quote', f'OpportunityId IN {ids_in(opp_ids)}')
        self.insert_many('Quote', [(qt['Id'], self.build('Quote', qt, {'Pricebook2Id': self.t_std_pb}), qt['Name']) for qt in quotes])
        self.lines('QuoteLineItem', 'QuoteId', self.select_all('QuoteLineItem', f"QuoteId IN {ids_in([x['Id'] for x in quotes])}"))

        rs_ok = isinstance(self.t.call('GET', '/sobjects/RetailStore/describe'), dict)
        for rs in self.select_all('RetailStore', f"AccountId='{acc_id}'"):
            if rs_ok:
                self.insert('RetailStore', rs['Id'], self.build('RetailStore', rs), rs['Name'])
            else:  # target user can't see RetailStore (coworker since Oct-2026): Visit.PlaceId also accepts Location
                self.insert('Location', rs['Id'], {'Name': rs['Name'], 'LocationType': 'Site'}, rs['Name'])
        self.insert_many('Visit', [(v['Id'], self.build('Visit', v), v.get('Status') or 'Visit') for v in self.select_all('Visit', f"AccountId='{acc_id}'")])

        if self.s.desc('AccountPlan') and self.t.desc('AccountPlan'):   # plan -> objectives -> measures -> related records
            plans = self.select_all('AccountPlan', f"AccountId='{acc_id}'")
            self.insert_many('AccountPlan', [(p['Id'], self.build('AccountPlan', p), p['Name']) for p in plans])
            objs = self.select_all('AccountPlanObjective', f"AccountPlanId IN {ids_in([p['Id'] for p in plans])}") if plans else []
            self.insert_many('AccountPlanObjective', [(o['Id'], self.build('AccountPlanObjective', o), o['Name']) for o in objs])
            meas = self.select_all('AccountPlanObjectiveMeasure', f"AccountPlanObjectiveId IN {ids_in([o['Id'] for o in objs])}") if objs else []
            self.insert_many('AccountPlanObjectiveMeasure', [(m['Id'], self.build('AccountPlanObjectiveMeasure', m), m['Name']) for m in meas])
            rels = self.select_all('AccountPlanObjMeasRela', f"AccountPlanObjectiveMeasureId IN {ids_in([m['Id'] for m in meas])}") if meas else []
            self.insert_many('AccountPlanObjMeasRela', [(r['Id'], b, 'measure link') for r in rels
                                                        if 'ReferenceRecordId' in (b := self.build('AccountPlanObjMeasRela', r))])

        src_ids = [k for k in self.map if not k.startswith('DRY')] or list(self.map)
        what = ids_in([i for i in src_ids if not i.startswith(('003', '00Q'))])
        who = ids_in([i for i in src_ids if i.startswith(('003', '00Q'))])
        for obj in ('Task', 'Event'):
            self.insert_many(obj, [(a['Id'], self.build(obj, a), a.get('Subject') or obj) for a in self.select_all(obj, f'WhatId IN {what} OR WhoId IN {who}')])

        links = self.s.q(f"SELECT LinkedEntityId, ContentDocument.LatestPublishedVersionId, ContentDocument.Title FROM ContentDocumentLink WHERE LinkedEntityId IN {ids_in(src_ids)}")
        for l in links:
            vid, title = l['ContentDocument']['LatestPublishedVersionId'], l['ContentDocument']['Title']
            if self.dry:
                self.report.append(('File', title, 'dry', ''))
                continue
            cv = self.s.q(f"SELECT PathOnClient FROM ContentVersion WHERE Id='{vid}'")[0]
            data = self.s.call('GET', f'/sobjects/ContentVersion/{vid}/VersionData', raw=True)
            r = self.t.call('POST', '/sobjects/ContentVersion', {'Title': title, 'PathOnClient': cv['PathOnClient'],
                                                                 'FirstPublishLocationId': self.map[l['LinkedEntityId']],
                                                                 'VersionData': base64.b64encode(data).decode()})
            self.report.append(('File', title, r.get('id') if isinstance(r, dict) else 'ERROR', '' if isinstance(r, dict) else str(r)[:150]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default='demos2026')
    ap.add_argument('--target', default='coworker')
    ap.add_argument('--account', required=True)
    ap.add_argument('--lead')
    ap.add_argument('--suffix', default='')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--force', action='store_true', help='copy even if an Account with the same name exists in target')
    a = ap.parse_args()
    s, t = Org(a.source), Org(a.target)
    name = s.q(f"SELECT Name FROM Account WHERE Id='{a.account}'")[0]['Name'] + a.suffix
    dup = t.q("SELECT Id FROM Account WHERE Name='" + name.replace("'", "\\'") + "'")
    if dup and not a.force:
        raise SystemExit(f'"{name}" already exists in {a.target} ({dup[0]["Id"]}) — use --suffix or --force')
    r = Replicator(s, t, a.dry_run)
    r.run(a.account, a.lead, a.suffix)
    errors = [x for x in r.report if x[2] == 'ERROR']
    summary = {}
    for o, *_ in r.report:
        summary[o] = summary.get(o, 0) + 1
    print(json.dumps({'summary': summary, 'errors': errors, 'dropped_fields': [x for x in r.report if str(x[3]).startswith('dropped')]}, ensure_ascii=False, indent=1))
    if not a.dry_run:
        tgt_acc = r.map.get(a.account)
        links = {'Account': f'{t.light}/lightning/r/Account/{tgt_acc}/view'}
        if a.lead and r.map.get(a.lead):
            links['Lead'] = f'{t.light}/lightning/r/Lead/{r.map[a.lead]}/view'
        for o, label, tid, _ in r.report:
            if o in ('Opportunity', 'Quote') and tid not in ('ERROR', 'dry'):
                links[f'{o}: {label}'] = f'{t.light}/lightning/r/{o}/{tid}/view'
        json.dump({'map': r.map, 'links': links}, open(f'replica_{a.account}.json', 'w'), ensure_ascii=False, indent=1)
        print(json.dumps(links, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
