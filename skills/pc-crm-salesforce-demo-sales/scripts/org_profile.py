"""Org profile cache: everything Fase 2 used to discover with ~13 describes, in one JSON.

Usage:
  python org_profile.py --org demos2026            # print compact summary (refreshes cache if >7 days old)
  python org_profile.py --org demos2026 --refresh  # force refresh
  python org_profile.py --org demos2026 --products "creatina,whey,proteina"   # search the standard pricebook

Cache: ../cache/<alias>.json (createable fields with label/type/required/picklist values per object,
record types, std pricebook, Campaign "All Email Marketing", User "Flavio Coulleri", default BusinessHours,
custom fields resolved by label, active standard pricebook entries).
"""
import argparse, datetime, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(__file__))
from replicate_to_coworker import Org

OBJECTS = ['Account', 'Lead', 'Contact', 'Opportunity', 'OpportunityLineItem', 'Order', 'OrderItem', 'Case',
           'Quote', 'QuoteLineItem', 'Task', 'Event', 'Visit', 'RetailStore', 'ContentVersion',
           'OpportunityContactRole', 'OpportunityCompetitor', 'AccountContactRelation',
           'AccountPlan', 'AccountPlanObjective', 'AccountPlanObjectiveMeasure', 'AccountPlanObjMeasRela']
LABELS = {'Account': ['Frecuencia de compra', 'Campañas respondidas', 'Cantidad total de compras'], 'Order': ['Asunto']}
KEY_PICKLISTS = {'Account': ['Industry', 'Type', 'Rating'], 'Lead': ['Status', 'LeadSource', 'Rating', 'Industry', 'Salutation'],
                 'Opportunity': ['StageName', 'Type', 'LeadSource', 'ForecastCategoryName'], 'Order': ['Status', 'Type'],
                 'Case': ['Status', 'Origin', 'Priority', 'Type', 'Reason'], 'Quote': ['Status'], 'Task': ['Type', 'Status', 'Priority'],
                 'Event': ['Type'], 'Visit': ['Status', 'VisitPriority'],
                 'Contact': ['TitleType', 'DepartmentGroup'], 'OpportunityContactRole': ['Role'], 'AccountContactRelation': ['Roles'],
                 'AccountPlan': ['Status'], 'AccountPlanObjectiveMeasure': ['ValueType']}
# Lead qualification fields (ICP / scoring) shown in the summary when the org has them
LEAD_SCORING = ['SDO_Sales_Know_Decision_Maker__c', 'SDO_Sales_Decision_Timeframe__c', 'SDO_Sales_Project_Defined__c',
                'SDO_Sales_Has_Budget__c', 'SDO_Sales_Product_Interest__c', 'Calificacion_Agente_IA__c', 'pi__score__c', 'pi__grade__c']
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache')


