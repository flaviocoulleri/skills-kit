"""Create Account fields end-to-end and map them into Data Cloud (ssot__Account__dlm).

Usage:
  python dc_fields.py --org demos2026 --fields fields.json [--dry-run] [--skip-deploy]

fields.json = [{"api":"Cliente_VIP","label":"Cliente VIP","type":"Checkbox"},
               {"api":"Score_Crediticio","label":"Score Crediticio","type":"Number","precision":4,"scale":0},
               {"api":"Nivel_Socioeconomico","label":"Nivel Socioeconómico","type":"Picklist","values":["ABC1","C2"]},
               {"api":"Marca","label":"Marca","type":"Text","length":80}, ...]
Types: Text, Number, Currency, Percent, Date, Checkbox, Picklist. `api` without __c, <=37 chars.

Steps: deploy CustomFields -> FLS read/edit on every internal profile -> PATCH Data Stream
sourceFields (additive) -> wait ACTIVE -> create DMO fields -> add field mappings -> run stream.
Every step is idempotent: fields/mappings that already exist are skipped.
"""
import argparse, json, os, subprocess, tempfile, time
from xml.sax.saxutils import escape
from sfdc import Org, DMO, log

TYPE_TO_SOURCE = {'Text': 'Text', 'Number': 'Number', 'Currency': 'Currency', 'Percent': 'Percent',
                  'Date': 'Date', 'Checkbox': 'Boolean', 'Picklist': 'Text'}


