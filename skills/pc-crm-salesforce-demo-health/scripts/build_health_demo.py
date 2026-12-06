"""Build the whole Health Cloud patient scenario from ONE JSON spec: validate -> insert -> verify -> links.

Usage:
  python build_health_demo.py --org demos2026 --spec spec.json --validate-only   # no DML: errors + plan table
  python build_health_demo.py --org demos2026 --spec spec.json
  python build_health_demo.py --org demos2026 --teardown ../runs/<PatientId>.json  # deletes what that run created

Claude only writes the clinical story (spec format: ../references/spec-format.md). Everything else — CodeSet /
CodeSetBundle reuse-or-create, which lookups take a CodeSet vs a CodeSetBundle, dependency order, dates relative to
today, vital-sign interpretation vs baseline, encounter ↔ provider/diagnosis/reason junctions, medication chain,
care-program enrollment, CareTask over Task, verification and final links — lives here.
Fix new failures HERE, once, and log them in ../CHANGELOG.md.
"""
import argparse, datetime, json, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(__file__))
from sf_org import Org
import org_profile

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'runs')
UTC = datetime.timezone.utc
# Objects never deleted by --teardown: shared clinical catalog that other patients reuse.
KEEP_ON_TEARDOWN = {'CodeSet', 'CodeSetBundle', 'Medication'}


def when(d, hour=13):
    """d = {'_days_ago': n} or {'_days_ahead': n} -> UTC datetime at `hour` (13 UTC = 10 h AR/CL)."""
    off = -float(d.get('_days_ago', 0)) + float(d.get('_days_ahead', 0))
    base = datetime.datetime.now(UTC).replace(hour=hour, minute=0, second=0, microsecond=0)
    return base + datetime.timedelta(days=off)


def iso(dt):
    return dt.strftime('%Y-%m-%dT%H:%M:%S.000+0000')


