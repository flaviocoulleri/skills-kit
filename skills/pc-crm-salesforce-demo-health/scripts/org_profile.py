"""Health Cloud org profile: everything Fase 2 needs, in one cached JSON.

Usage:
  python org_profile.py --org demos2026             # compact summary (refreshes cache if >7 days old)
  python org_profile.py --org demos2026 --refresh   # force refresh
  python org_profile.py --org demos2026 --codes "I10,E11"   # look up existing CodeSets to reuse

Cache: ../cache/<alias>.json — createable fields (label/type/required/picklist) per clinical object, Account person
record types, existing HealthcareFacility / HealthcareProvider / CareProgram / CodeSet catalog, UnitOfMeasure and
the Health apps. Clinical objects that are not createable in the org come back as null (Health Cloud off).
"""
import argparse, datetime, json, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(__file__))
from sf_org import Org, CACHE_DIR

OBJECTS = ['Account', 'Identifier', 'HealthcareFacility', 'HealthcareProvider', 'CodeSet', 'CodeSetBundle',
           'HealthCondition', 'AllergyIntolerance', 'Medication', 'MedicationRequest', 'MedicationStatement',
           'ClinicalEncounter', 'ClinicalEncounterProvider', 'ClinicalEncounterDiagnosis', 'ClinicalEncounterReason',
           'CareObservation', 'PatientImmunization', 'PatientMedicalProcedure', 'ClinicalServiceRequest', 'CareBarrier',
           'ClinicalAlert', 'CareProgram', 'CareProgramEnrollee', 'CareTask', 'Task', 'Event', 'Case']
CLINICAL = OBJECTS[1:22]


