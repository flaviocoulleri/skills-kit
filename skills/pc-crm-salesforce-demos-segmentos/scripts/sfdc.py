"""Shared helpers: auth via sf CLI, REST calls, Account DLO/DMO/stream/mapping discovery."""
import json, subprocess, sys, time, urllib.request, urllib.parse, urllib.error

API = 'v67.0'
DMO = 'ssot__Account__dlm'


def sf_json(cmd):
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8')
    return json.loads(out.stdout[out.stdout.find('{'):])


class Org:
    def __init__(self, alias):
        self.alias = alias
        r = sf_json(f'sf org auth show-access-token -o "{alias}" --json')['result']
        self.token = r.get('accessToken') or r.get('token')
        d = sf_json(f'sf org display -o "{alias}" --json')['result']
        self.instance = d['instanceUrl'].rstrip('/')
        self.lightning = self.instance.replace('.my.salesforce.com', '.lightning.force.com')
        self.base = f'{self.instance}/services/data/{API}'

    def call(self, method, path, body=None, timeout=600):
        url = path if path.startswith('http') else self.base + path
        req = urllib.request.Request(url, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={'Authorization': 'Bearer ' + self.token,
                                              'Content-Type': 'application/json'})
        try:
            return json.load(urllib.request.urlopen(req, timeout=timeout))
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return json.loads(raw or b'[]') or [{'errorCode': str(e.code), 'message': ''}]
            except ValueError:
                return [{'errorCode': str(e.code), 'message': raw[:300].decode('utf-8', 'replace')}]

    def query(self, soql):
        recs, u = [], '/query?q=' + urllib.parse.quote(soql)
        while u:
            r = self.call('GET', u)
            if isinstance(r, list):
                raise RuntimeError(r)
            recs += r['records']
            u = r.get('nextRecordsUrl')
            if u:
                u = u.replace(f'/services/data/{API}', '')
        return recs

    # ---------- Data Cloud discovery (Account) ----------
    def account_stream(self):
        """Return (stream_id, dlo_name) for the CRM Data Stream ingesting Account."""
        off = 0
        while True:
            r = self.call('GET', f'/ssot/data-streams?limit=50&offset={off}')
            items = r.get('dataStreams', []) if isinstance(r, dict) else []
            for s in items:
                c = (s.get('connectorInfo') or {}).get('connectorDetails') or {}
                if c.get('sourceObject') == 'Account' and s.get('connectorInfo', {}).get('connectorType') == 'SalesforceDotCom':
                    return s['recordId'], s['dataLakeObjectInfo']['name']
            if len(items) < 50:
                break
            off += 50
        raise RuntimeError('No CRM Data Stream for Account found — create it in Data Cloud first')

    def mapping_name(self, dlo):
        r = self.call('GET', f'/ssot/data-model-object-mappings?dataspace=default&dloDeveloperName={dlo}&dmoDeveloperName={DMO}')
        if isinstance(r, list):
            raise RuntimeError(r)
        return r['objectSourceTargetMaps'][0]['developerName']

    def dmo_fields(self):
        return {f['name']: f for f in self.call('GET', f'/ssot/data-model-objects/{DMO}?dataspace=default')['fields']}

    def dlo_fields(self, dlo):
        return {f['name']: f for f in self.call('GET', f'/ssot/data-lake-objects/{dlo}?dataspace=default')['dataLakeObjects'][0]['fields']}

    def wait_stream_active(self, stream_id, tries=60):
        for _ in range(tries):
            d = self.call('GET', f'/ssot/data-streams/{stream_id}')
            if isinstance(d, dict) and d.get('status') == 'ACTIVE':
                return d
            time.sleep(15)
        raise RuntimeError('Data Stream did not return to ACTIVE')


def log(*a):
    print(*a)
    sys.stdout.flush()
