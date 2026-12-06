"""Create a Data Cloud segment on ssot__Account__dlm and wait for its member count.

Usage:
  python create_segment.py --org demos2026 --spec segment.json [--dry-run]

segment.json = {
  "name": "VIP con intención de recambio",          # displayName — must be unique in the org
  "description": "…",
  "operator": "and",                                  # and | or (flat, single level)
  "filters": [
    {"field": "Cliente_VIP__c", "op": "equal", "value": true},
    {"field": "Intencion_de_Recambio__c", "op": "in", "value": ["Alta","Media"]},
    {"field": "Score_Crediticio__c", "op": "greater than or equal", "value": 700},
    {"field": "Fecha_Ultimo_Chequeo__c", "op": "before", "value": "2026-04-01"},
    {"field": "Fin_de_Permanencia__c", "op": "in the next number of days", "value": 60}
  ]
}
The comparison JSON (type, data/business type, value vs values) is derived from the DMO field type,
so you only pick field/op/value. Verified operators — Text: equal, not equal, contains, in;
Number: equal, greater than, greater than or equal, less than or equal; Boolean: equal, has value,
no value; Date: equal, before, after, in the next number of days; DateTime: after, before, between.
"""
import argparse, json, re, time, unicodedata
from sfdc import Org, DMO, log


def comparison(f, ftype):
    base = {'path': None, 'joinPath': None, 'subject': {'objectApiName': DMO, 'fieldApiName': f['field']},
            'selfReference': False, 'operator': f['op'], 'subjectFieldSourceType': 'DIRECT'}
    v = f['value']
    if ftype == 'Boolean':
        return {**base, 'type': 'BooleanComparison', 'subjectFieldDataType': 'BOOLEAN', 'subjectFieldBusinessType': 'BOOLEAN', 'value': bool(v)}
    if ftype in ('Number', 'Currency', 'Percent'):   # Currency MUST be NUMBER business type (CURRENCY -> COUNTING_FAILED)
        return {**base, 'type': 'NumberComparison', 'subjectFieldDataType': 'NUMBER',
                'subjectFieldBusinessType': 'PERCENT' if ftype == 'Percent' else 'NUMBER', 'businessTypeArgument': None, 'value': v}
    if ftype == 'Date':
        if f['op'].startswith('in the next'):
            return {**base, 'type': 'RelativeToNowDateComparison', 'subjectFieldDataType': 'DATE_ONLY', 'subjectFieldBusinessType': 'DATE_ONLY', 'value': int(v)}
        return {**base, 'type': 'DateOnlyComparison', 'subjectFieldDataType': 'DATE_ONLY', 'subjectFieldBusinessType': 'DATE_ONLY', 'value': v if isinstance(v, list) else [v]}
    if ftype == 'DateTime':
        return {**base, 'type': 'DateComparison', 'subjectFieldDataType': 'DATE', 'subjectFieldBusinessType': 'DATE', 'value': v if isinstance(v, list) else [v]}
    return {**base, 'type': 'TextComparison', 'subjectFieldDataType': 'TEXT', 'subjectFieldBusinessType': 'TEXT', 'values': v if isinstance(v, list) else [v]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--spec', required=True)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    s = json.load(open(a.spec, encoding='utf-8'))
    org = Org(a.org)
    dmo = org.dmo_fields()
    missing = [f['field'] for f in s['filters'] if f['field'] not in dmo]
    if missing:
        raise SystemExit(f'Fields not in {DMO}: {missing} — create/map them first with dc_fields.py')
    crit = {'type': 'LogicalComparison', 'operator': s.get('operator', 'and'),
            'filters': [comparison(f, dmo[f['field']]['type']) for f in s['filters']]}
    dev = re.sub(r'[^A-Za-z0-9]+', '_', unicodedata.normalize('NFKD', s['name']).encode('ascii', 'ignore').decode()).strip('_')[:80]
    if org.query(f"SELECT Id FROM MarketSegment WHERE Name = '{s['name'].replace(chr(39), chr(92) + chr(39))}'"):
        raise SystemExit(f'A segment named "{s["name"]}" already exists — pick another name (displayName must be unique)')
    body = {'developerName': dev, 'displayName': s['name'], 'description': s.get('description', ''),
            'segmentOnApiName': DMO, 'segmentType': 'EinsteinGptSegmentsUI',
            'includeCriteria': json.dumps(crit, ensure_ascii=False)}
    if a.dry_run:
        print(json.dumps(body, ensure_ascii=False, indent=1))
        return
    r = org.call('POST', '/ssot/segments?dataspace=default', body)
    if isinstance(r, list):
        raise SystemExit(f'create failed: {r}')
    sid = r['marketSegmentId']
    if r.get('apiName') != dev:
        log(f'WARNING: developerName {dev} already existed — the API returned the OLD segment unchanged')
    for _ in range(18):
        time.sleep(10)
        m = org.call('GET', f'/sobjects/MarketSegment/{sid}')
        if m.get('SegmentStatus') not in ('PROCESSING', 'COUNTING', 'PUBLISHING', None):
            break
    log(json.dumps({'id': sid, 'name': s['name'], 'status': m.get('SegmentStatus'), 'members': m.get('LastSegmentMemberCount'),
                    'total': m.get('LastSegmentTotalCount'), 'error': m.get('LastSegmentStatusErrorCode'),
                    'url': f'{org.lightning}/lightning/r/MarketSegment/{sid}/view'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