def build(alias):
    o = Org(alias)
    prof = {'alias': alias, 'instance': o.inst, 'lightning': o.light, 'user': o.user,
            'generated': datetime.datetime.now().isoformat(timespec='seconds'), 'objects': {}}
    for obj in OBJECTS:
        d = o.call('GET', f'/sobjects/{obj}/describe')
        if not isinstance(d, dict) or 'fields' not in d or not d.get('createable'):
            prof['objects'][obj] = None
            continue
        fs = {}
        for f in d['fields']:
            if not f.get('createable'):
                continue
            e = {'l': f['label'], 't': f['type']}
            if not f.get('nillable') and not f.get('defaultedOnCreate') and f['type'] != 'boolean':
                e['req'] = 1
            if f['type'] in ('string', 'textarea', 'phone', 'email', 'url') and f.get('length'):
                e['len'] = f['length']
            if f.get('picklistValues'):
                e['pl'] = [p['value'] for p in f['picklistValues'] if p.get('active')]
            if f['type'] == 'reference':
                e['to'] = f.get('referenceTo')
            fs[f['name']] = e
        prof['objects'][obj] = {'fields': fs,
                                'rt': {r['developerName']: r['recordTypeId'] for r in d.get('recordTypeInfos', [])
                                       if r.get('active') and not r.get('master')}}
    q = o.q
    prof['person_rt'] = [r['DeveloperName'] for r in q("SELECT DeveloperName FROM RecordType WHERE SobjectType='Account' "
                                                         "AND IsPersonType=true AND IsActive=true")]
    me = q(f"SELECT Id, Name FROM User WHERE Username='{o.user}'")[0]
    prof['me'] = {'id': me['Id'], 'name': me['Name']}
    ok = lambda obj: prof['objects'].get(obj) is not None
    prof['facilities'] = [{'id': r['Id'], 'n': r['Name'], 'acc': r['AccountId']} for r in
                          q('SELECT Id, Name, AccountId FROM HealthcareFacility ORDER BY Name LIMIT 200')] if ok('HealthcareFacility') else []
    prof['providers'] = [{'id': r['Id'], 'n': r['Name'], 'type': r['ProviderType'], 'acc': r['AccountId']} for r in
                         q('SELECT Id, Name, ProviderType, AccountId FROM HealthcareProvider ORDER BY Name LIMIT 200')] if ok('HealthcareProvider') else []
    prof['programs'] = [{'id': r['Id'], 'n': r['Name'], 'status': r['Status']} for r in
                        q('SELECT Id, Name, Status FROM CareProgram ORDER BY Name LIMIT 200')] if ok('CareProgram') else []
    prof['uom'] = [{'id': r['Id'], 'n': r['Name'], 'code': r['UnitCode']} for r in q('SELECT Id, Name, UnitCode FROM UnitOfMeasure')]
    apps = q("SELECT DurableId, DeveloperName, Label FROM AppDefinition WHERE UiType='Lightning'")
    prof['apps'] = [{'id': a['DurableId'], 'dev': a['DeveloperName'], 'n': a['Label']} for a in apps]
    prof['n_codes'] = q('SELECT COUNT(Id) n FROM CodeSet')[0]['n'] if ok('CodeSet') else 0
    os.makedirs(CACHE_DIR, exist_ok=True)
    json.dump(prof, open(os.path.join(CACHE_DIR, f'{alias}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    return prof


def load(alias, refresh=False, max_days=7):
    p = os.path.join(CACHE_DIR, f'{alias}.json')
    if not refresh and os.path.exists(p):
        prof = json.load(open(p, encoding='utf-8'))
        age = datetime.datetime.now() - datetime.datetime.fromisoformat(prof['generated'])
        if age.days < max_days:
            return prof
    return build(alias)


def summary(prof):
    objs = prof['objects']
    off = [x for x in CLINICAL if not objs.get(x)]
    print(f"ORG {prof['alias']} | user {prof['me']['name']} | cache {prof['generated']}")
    print('Health Cloud: ' + ('OK, todos los objetos clinicos creables' if not off else f'NO CREABLES: {off}'))
    print(f"Person Account RTs: {prof['person_rt']}")
    pl = lambda o, f: (((objs.get(o) or {}).get('fields') or {}).get(f) or {}).get('pl')
    for o, f in [('HealthCondition', 'ConditionStatus'), ('HealthCondition', 'Severity'), ('AllergyIntolerance', 'Category'),
                 ('ClinicalEncounter', 'Category'), ('ClinicalEncounter', 'Status'), ('MedicationRequest', 'Status'),
                 ('CareObservation', 'Category'), ('HealthcareProvider', 'ProviderType'), ('CareProgram', 'Status'),
                 ('Account', 'PersonGenderIdentity')]:
        v = pl(o, f)
        if v:
            print(f'  {o}.{f}: {v}')
    print(f"Facilities ({len(prof['facilities'])}): {[x['n'] for x in prof['facilities']][:15]}")
    print(f"Providers ({len(prof['providers'])}): {[x['n'] for x in prof['providers']][:15]}")
    print(f"CarePrograms ({len(prof['programs'])}): {[x['n'] for x in prof['programs']][:15]}")
    print(f"CodeSets en la org: {prof['n_codes']} | UoM: {[u['code'] for u in prof['uom']]}")
    health_apps = [a['n'] for a in prof['apps'] if any(k in a['n'].lower() for k in ('health', 'salud', 'pacient', 'patient', 'care', 'clinic', 'medical'))]
    print(f'Apps de salud: {health_apps}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--refresh', action='store_true')
    ap.add_argument('--codes', help='comma-separated codes to look up in CodeSet')
    a = ap.parse_args()
    prof = load(a.org, a.refresh)
    summary(prof)
    if a.codes:
        codes = [c.strip().replace("'", '') for c in a.codes.split(',') if c.strip()]
        rows = Org(a.org).q("SELECT Id, Name, Code, SourceSystem FROM CodeSet WHERE Code IN ('" + "','".join(codes) + "')")
        print('CODES')
        for r in rows:
            print(f"  {r['Code']} | {r['SourceSystem']} | {r['Name']} | {r['Id']}")
        if not rows:
            print('  (ninguno: el build los crea)')


if __name__ == '__main__':
    main()