def build(alias):
    o = Org(alias)
    prof = {'alias': alias, 'instance': o.inst, 'lightning': o.light, 'user': o.user,
            'generated': datetime.datetime.now().isoformat(timespec='seconds'), 'objects': {}, 'ids': {}, 'labels': {}}
    for obj in OBJECTS:
        d = o.call('GET', f'/sobjects/{obj}/describe')
        if not isinstance(d, dict) or 'fields' not in d:
            prof['objects'][obj] = None
            continue
        fs = {}
        for f in d['fields']:
            if not f.get('createable') and f['name'] not in ('TotalAmount', 'Amount'):
                continue
            e = {'l': f['label'], 't': f['type']}
            if f.get('createable') and not f.get('nillable') and not f.get('defaultedOnCreate') and f['type'] != 'boolean':
                e['req'] = 1
            if f['type'] in ('string', 'textarea', 'phone', 'email', 'url') and f.get('length'):
                e['len'] = f['length']
            if f.get('picklistValues'):
                e['pl'] = [p['value'] for p in f['picklistValues'] if p.get('active')]
                if f.get('restrictedPicklist'):
                    e['restricted'] = 1
            if f['type'] == 'reference':
                e['ref'] = f.get('referenceTo')
            if not f.get('createable'):
                e['ro'] = 1
            fs[f['name']] = e
        prof['objects'][obj] = {'fields': fs, 'rt': {r['developerName']: r['recordTypeId'] for r in d.get('recordTypeInfos', [])
                                                      if r.get('active') and not r.get('master')},
                                'rt_default': next((r['recordTypeId'] for r in d.get('recordTypeInfos', []) if r.get('defaultRecordTypeMapping')), None)}
    for obj, labels in LABELS.items():
        fs = (prof['objects'].get(obj) or {}).get('fields', {})
        for lab in labels:
            hits = [n for n, f in fs.items() if f['l'].strip().lower() == lab.lower()]
            prof['labels'][f'{obj}.{lab}'] = hits
    q = lambda s: o.q(s)
    first = lambda rs, k='Id': rs[0][k] if rs else None
    prof['ids'] = {
        'std_pricebook': first(q('SELECT Id FROM Pricebook2 WHERE IsStandard=true')),
        'campaign_aem': first(q("SELECT Id FROM Campaign WHERE Name='All Email Marketing' LIMIT 1")),
        'user_flavio': first(q("SELECT Id FROM User WHERE Name='Flavio Coulleri' AND IsActive=true LIMIT 1")),
        'running_user': first(q(f"SELECT Id FROM User WHERE Username='{o.user}'")),
        'business_hours': first(q('SELECT Id FROM BusinessHours WHERE IsActive=true AND IsDefault=true LIMIT 1')),
    }
    try:
        prof['currencies'] = [r['IsoCode'] for r in q('SELECT IsoCode FROM CurrencyType WHERE IsActive=true')]
    except RuntimeError:
        prof['currencies'] = ['single-currency']
    prof['pricebook'] = [{'id': r['Id'], 'p': r['Product2Id'], 'n': r['Product2']['Name'], 'fam': r['Product2'].get('Family'),
                          'price': r['UnitPrice']}
                         for r in q('SELECT Id, Product2Id, Product2.Name, Product2.Family, UnitPrice FROM PricebookEntry '
                                    'WHERE Pricebook2.IsStandard=true AND IsActive=true AND Product2.IsActive=true')]
    os.makedirs(CACHE_DIR, exist_ok=True)
    json.dump(prof, open(os.path.join(CACHE_DIR, f'{alias}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    return prof


def load(alias, refresh=False, max_days=7):
    p = os.path.join(CACHE_DIR, f'{alias}.json')
    if not refresh and os.path.exists(p):
        prof = json.load(open(p, encoding='utf-8'))
        age = datetime.datetime.now() - datetime.datetime.fromisoformat(prof['generated'])
        if age.days < max_days and all(o in prof['objects'] for o in OBJECTS):
            return prof
    return build(alias)


def summary(prof):
    print(f"ORG {prof['alias']} {prof['instance']} | cache {prof['generated']} | currencies {prof['currencies']}")
    print('IDS', json.dumps(prof['ids']))
    print('CUSTOM BY LABEL', json.dumps(prof['labels'], ensure_ascii=False))
    for obj, keys in KEY_PICKLISTS.items():
        od = prof['objects'].get(obj)
        if not od:
            print(f'{obj}: NOT AVAILABLE in this org')
            continue
        parts = [f"{k}={od['fields'][k]['pl']}" for k in keys if k in od['fields'] and od['fields'][k].get('pl')]
        print(f"{obj}: RT={list(od['rt'])} | " + ' | '.join(parts))
    lf = (prof['objects'].get('Lead') or {}).get('fields', {})
    print('LEAD SCORING:', ' | '.join(f"{k}{'=' + str(lf[k]['pl']) if lf[k].get('pl') else ' (' + lf[k]['t'] + ')'}" for k in LEAD_SCORING if k in lf) or 'none')
    print('ACCOUNT PLAN RT:', list((prof['objects'].get('AccountPlan') or {}).get('rt', {})) or 'NOT AVAILABLE')
    print('ORDER→OPP lookup:', 'OpportunityId' in prof['objects']['Order']['fields'])
    print(f"PRICEBOOK: {len(prof['pricebook'])} active std entries — search with --products")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--refresh', action='store_true')
    ap.add_argument('--products', help='comma-separated keywords to search product names/families')
    a = ap.parse_args()
    prof = load(a.org, a.refresh)
    if a.products:
        kws = [k.strip().lower() for k in a.products.split(',') if k.strip()]
        hits = [e for e in prof['pricebook'] if any(k in (e['n'] + ' ' + (e['fam'] or '')).lower() for k in kws)]
        for e in hits[:60]:
            print(f"{e['id']} | {e['n']} | {e['fam']} | listPrice {e['price']}")
        print(f'{len(hits)} matches')
    else:
        summary(prof)


if __name__ == '__main__':
    main()