class Build:
    def __init__(self, a):
        self.a = a
        self.prof = org_profile.load(a.org)
        self.spec = json.load(open(a.spec, encoding='utf-8'))
        self.errors, self.warn, self.created = [], [], []
        self.o = None

    def org(self):
        if not self.o:
            self.o = Org(self.a.org)
        return self.o

    # ---------------- validation / normalization ----------------
    def fields(self, obj):
        od = self.prof['objects'].get(obj)
        if not od:
            self.errors.append(f'{obj} not createable in org {self.prof["alias"]} (Health Cloud off or no access)')
            return {}
        return od['fields']

    def norm(self, obj, rec, where):
        fs, out = self.fields(obj), {}
        for k, v in rec.items():
            if k.startswith('_') or v is None:
                continue
            f = fs.get(k)
            if not f:
                self.errors.append(f'{where}: field {obj}.{k} does not exist / not createable')
                continue
            if f.get('pl') and f['t'] in ('picklist', 'multipicklist'):
                bad = [x for x in str(v).split(';') if x not in f['pl']]
                if bad:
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

    def idx(self, lst, i, where, label):
        if i is None:
            return None
        if not isinstance(i, int) or i < 0 or i >= len(lst):
            self.errors.append(f'{where}: {label} index {i} out of range (0..{len(lst) - 1})')
            return None
        return i

    def code(self, key, where):
        if key is None:
            return None
        if key not in self.codes:
            self.errors.append(f'{where}: _code "{key}" not declared in "codes" — declared: {list(self.codes)}')
            return None
        return key

    def items(self, name, obj, where_auto, req_code=False, extra=None):
        """Normalize a list section of the spec. Returns [{'rec':..., 'raw':...}]."""
        out = []
        for i, r in enumerate(self.spec.get(name, [])):
            where = f'{name}[{i}]'
            n = self.norm(obj, r, where)
            self.require(obj, n, where, auto=where_auto)
            c = self.code(r.get('_code'), where)
            if req_code and not c:
                self.errors.append(f'{where}: _code is required')
            if extra:
                extra(i, r, n, where)
            out.append({'rec': n, 'raw': r, 'code': c})
        return out

    def prepare(self):
        s, p = self.spec, self.prof
        self.acc_id = s.get('account_id')
        if not self.acc_id:
            self.errors.append('account_id is required: the provider organization Account (clinic / hospital / prepaga) is reused, never created')
        # patient
        pt = s.get('patient') or {}
        if pt.get('_id'):
            self.patient = {'_id': pt['_id']}
        else:
            n = self.norm('Account', pt, 'patient')
            rt = (p['objects'].get('Account') or {}).get('rt', {}).get(pt.get('_rt', 'PersonAccount'))
            if not rt:
                self.errors.append(f'patient: person record type "{pt.get("_rt", "PersonAccount")}" not found — options: {p["person_rt"]}')
            n['RecordTypeId'] = rt
            for k in ('FirstName', 'LastName', 'PersonBirthdate', 'PersonMobilePhone', 'PersonEmail'):
                if not n.get(k):
                    self.errors.append(f'patient: {k} is required by this skill')
            if not (n.get('PersonGenderIdentity') or n.get('PersonGender')):
                self.errors.append('patient: PersonGenderIdentity (or PersonGender) is required by this skill')
            self.patient = n
        # codes catalog
        self.codes = {}
        for key, c in (s.get('codes') or {}).items():
            for k in ('Name', 'Code', 'SourceSystem'):
                if not c.get(k):
                    self.errors.append(f'codes.{key}: {k} is required')
            self.codes[key] = c
        # facilities / providers (reuse by _id or create under account_id)
        def reuse_or_new(name, obj, existing):
            out = []
            for i, r in enumerate(s.get(name, [])):
                if r.get('_id'):
                    if r['_id'] not in [x['id'] for x in existing]:
                        self.errors.append(f'{name}[{i}]: {obj} {r["_id"]} not found in org')
                    out.append({'_id': r['_id'], 'n': next((x['n'] for x in existing if x['id'] == r['_id']), '?')})
                    continue
                n = self.norm(obj, r, f'{name}[{i}]')
                self.require(obj, n, f'{name}[{i}]', auto=('AccountId',))
                out.append(n)
            if not out:
                self.errors.append(f'at least 1 entry in "{name}" is required')
            return out
        self.facilities = reuse_or_new('facilities', 'HealthcareFacility', p['facilities'])
        self.providers = reuse_or_new('providers', 'HealthcareProvider', p['providers'])
        self.identifiers = self.items('identifiers', 'Identifier', ('ParentRecordId',))
        # encounters
        def enc_extra(i, r, n, where):
            self.idx(self.facilities, r.get('_facility', 0), where, '_facility')
            for j in r.get('_providers', [0]):
                self.idx(self.providers, j, where, '_providers')
            if n.get('Status') == 'Planned' and not r.get('_days_ahead'):
                self.errors.append(f'{where}: a Planned encounter needs _days_ahead')
            if n.get('Status') != 'Planned' and not r.get('_days_ago'):
                self.errors.append(f'{where}: a past encounter needs _days_ago')
        self.encounters = self.items('encounters', 'ClinicalEncounter', ('PatientId', 'StartDate'), extra=enc_extra)
        if not any(e['rec'].get('Status') == 'Finished' for e in self.encounters):
            self.errors.append('encounters: at least one Finished encounter is required')
        if not any(e['rec'].get('Status') == 'Planned' for e in self.encounters):
            self.warn.append('encounters: no Planned encounter — the demo has no upcoming appointment')
        # conditions
        def cond_extra(i, r, n, where):
            self.idx(self.encounters, r.get('_encounter'), where, '_encounter')
            if not n.get('ProblemName'):
                self.errors.append(f'{where}: ProblemName is required by this skill (it is the label shown in lists)')
        self.conditions = self.items('conditions', 'HealthCondition', ('PatientId',), req_code=True, extra=cond_extra)
        if not self.conditions:
            self.errors.append('at least 1 condition is required')
        for i, e in enumerate(self.encounters):
            for j in e['raw'].get('_diagnoses', []) + e['raw'].get('_reasons', []):
                self.idx(self.conditions, j, f'encounters[{i}]', '_diagnoses/_reasons')
        self.allergies = self.items('allergies', 'AllergyIntolerance', ('PatientId',), req_code=True)
        # medications: Medication -> MedicationRequest -> MedicationStatement
        self.meds = []
        for i, m in enumerate(s.get('medications', [])):
            where = f'medications[{i}]'
            if not m.get('Name'):
                self.errors.append(f'{where}: Name is required (e.g. "Enalapril 10 mg")')
            self.code(m.get('_code'), where)
            self.idx(self.conditions, m.get('_condition'), where, '_condition')
            self.idx(self.providers, m.get('_prescriber', 0), where, '_prescriber')
            self.idx(self.encounters, m.get('_encounter'), where, '_encounter')
            med = self.norm('Medication', {k: m[k] for k in ('Name', 'MedicationCategory', 'Status') if k in m}, where)
            req = self.norm('MedicationRequest', {'Status': 'Active', 'Type': 'Order', **(m.get('_request') or {})}, where + '._request')
            st = self.norm('MedicationStatement', {'Status': 'Active', **(m.get('_statement') or {})}, where + '._statement')
            self.meds.append({'raw': m, 'med': med, 'req': req, 'st': st})
        # vitals: one CareObservation per point
        self.vitals = []
        for i, v in enumerate(s.get('vitals', [])):
            where = f'vitals[{i}]'
            if not v.get('Name') or not v.get('_points'):
                self.errors.append(f'{where}: Name and _points [[days_ago, value], ...] are required')
                continue
            self.code(v.get('_code'), where)
            self.idx(self.providers, v.get('_observer'), where, '_observer')
            base = self.norm('CareObservation', {'ObservationStatus': 'Final', 'Category': 'Vital-Signs',
                                                 **{k: x for k, x in v.items() if not k.startswith('_')}}, where)
            self.vitals.append({'raw': v, 'base': base})
        self.immunizations = self.items('immunizations', 'PatientImmunization', ('PatientId', 'VaccineCodeId'), req_code=True,
                                        extra=lambda i, r, n, w: self.idx(self.facilities, r.get('_facility'), w, '_facility'))
        self.procedures = self.items('procedures', 'PatientMedicalProcedure', ('PatientId',), req_code=True,
                                     extra=lambda i, r, n, w: (self.idx(self.facilities, r.get('_facility'), w, '_facility'),
                                                               self.idx(self.conditions, r.get('_condition'), w, '_condition')))
        def ref_extra(i, r, n, w):
            self.idx(self.providers, r.get('_requester', 0), w, '_requester')
            self.idx(self.providers, r.get('_performer'), w, '_performer')
            self.idx(self.conditions, r.get('_condition'), w, '_condition')
            self.idx(self.facilities, r.get('_facility'), w, '_facility')
        self.referrals = self.items('referrals', 'ClinicalServiceRequest', ('PatientId',), req_code=True, extra=ref_extra)
        self.barriers = self.items('barriers', 'CareBarrier', ('PatientId',))
        self.alerts = self.items('alerts', 'ClinicalAlert', ('SubjectId', 'CodeId'), req_code=True)
        # care program
        pg = s.get('program')
        self.program = None
        if pg:
            if pg.get('_id'):
                if pg['_id'] not in [x['id'] for x in p['programs']]:
                    self.errors.append(f'program: CareProgram {pg["_id"]} not found')
                self.program = {'_id': pg['_id']}
            else:
                self.program = self.norm('CareProgram', {'Status': 'In Progress', **pg}, 'program')
                self.require('CareProgram', self.program, 'program')
        # care tasks (Task + CareTask)
        self.tasks = []
        for i, t in enumerate(s.get('care_tasks', [])):
            where = f'care_tasks[{i}]'
            n = self.norm('Task', {k: x for k, x in t.items() if not k.startswith('_')}, where)
            if not n.get('Subject'):
                self.errors.append(f'{where}: Subject is required')
            n['ActivityDate'] = str(when(t).date())
            n.setdefault('Status', 'Completed' if t.get('_days_ago') else 'Not Started')
            n['OwnerId'] = p['me']['id']
            self.idx(self.providers, t.get('_requested_by'), where, '_requested_by')
            self.tasks.append({'raw': t, 'rec': n})
        self.case = self.norm('Case', s['case'], 'case') if s.get('case') else None
        # business minimums of the base scenario
        for name, lst, mn in [('allergies', self.allergies, 1), ('medications', self.meds, 2), ('vitals', self.vitals, 1),
                              ('referrals', self.referrals, 1), ('care_tasks', self.tasks, 2)]:
            if len(lst) < mn:
                self.warn.append(f'{name}: {len(lst)} (base scenario has >= {mn})')
        for i, v in enumerate(self.vitals):
            if len(v['raw'].get('_points', [])) < 4:
                self.warn.append(f'vitals[{i}]: < 4 points — the trend will not read as a trend')

    def plan(self):
        pt = self.patient
        rows = [('Account prestador (reusada)', 1, self.acc_id or '?'),
                ('Paciente (Person Account)', 1, pt.get('_id') or f"{pt.get('FirstName')} {pt.get('LastName')} — {pt.get('PersonBirthdate')}"),
                ('Identifier', len(self.identifiers), ', '.join(x['rec'].get('IdValue', '?') for x in self.identifiers)),
                ('HealthcareFacility', len(self.facilities), ', '.join(x.get('n') or x.get('Name', '?') for x in self.facilities)),
                ('HealthcareProvider', len(self.providers), ', '.join(x.get('n') or x.get('Name', '?') for x in self.providers)),
                ('CodeSet (+Bundle)', len(self.codes), ', '.join(f"{c['Code']}" for c in self.codes.values()))]
        for e in self.encounters:
            r = e['rec']
            d = f"-{e['raw'].get('_days_ago')}d" if e['raw'].get('_days_ago') else f"+{e['raw'].get('_days_ahead')}d"
            rows.append(('ClinicalEncounter', 1, f"{r.get('Category')}/{r.get('Status')} {d} — {e['raw'].get('_label', '')}"))
        rows += [('HealthCondition', len(self.conditions), ' | '.join(c['rec'].get('ProblemName', '?') for c in self.conditions)),
                 ('AllergyIntolerance', len(self.allergies), ' | '.join(self.codes.get(a['code'], {}).get('Name', '?') for a in self.allergies)),
                 ('Medication→Request→Statement', len(self.meds), ' | '.join(m['raw'].get('Name', '?') for m in self.meds)),
                 ('CareObservation', sum(len(v['raw']['_points']) for v in self.vitals), ' | '.join(f"{v['raw']['Name']} x{len(v['raw']['_points'])}" for v in self.vitals)),
                 ('PatientImmunization', len(self.immunizations), ' | '.join(self.codes.get(x['code'], {}).get('Name', '?') for x in self.immunizations)),
                 ('PatientMedicalProcedure', len(self.procedures), ' | '.join(self.codes.get(x['code'], {}).get('Name', '?') for x in self.procedures)),
                 ('ClinicalServiceRequest', len(self.referrals), ' | '.join(self.codes.get(x['code'], {}).get('Name', '?') for x in self.referrals)),
                 ('CareBarrier', len(self.barriers), ' | '.join(x['rec'].get('Name', '?') for x in self.barriers)),
                 ('ClinicalAlert', len(self.alerts), ' | '.join(x['rec'].get('CodeDescription', '?') for x in self.alerts)),
                 ('CareProgram + Enrollee', 1 if self.program else 0, (self.program or {}).get('_id') or (self.program or {}).get('Name', '')),
                 ('Task + CareTask', len(self.tasks), ' | '.join(t['rec'].get('Subject', '?') for t in self.tasks)),
                 ('Case de coordinación', 1 if self.case else 0, (self.case or {}).get('Subject', ''))]
        w = max(len(r[0]) for r in rows)
        print('PLAN')
        for r in rows:
            print(f'  {r[0]:<{w}}  {str(r[1]):>4}  {r[2]}')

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

    def ref(self, obj, field, key):
        """CodeSet or CodeSetBundle Id for a code key, depending on what the lookup field points to."""
        if not key or key not in self.code_ids:
            return None
        to = (self.fields(obj).get(field) or {}).get('to') or []
        cs, b = self.code_ids[key]
        return b if 'CodeSetBundle' in to else cs

    def resolve_codes(self):
        o = self.org()
        codes = list(self.codes.items())
        ex = {}
        if codes:
            lst = "','".join(c['Code'].replace("'", '') for _, c in codes)
            for r in o.q(f"SELECT Id, Code, SourceSystem FROM CodeSet WHERE Code IN ('{lst}')"):
                ex[(r['Code'], (r['SourceSystem'] or '').lower())] = r['Id']
        new = [(k, c) for k, c in codes if (c['Code'], c['SourceSystem'].lower()) not in ex]
        ids = self.ins_many('CodeSet', [({x: c[x] for x in ('Name', 'Code', 'SourceSystem', 'CodeDescription') if c.get(x)}
                                         | {'IsActive': True}, f'codeset {c["Code"]}') for _, c in new])
        for (k, c), rid in zip(new, ids):
            ex[(c['Code'], c['SourceSystem'].lower())] = rid
        cs_ids = {k: ex.get((c['Code'], c['SourceSystem'].lower())) for k, c in codes}
        bun = {}
        valid = [x for x in cs_ids.values() if x]
        if valid:
            for r in o.q("SELECT Id, CodeSet1Id FROM CodeSetBundle WHERE CodeSet2Id = null AND CodeSet1Id IN ('" + "','".join(valid) + "')"):
                bun.setdefault(r['CodeSet1Id'], r['Id'])
        need = [(k, c) for k, c in codes if cs_ids[k] and cs_ids[k] not in bun]
        bids = self.ins_many('CodeSetBundle', [({'Name': c['Name'][:80], 'CodeSet1Id': cs_ids[k]}, f'bundle {c["Code"]}') for k, c in need])
        for (k, c), rid in zip(need, bids):
            bun[cs_ids[k]] = rid
        self.code_ids = {k: (cs_ids[k], bun.get(cs_ids[k])) for k, _ in codes}
        self.codes_reused = len(codes) - len(new)

    def execute(self):
        o, s = self.org(), self.spec
        acc = o.q(f"SELECT Id, Name FROM Account WHERE Id='{self.acc_id}'")
        if not acc:
            self.errors.append(f'Account {self.acc_id} not found in {self.a.org}')
            return
        self.acc_name = acc[0]['Name']
        # 1 patient
        if '_id' in self.patient:
            self.pid = self.patient['_id']
        else:
            self.pid = self.ins('Account', self.patient, 'patient')
        if not self.pid:
            return
        pr = o.q(f"SELECT Name, PersonContactId FROM Account WHERE Id='{self.pid}'")[0]
        self.p_name, self.p_contact = pr['Name'], pr['PersonContactId']
        self.ins_many('Identifier', [(dict(x['rec'], ParentRecordId=self.pid), f'identifier {x["rec"].get("IdValue")}') for x in self.identifiers])
        # 2 facilities + providers
        def mk(lst, obj):
            new = [(dict(x, AccountId=self.acc_id), f'{obj} {x.get("Name")}') for x in lst if '_id' not in x]
            it = iter(self.ins_many(obj, new))
            return [x['_id'] if '_id' in x else next(it) for x in lst]
        self.fac_ids = mk(self.facilities, 'HealthcareFacility')
        self.prov_ids = mk(self.providers, 'HealthcareProvider')
        # 3 codes
        self.resolve_codes()
        # 4 encounters (+ providers junction)
        items = []
        for e in self.encounters:
            r, raw = dict(e['rec'], PatientId=self.pid), e['raw']
            start = when(raw, raw.get('_hour', 13))
            r['StartDate'] = iso(start)
            if r.get('Status') == 'Finished':
                r.setdefault('EndDate', iso(start + datetime.timedelta(minutes=int(raw.get('_minutes', 30)))))
            r['FacilityId'] = self.fac_ids[raw.get('_facility', 0)]
            items.append((r, f'encounter {raw.get("_label", r.get("Category"))}'))
        self.enc_ids = self.ins_many('ClinicalEncounter', items)
        jp = []
        for e, eid in zip(self.encounters, self.enc_ids):
            if eid:
                jp += [({'ClinicalEncounterId': eid, 'PractitionerId': self.prov_ids[j]}, 'encounter provider') for j in e['raw'].get('_providers', [0])]
        self.ins_many('ClinicalEncounterProvider', jp)
        enc = lambda i: self.enc_ids[i] if i is not None and i < len(self.enc_ids) else None
        # 5 conditions + encounter diagnosis / reason
        items = []
        for c in self.conditions:
            r, raw = dict(c['rec'], PatientId=self.pid), c['raw']
            r['ConditionCodeId'] = self.ref('HealthCondition', 'ConditionCodeId', c['code'])
            if raw.get('_onset_days_ago'):
                r['OnsetStartDateTime'] = iso(when({'_days_ago': raw['_onset_days_ago']}))
            if enc(raw.get('_encounter')):
                r['ClinicalEncounterId'] = enc(raw['_encounter'])
            r.setdefault('RecordCreatorId', self.prov_ids[raw.get('_recorder', 0)])
            items.append((r, f'condition {r.get("ProblemName")}'))
        self.cond_ids = self.ins_many('HealthCondition', items)
        dx, rs = [], []
        for e, eid in zip(self.encounters, self.enc_ids):
            if not eid:
                continue
            for rank, j in enumerate(e['raw'].get('_diagnoses', [])):
                if self.cond_ids[j]:
                    dx.append(({'ClinicalEncounterId': eid, 'DiagnosisId': self.cond_ids[j], 'DiagnosisRank': rank + 1}, 'encounter diagnosis'))
            for j in e['raw'].get('_reasons', []):
                if self.cond_ids[j]:
                    rs.append(({'ClinicalEncounterId': eid, 'ReasonReferenceId': self.cond_ids[j]}, 'encounter reason'))
        self.ins_many('ClinicalEncounterDiagnosis', dx)
        self.ins_many('ClinicalEncounterReason', rs)
        cond = lambda i: self.cond_ids[i] if i is not None and i < len(self.cond_ids) else None
        # 6 allergies
        self.ins_many('AllergyIntolerance', [(dict(a['rec'], PatientId=self.pid, CodeId=self.ref('AllergyIntolerance', 'CodeId', a['code']),
                                                   **({'OnsetStartDateTime': iso(when({'_days_ago': a['raw']['_onset_days_ago']}))} if a['raw'].get('_onset_days_ago') else {})),
                                              f'allergy {a["code"]}') for a in self.allergies])
        # 7 medications: reuse Medication by Name, then request + statement
        names = [m['med']['Name'] for m in self.meds if m['med'].get('Name')]
        ex = {}
        if names:
            ex = {r['Name']: r['Id'] for r in o.q("SELECT Id, Name FROM Medication WHERE Name IN ('" + "','".join(n.replace("'", '') for n in names) + "')")}
        for m in self.meds:
            raw = m['raw']
            mid = ex.get(m['med']['Name'])
            if not mid:
                body = dict({'Status': 'Active'}, **m['med'])
                body['MedicationCodeId'] = self.ref('Medication', 'MedicationCodeId', raw.get('_code'))
                mid = self.ins('Medication', body, f'medication {body["Name"]}')
                ex[m['med']['Name']] = mid
            if not mid:
                continue
            start = when({'_days_ago': raw.get('_days_ago', 30)})
            req = dict(m['req'], PatientId=self.pid, MedicationId=mid, PrescribedDate=iso(start), RequesterId=self.prov_ids[raw.get('_prescriber', 0)],
                       PrescriptionPeriodStart=iso(start))
            if cond(raw.get('_condition')):
                req['ReasonReferenceId'] = cond(raw['_condition'])
            if enc(raw.get('_encounter')):
                req['ClinicalEncounterId'] = enc(raw['_encounter'])
            rid = self.ins('MedicationRequest', req, f'medication request {m["med"]["Name"]}')
            st = dict(m['st'], PatientId=self.pid, MedicationId=mid, StartDateTime=iso(start))
            if rid:
                st['MedicationRequestId'] = rid
            if cond(raw.get('_condition')):
                st['MedicationReasonId'] = cond(raw['_condition'])
            self.ins('MedicationStatement', st, f'medication statement {m["med"]["Name"]}')
        # 8 vitals series
        items = []
        for v in self.vitals:
            raw, base = v['raw'], v['base']
            lo, hi = base.get('LowerBaselineValue'), base.get('UpperBaselineValue')
            for d, val in raw['_points']:
                r = dict(base, ObservedSubjectId=self.pid, NumericValue=val, EffectiveDateTime=iso(when({'_days_ago': d})))
                r['CodeId'] = self.ref('CareObservation', 'CodeId', raw.get('_code'))
                if raw.get('_observer') is not None:
                    r['ObserverId'] = self.prov_ids[raw['_observer']]
                if lo is not None and hi is not None and 'ValueInterpretation' not in raw:
                    r['ValueInterpretation'] = 'High' if val > hi else 'Low' if val < lo else 'Normal'
                    r['HasMetExpectedValue'] = lo <= val <= hi
                items.append((r, f'observation {raw["Name"]} -{d}d'))
        self.ins_many('CareObservation', items)
        # 9 immunizations, procedures, referrals
        fac = lambda i: self.fac_ids[i] if i is not None else None
        self.ins_many('PatientImmunization', [(dict(x['rec'], PatientId=self.pid, VaccineCodeId=self.ref('PatientImmunization', 'VaccineCodeId', x['code']),
                                                    VaccinationDate=iso(when(x['raw'])), **({'FacilityId': fac(x['raw']['_facility'])} if x['raw'].get('_facility') is not None else {})),
                                               f'immunization {x["code"]}') for x in self.immunizations])
        items = []
        for x in self.procedures:
            r = dict(x['rec'], PatientId=self.pid, CodeId=self.ref('PatientMedicalProcedure', 'CodeId', x['code']), StartDate=iso(when(x['raw'])))
            if x['raw'].get('_facility') is not None:
                r['FacilityId'] = fac(x['raw']['_facility'])
            if cond(x['raw'].get('_condition')):
                r['ReasonReferenceId'] = cond(x['raw']['_condition'])
            items.append((r, f'procedure {x["code"]}'))
        self.ins_many('PatientMedicalProcedure', items)
        items = []
        for x in self.referrals:
            raw = x['raw']
            r = dict(x['rec'], PatientId=self.pid, RequestCodeId=self.ref('ClinicalServiceRequest', 'RequestCodeId', x['code']),
                     RequesterId=self.prov_ids[raw.get('_requester', 0)], StartDate=iso(when(raw)))
            if raw.get('_performer') is not None:
                r['PerformerId'] = self.prov_ids[raw['_performer']]
            if cond(raw.get('_condition')):
                r['ConditionId'] = cond(raw['_condition'])
            if raw.get('_facility') is not None:
                r['FacilityId'] = fac(raw['_facility'])
            items.append((r, f'referral {x["code"]}'))
        self.ref_ids = self.ins_many('ClinicalServiceRequest', items)
        # 10 barriers + alerts
        self.ins_many('CareBarrier', [(dict(x['rec'], PatientId=self.pid), f'barrier {x["rec"].get("Name")}') for x in self.barriers])
        self.ins_many('ClinicalAlert', [(dict(x['rec'], SubjectId=self.pid, CodeId=self.ref('ClinicalAlert', 'CodeId', x['code']),
                                              StartDate=iso(when(x['raw']))), f'alert {x["code"]}') for x in self.alerts])
        # 11 care program + enrollee
        self.prog_id = self.enr_id = None
        if self.program:
            if '_id' in self.program:
                self.prog_id = self.program['_id']
            else:
                body = dict(self.program)
                body.setdefault('StartDate', str((datetime.date.today() - datetime.timedelta(days=365))))
                self.prog_id = self.ins('CareProgram', body, f'care program {body.get("Name")}')
            if self.prog_id:
                self.enr_id = self.ins('CareProgramEnrollee', {'Name': f'{self.p_name} — {self.program.get("Name", "programa")}'[:80],
                                                               'CareProgramId': self.prog_id, 'AccountId': self.pid}, 'care program enrollee')
        # 12 care tasks
        tids = self.ins_many('Task', [(dict(t['rec'], WhatId=self.pid), f'task {t["rec"].get("Subject")}') for t in self.tasks])
        ct = []
        for t, tid in zip(self.tasks, tids):
            if not tid:
                continue
            r = {'TaskId': tid, 'BeneficiaryId': self.pid, 'ExpectedStartDate': iso(when(t['raw']))}
            if t['raw'].get('_requested_by') is not None:
                r['RequestedById'] = self.prov_ids[t['raw']['_requested_by']]
            ct.append((r, f'care task {t["rec"].get("Subject")}'))
        self.ins_many('CareTask', ct)
        # 13 calendar Event for each Planned encounter
        ev = []
        for e, eid in zip(self.encounters, self.enc_ids):
            if eid and e['rec'].get('Status') == 'Planned':
                start = when(e['raw'], e['raw'].get('_hour', 13))
                fname = next((f.get('n') or f.get('Name') for i, f in enumerate(self.facilities) if i == e['raw'].get('_facility', 0)), '')
                ev.append(({'Subject': e['raw'].get('_label', 'Turno'), 'WhatId': self.pid, 'StartDateTime': iso(start),
                            'EndDateTime': iso(start + datetime.timedelta(minutes=int(e['raw'].get('_minutes', 30)))),
                            'Location': fname, 'OwnerId': self.prof['me']['id']}, 'event turno'))
        self.ins_many('Event', ev)
        # 14 optional coordination case
        self.case_id = None
        if self.case:
            self.case_id = self.ins('Case', dict(self.case, AccountId=self.pid, **({'ContactId': self.p_contact} if self.p_contact else {})), 'case')

    # ---------------- verification ----------------
    def verify(self):
        o = self.org()
        if not getattr(self, 'pid', None):
            return
        p = self.pid
        exp = {'HealthCondition': ('PatientId', len(self.conditions)), 'AllergyIntolerance': ('PatientId', len(self.allergies)),
               'MedicationRequest': ('PatientId', len(self.meds)), 'MedicationStatement': ('PatientId', len(self.meds)),
               'ClinicalEncounter': ('PatientId', len(self.encounters)),
               'CareObservation': ('ObservedSubjectId', sum(len(v['raw']['_points']) for v in self.vitals)),
               'PatientImmunization': ('PatientId', len(self.immunizations)), 'PatientMedicalProcedure': ('PatientId', len(self.procedures)),
               'ClinicalServiceRequest': ('PatientId', len(self.referrals)), 'CareBarrier': ('PatientId', len(self.barriers)),
               'ClinicalAlert': ('SubjectId', len(self.alerts)), 'Identifier': ('ParentRecordId', len(self.identifiers)),
               'CareTask': ('BeneficiaryId', len(self.tasks)), 'CareProgramEnrollee': ('AccountId', 1 if self.program else 0)}
        self.counts_org = {}
        for obj, (fld, n) in exp.items():
            got = o.q(f"SELECT COUNT(Id) n FROM {obj} WHERE {fld}='{p}'")[0]['n']
            self.counts_org[obj] = got
            if got < n:
                self.errors.append(f'verify {obj}: {got}/{n} for the patient')
        eids = [x for x in self.enc_ids if x]
        if eids:
            inn = "('" + "','".join(eids) + "')"
            n_prov = o.q(f'SELECT COUNT(Id) n FROM ClinicalEncounterProvider WHERE ClinicalEncounterId IN {inn}')[0]['n']
            if n_prov < len(eids):
                self.errors.append(f'verify ClinicalEncounterProvider: {n_prov} for {len(eids)} encounters')
        nulls = o.q(f"SELECT COUNT(Id) n FROM HealthCondition WHERE PatientId='{p}' AND ConditionCodeId = null")[0]['n']
        if nulls:
            self.errors.append(f'verify HealthCondition: {nulls} without ConditionCodeId')

    def report(self):
        o = self.org()
        pid = getattr(self, 'pid', None)
        links = {}
        if pid:
            links['patient'] = o.link('Account', pid)
            links['org_account'] = o.link('Account', self.acc_id)
        for obj, rid, label in self.created:
            key = {'HealthCondition': 'condition', 'ClinicalEncounter': 'encounter', 'MedicationRequest': 'prescription',
                   'ClinicalServiceRequest': 'referral', 'CareProgram': 'care_program', 'HealthcareFacility': 'facility',
                   'HealthcareProvider': 'provider', 'AllergyIntolerance': 'allergy', 'CareBarrier': 'barrier',
                   'ClinicalAlert': 'alert', 'PatientMedicalProcedure': 'procedure', 'PatientImmunization': 'immunization',
                   'Case': 'case'}.get(obj)
            if key:
                n = sum(1 for k in links if k.startswith(key + '_'))
                links[f'{key}_{n}'] = o.link(obj, rid)
        for obj in ('HealthCondition', 'ClinicalEncounter', 'CareObservation', 'MedicationStatement'):
            links[f'list_{obj}'] = f'{o.light}/lightning/o/{obj}/list'
        counts = {}
        for obj, _, _ in self.created:
            counts[obj] = counts.get(obj, 0) + 1
        out = {'errors': self.errors, 'warnings': self.warn, 'patient': getattr(self, 'p_name', None), 'patient_id': pid,
               'provider_account': getattr(self, 'acc_name', None), 'codes_reused': getattr(self, 'codes_reused', 0),
               'counts_created': counts, 'counts_in_org': getattr(self, 'counts_org', {}), 'links': links,
               'created': [{'obj': a, 'id': b, 'label': c} for a, b, c in self.created]}
        os.makedirs(RUNS, exist_ok=True)
        json.dump(out, open(os.path.join(RUNS, f'{pid or "failed"}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        out.pop('created')
        print(json.dumps(out, ensure_ascii=False, indent=1))


def teardown(alias, run_file):
    """Delete what one run created (reverse order), keeping the shared catalog (CodeSet/Bundle/Medication)."""
    run = json.load(open(run_file, encoding='utf-8'))
    o = Org(alias)
    recs = [r for r in run.get('created', []) if r['obj'] not in KEEP_ON_TEARDOWN][::-1]
    # junctions/children cascade with their parent; delete leaf-first in chunks of 200 preserving reverse order
    ok, bad = 0, []
    for i in range(0, len(recs), 200):
        ch = recs[i:i + 200]
        r = o.call('DELETE', '/composite/sobjects?allOrNone=false&ids=' + ','.join(x['id'] for x in ch))
        for x, res in zip(ch, r if isinstance(r, list) else []):
            if res.get('success'):
                ok += 1
            elif not any(e.get('statusCode') == 'ENTITY_IS_DELETED' for e in res.get('errors', [])):
                bad.append(f"{x['obj']} {x['id']}: {res.get('errors')}")
    print(json.dumps({'deleted': ok, 'kept_catalog': len([r for r in run.get('created', []) if r['obj'] in KEEP_ON_TEARDOWN]),
                      'errors': bad}, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--spec')
    ap.add_argument('--validate-only', action='store_true')
    ap.add_argument('--teardown', help='runs/<PatientId>.json of a previous run')
    a = ap.parse_args()
    if a.teardown:
        teardown(a.org, a.teardown)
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
    b.execute()
    b.verify()
    b.report()


if __name__ == '__main__':
    main()