def field_xml(f):
    t = f['type']
    x = (f'<?xml version="1.0" encoding="UTF-8"?>\n<CustomField xmlns="http://soap.sforce.com/2006/04/metadata">\n'
         f'    <fullName>{f["api"]}__c</fullName>\n    <label>{escape(f["label"])}</label>\n    <type>{t}</type>\n')
    if t in ('Number', 'Currency', 'Percent'):
        x += f'    <precision>{f.get("precision", 16 if t == "Currency" else 5)}</precision>\n    <scale>{f.get("scale", 2 if t == "Currency" else 0)}</scale>\n    <required>false</required>\n'
    elif t == 'Text':
        x += f'    <length>{f.get("length", 80)}</length>\n    <required>false</required>\n'
    elif t == 'Checkbox':
        x += '    <defaultValue>false</defaultValue>\n'
    elif t == 'Picklist':
        x += '    <required>false</required>\n    <valueSet>\n        <restricted>true</restricted>\n        <valueSetDefinition>\n            <sorted>false</sorted>\n'
        for v in f['values']:
            x += f'            <value>\n                <fullName>{escape(v)}</fullName>\n                <default>false</default>\n                <label>{escape(v)}</label>\n            </value>\n'
        x += '        </valueSetDefinition>\n    </valueSet>\n'
    else:
        x += '    <required>false</required>\n'
    return x + '</CustomField>\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--fields', required=True)
    ap.add_argument('--dry-run', action='store_true', help='discovery + validation only, no writes')
    ap.add_argument('--skip-deploy', action='store_true', help='Account fields already exist')
    a = ap.parse_args()
    F = json.load(open(a.fields, encoding='utf-8'))
    bad = [f['api'] for f in F if len(f['api']) + 3 > 40 or '__' in f['api'] or f['type'] not in TYPE_TO_SOURCE]
    if bad:
        raise SystemExit(f'Invalid api name (>37 chars or "__") or type: {bad}')

    org = Org(a.org)
    stream_id, dlo = org.account_stream()
    mp = org.mapping_name(dlo)
    log(f'org {org.instance} | stream {stream_id} | DLO {dlo} | map {mp}')
    existing = {r['QualifiedApiName'] for r in org.query("SELECT QualifiedApiName FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName='Account'")}
    dmo, dlo_f = org.dmo_fields(), org.dlo_fields(dlo)
    new_crm = [f for f in F if f['api'] + '__c' not in existing]
    log(f'{len(F)} fields | new in CRM: {len(new_crm)} | already in DLO: {sum(f["api"] + "_c__c" in dlo_f for f in F)} | already in DMO: {sum(f["api"] + "__c" in dmo for f in F)}')
    if a.dry_run:
        return

    # 1. deploy
    if new_crm and not a.skip_deploy:
        tmp = tempfile.mkdtemp(prefix='segflds_')
        d = os.path.join(tmp, 'force-app/main/default/objects/Account/fields')
        os.makedirs(d)
        json.dump({'packageDirectories': [{'path': 'force-app', 'default': True}], 'sourceApiVersion': '62.0'}, open(os.path.join(tmp, 'sfdx-project.json'), 'w'))
        for f in new_crm:
            open(os.path.join(d, f['api'] + '__c.field-meta.xml'), 'w', encoding='utf-8').write(field_xml(f))
        out = subprocess.run(f'sf project deploy start --source-dir force-app -o "{a.org}" --wait 30 --json', shell=True, cwd=tmp, capture_output=True, text=True, encoding='utf-8')
        res = json.loads(out.stdout[out.stdout.find('{'):]).get('result', {})
        log('deploy', res.get('status'), res.get('numberComponentsDeployed'), 'errors', res.get('numberComponentErrors'))
        if res.get('status') != 'Succeeded':
            raise SystemExit(json.dumps(res.get('details', {}).get('componentFailures'), ensure_ascii=False)[:1500])
        # 2. FLS on all internal profiles (licenses without Account fail silently — expected)
        ps = org.query("SELECT Id FROM PermissionSet WHERE IsOwnedByProfile=true AND Profile.UserType='Standard'")
        recs = [{'attributes': {'type': 'FieldPermissions'}, 'ParentId': p['Id'], 'SobjectType': 'Account', 'Field': f'Account.{f["api"]}__c',
                 'PermissionsRead': True, 'PermissionsEdit': True} for p in ps for f in new_crm]
        ok = 0
        for i in range(0, len(recs), 200):
            ok += sum(1 for x in org.call('POST', '/composite/sobjects', {'allOrNone': False, 'records': recs[i:i + 200]}) if x.get('success'))
        log(f'FLS ok {ok}/{len(recs)} (rest = profiles whose license has no Account)')

    # 3. Data Stream sourceFields (additive)
    add = [{'name': f['api'] + '__c', 'dataType': TYPE_TO_SOURCE[f['type']]} for f in F if f['api'] + '_c__c' not in dlo_f]
    if add:
        org.wait_stream_active(stream_id)
        r = org.call('PATCH', f'/ssot/data-streams/{stream_id}', {'sourceFields': add})
        log('stream patch', r if isinstance(r, list) else f'ok (+{len(add)})')
        time.sleep(10)
        org.wait_stream_active(stream_id)
        dlo_f = org.dlo_fields(dlo)

    # 4. DMO fields
    create = [{'name': f['api'] + '__c', 'label': f['label'][:40], 'dataType': dlo_f[f['api'] + '_c__c']['dataType']}
              for f in F if f['api'] + '__c' not in dmo and f['api'] + '_c__c' in dlo_f]
    for i in range(0, len(create), 25):
        r = org.call('PATCH', f'/ssot/data-model-objects/{DMO}?dataspace=default', {'fields': create[i:i + 25]})
        log('dmo create', i, r if isinstance(r, list) else 'ok')

    # 5. mappings (atomic per call -> fall back to one by one)
    cur = org.call('GET', f'/ssot/data-model-object-mappings?dataspace=default&dloDeveloperName={dlo}&dmoDeveloperName={DMO}')
    mapped = {x['sourceFieldDeveloperName'] for x in cur['objectSourceTargetMaps'][0]['fieldMappings']}
    pairs = [{'sourceFieldDeveloperName': f['api'] + '_c__c', 'targetFieldDeveloperName': f['api'] + '__c'} for f in F if f['api'] + '_c__c' not in mapped]
    errs = []
    def mapit(ps):
        return org.call('PATCH', f'/ssot/data-model-object-mappings/{mp}/field-mappings?dataspace=default',
                        {'sourceEntityDeveloperName': dlo, 'targetEntityDeveloperName': DMO, 'fieldMapping': ps})
    for i in range(0, len(pairs), 25):
        ch = pairs[i:i + 25]
        if isinstance(mapit(ch), list):
            for p in ch:
                r = mapit([p])
                if isinstance(r, list):
                    errs.append((p['sourceFieldDeveloperName'], str(r)[:200]))
    log(f'mapped {len(pairs) - len(errs)}/{len(pairs)}', 'errors:', errs)

    # 6. run the stream so data lands
    log('run stream', org.call('POST', f'/ssot/data-streams/{stream_id}/actions/run', {}))


if __name__ == '__main__':
    main()
