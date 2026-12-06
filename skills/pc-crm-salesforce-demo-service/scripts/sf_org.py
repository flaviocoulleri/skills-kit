"""Minimal Salesforce REST client for the demo-service scripts (auth borrowed from the sf CLI).

Auth is cached in ../cache/auth_<alias>.json (each sf CLI call costs ~8s) and refreshed on 401.
"""
import json, os, subprocess, time, urllib.error, urllib.parse, urllib.request
try:
    import requests
except ImportError:
    requests = None

API = 'v62.0'
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache')


def sfj(cmd):
    o = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8').stdout
    return json.loads(o[o.find('{'):])['result']


class Org:
    def __init__(self, alias):
        self.alias = alias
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

    def call(self, m, p, b=None, _retry=True):
        url = p if p.startswith('http') else f'{self.inst}/services/data/{API}{p}'
        h = {'Authorization': 'Bearer ' + self.tok, 'Content-Type': 'application/json',
             'Sforce-Duplicate-Rule-Header': 'allowSave=true'}
        data = json.dumps(b) if b is not None else None
        if self.sess:
            r = self.sess.request(m, url, data=data, headers=h, timeout=300)
            status, body = r.status_code, r.content
        else:
            req = urllib.request.Request(url, method=m, data=data.encode() if data else None, headers=h)
            try:
                rr = urllib.request.urlopen(req, timeout=300)
                status, body = rr.status, rr.read()
            except urllib.error.HTTPError as e:
                status, body = e.code, e.read()
        if status == 401 and _retry:
            self.tok = self._login(os.path.join(CACHE_DIR, f'auth_{self.alias}.json'))['tok']
            return self.call(m, p, b, False)
        if not body:
            return {}
        try:
            return json.loads(body)
        except ValueError:
            return [{'errorCode': str(status), 'message': body[:300].decode('utf-8', 'replace')}]

    def q(self, soql):
        out, u = [], '/query?q=' + urllib.parse.quote(soql)
        while u:
            r = self.call('GET', u)
            if isinstance(r, list):
                raise RuntimeError(f'{soql[:120]} -> {r}')
            out += r['records']
            u = (r.get('nextRecordsUrl') or '').replace(f'/services/data/{API}', '') or None
        return out

    def create(self, obj, body):
        """Single insert. Returns (id, error-text)."""
        r = self.call('POST', f'/sobjects/{obj}', body)
        if isinstance(r, dict) and r.get('id'):
            return r['id'], None
        return None, '; '.join(f"{e.get('errorCode')}: {e.get('message')}" for e in (r if isinstance(r, list) else [r]))

    def create_many(self, obj, bodies):
        """Bulk insert via /composite/sobjects. Returns [(id, error-text)] aligned with bodies."""
        out = []
        for i in range(0, len(bodies), 200):
            ch = [{'attributes': {'type': obj}, **b} for b in bodies[i:i + 200]]
            r = self.call('POST', '/composite/sobjects', {'allOrNone': False, 'records': ch})
            if not isinstance(r, list) or (r and 'success' not in r[0]):
                out += [(None, str(r)[:300])] * len(ch)
                continue
            for x in r:
                out.append((x.get('id'), None) if x.get('success') else
                           (None, '; '.join(f"{e.get('statusCode')}: {e.get('message')}" for e in x.get('errors', []))))
        return out

    def update(self, obj, rid, body):
        r = self.call('PATCH', f'/sobjects/{obj}/{rid}', body)
        if r == {}:
            return None
        return '; '.join(f"{e.get('errorCode')}: {e.get('message')}" for e in (r if isinstance(r, list) else [r]))

    def link(self, obj, rid):
        return f'{self.light}/lightning/r/{obj}/{rid}/view'
