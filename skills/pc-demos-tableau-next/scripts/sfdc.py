"""Auth via sf CLI + REST helper for Salesforce / Data Cloud / Tableau Next APIs."""
import json, subprocess, sys, urllib.request, urllib.parse, urllib.error

API = 'v67.0'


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

    def call(self, method, path, body=None, timeout=600, raw=None, ctype='application/json'):
        """Returns parsed JSON (dict/list). Errors come back as a list of {errorCode, message}."""
        url = path if path.startswith('http') else self.base + path
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(url, method=method, data=data,
                                     headers={'Authorization': 'Bearer ' + self.token, 'Content-Type': ctype})
        try:
            resp = urllib.request.urlopen(req, timeout=timeout).read()
            return json.loads(resp) if resp else {}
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


def ok(r):
    return isinstance(r, dict) and bool(r.get('id') or r.get('success') or r.get('apiName'))


def log(*a):
    print(*a)
    sys.stdout.flush()
