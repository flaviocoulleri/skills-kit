"""Conexión REST a una org (token del sf CLI) usada por cg_build / cg_cleanup / cg_audit.

Python + urllib manda UTF-8 real: no hay problema de tildes (a diferencia de `sf api request rest`
desde PowerShell, que lee el body como Latin-1).
"""
import json, ssl, subprocess, urllib.error, urllib.parse, urllib.request

API = 'v62.0'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = ssl.create_default_context()


def sfj(cmd):
    o = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8').stdout
    return json.loads(o[o.find('{'):])['result']


class SfError(RuntimeError):
    pass


class Org:
    def __init__(self, alias):
        self.alias = alias
        t = sfj(f'sf org auth show-access-token -o "{alias}" --json')
        d = sfj(f'sf org display -o "{alias}" --json')
        self.tok = t.get('accessToken') or t.get('token')
        self.inst = d['instanceUrl'].rstrip('/')
        self.light = self.inst.replace('.my.salesforce.com', '.lightning.force.com')
        self.username = d['username']
        self._desc = {}

    def call(self, m, p, b=None, raw=False):
        url = p if p.startswith('http') else f'{self.inst}/services/data/{API}{p}'
        h = {'Authorization': 'Bearer ' + self.tok, 'Content-Type': 'application/json',
             'Sforce-Duplicate-Rule-Header': 'allowSave=true'}
        req = urllib.request.Request(url, method=m, headers=h,
                                     data=json.dumps(b, ensure_ascii=False).encode('utf-8') if b is not None else None)
        try:
            data = urllib.request.urlopen(req, timeout=300).read()
            return data if raw else (json.loads(data) if data else {})
        except urllib.error.HTTPError as e:
            t = e.read()
            try:
                return json.loads(t)
            except ValueError:
                return [{'errorCode': str(e.code), 'message': t[:300].decode('utf-8', 'replace'), 'fields': []}]

    @staticmethod
    def err(r):
        if isinstance(r, list):
            return ' / '.join(str(x.get('message')) for x in r if isinstance(x, dict))
        return str(r)

    def q(self, soql, tooling=False):
        base = '/tooling/query?q=' if tooling else '/query?q='
        out, u = [], base + urllib.parse.quote(soql)
        while u:
            r = self.call('GET', u)
            if isinstance(r, list):
                raise SfError(f'{soql[:160]} -> {self.err(r)}')
            out += r['records']
            u = (r.get('nextRecordsUrl') or '').replace(f'/services/data/{API}', '') or None
        return out

    def q1(self, soql):
        r = self.q(soql)
        return r[0] if r else None

    def desc(self, o):
        if o not in self._desc:
            d = self.call('GET', f'/sobjects/{o}/describe')
            self._desc[o] = {f['name']: f for f in d.get('fields', [])} if isinstance(d, dict) else None
        return self._desc[o]

    def desc_full(self, o):
        """Describe completo (incluye childRelationships), cacheado."""
        k = '_full_' + o
        if k not in self._desc:
            d = self.call('GET', f'/sobjects/{o}/describe')
            self._desc[k] = d if isinstance(d, dict) else {}
        return self._desc[k]

    def insert(self, obj, body):
        r = self.call('POST', f'/sobjects/{obj}', body)
        if isinstance(r, dict) and r.get('id'):
            return r['id']
        raise SfError(f'INSERT {obj}: {self.err(r)}')

    def update(self, obj, rid, body):
        r = self.call('PATCH', f'/sobjects/{obj}/{rid}', body)
        if r not in ({}, None) and not (isinstance(r, dict) and r.get('success', True)):
            raise SfError(f'UPDATE {obj} {rid}: {self.err(r)}')

    def insert_many(self, obj, bodies):
        """Composite de a 200, allOrNone=false. Devuelve lista de (id|None, error|None) en orden."""
        out = []
        for i in range(0, len(bodies), 200):
            chunk = [dict(b, attributes={'type': obj}) for b in bodies[i:i + 200]]
            r = self.call('POST', '/composite/sobjects', {'allOrNone': False, 'records': chunk})
            if not isinstance(r, list) or (r and 'success' not in r[0]):
                out += [(None, self.err(r))] * len(chunk)
                continue
            out += [(x['id'], None) if x.get('success') else (None, ' / '.join(e.get('message', '') for e in x.get('errors', []))) for x in r]
        return out

    def delete_many(self, ids):
        """Borra de a 200 (urllib no tiene el problema del & de cmd). Devuelve lista de (id, ok, error)."""
        out = []
        for i in range(0, len(ids), 200):
            chunk = ids[i:i + 200]
            r = self.call('DELETE', '/composite/sobjects?allOrNone=false&ids=' + ','.join(chunk))
            if not isinstance(r, list) or (r and 'success' not in r[0]):
                out += [(x, False, self.err(r)) for x in chunk]
                continue
            out += [(x.get('id') or chunk[k], x.get('success'), ' / '.join(e.get('message', '') for e in x.get('errors', []))) for k, x in enumerate(r)]
        return out

    def upload(self, data, title, filename, link_to):
        """Sube bytes como ContentVersion vinculado al primer registro y comparte con el resto. Devuelve ContentDocumentId."""
        import base64
        cv = self.insert('ContentVersion', {'Title': title, 'PathOnClient': filename,
                                            'VersionData': base64.b64encode(data).decode(), 'FirstPublishLocationId': link_to[0]})
        doc = self.q1(f"SELECT ContentDocumentId FROM ContentVersion WHERE Id='{cv}'")['ContentDocumentId']
        for t in link_to[1:]:
            self.insert('ContentDocumentLink', {'ContentDocumentId': doc, 'LinkedEntityId': t, 'ShareType': 'V'})
        return doc


def fetch(url, timeout=40, referer=None):
    """Baja una imagen. Muchos sitios de marcas (AEM, Cloudflare) devuelven 403 sin Accept/Referer de navegador."""
    p = urllib.parse.urlparse(url)
    h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
         'Accept': 'image/avif,image/webp,image/apng,image/*,*/*;q=0.8', 'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
         'Referer': referer or f'{p.scheme}://{p.netloc}/'}
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout, context=CTX).read()


def ids_in(ids):
    return "('" + "','".join(ids) + "')" if ids else "('000000000000000')"
