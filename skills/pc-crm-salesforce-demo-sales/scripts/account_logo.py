"""Find a picture for a demo Account and upload it as `logo.jpg` (what the Customer 360 LWC reads).

The LWC (accountCustomer3603 & family) shows the newest file linked to the record whose
ContentDocument.Title = 'logo' and FileExtension = 'jpg'. This script builds exactly that.

Usage:
  # company: tries --url, then the site's own logo, then Wikimedia "<query>", then favicon, then initials
  python account_logo.py --org demos2026 --account 001... --mode company --name "Walmart" --domain walmart.com [--query "Walmart logo"]
  # look-alike / rubro photo for a fictional company (e.g. a storefront)
  python account_logo.py --org demos2026 --account 001... --mode company --name "Supermercado Don Pepe" --query "supermarket storefront"
  # person (Person Account): AI-generated front-facing face, never a real private person
  python account_logo.py --org demos2026 --account 001... --mode person --name "Martín Cabrera" --gender male --age 35-50
  Add --dry-run to only save the JPG locally (path printed) without uploading.
"""
import argparse, base64, html, io, json, os, re, ssl, subprocess, sys, tempfile, urllib.parse, urllib.request
try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = ssl.create_default_context()
from PIL import Image, ImageDraw, ImageFont

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
SIZE = 400


def get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read(), r.headers.get('Content-Type', '')


def to_jpg(raw, cover=False):
    """Decode any raster image -> square RGB JPG on white. cover=True crops (photos), else pads (logos)."""
    im = Image.open(io.BytesIO(raw))
    if getattr(im, 'n_frames', 1) > 1:
        im.seek(0)
    im = im.convert('RGBA')
    if min(im.size) < 48:
        raise ValueError(f'too small {im.size}')
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    im = Image.alpha_composite(bg, im).convert('RGB')
    w, h = im.size
    if cover:
        s = min(w, h)
        im = im.crop(((w - s) // 2, max(0, (h - s) // 3), (w - s) // 2 + s, max(0, (h - s) // 3) + s))
        im = im.resize((SIZE, SIZE), Image.LANCZOS)
    else:
        im.thumbnail((int(SIZE * .82), int(SIZE * .82)), Image.LANCZOS)
        canvas = Image.new('RGB', (SIZE, SIZE), (255, 255, 255))
        canvas.paste(im, ((SIZE - im.size[0]) // 2, (SIZE - im.size[1]) // 2))
        im = canvas
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=90)
    return out.getvalue()


def site_logo_candidates(domain):
    base = domain if domain.startswith('http') else 'https://' + domain
    raw, _ = get(base)
    page = raw.decode('utf-8', 'ignore')
    c = []
    imgs = re.findall(r'<img[^>]+>', page, re.I)
    for tag in imgs:  # <img> whose src/alt/class/id mentions logo, header first
        if re.search(r'logo', tag, re.I):
            m = re.search(r'(?:src|data-src)=["\']([^"\']+\.(?:png|jpe?g|webp)[^"\']*)', tag, re.I)
            if m:
                c.append(m.group(1))
    for pat in (r'<link[^>]+rel=["\'][^"\']*apple-touch-icon[^"\']*["\'][^>]*href=["\']([^"\']+)',
                r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\']([^"\']+)',
                r'<link[^>]+rel=["\'][^"\']*icon[^"\']*["\'][^>]*href=["\']([^"\']+\.png[^"\']*)'):
        c += re.findall(pat, page, re.I)
    return [urllib.parse.urljoin(base, html.unescape(u)) for u in c]


def wikimedia(query, n=5):
    q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6,
                                'gsrsearch': query, 'gsrlimit': n, 'prop': 'imageinfo', 'iiprop': 'url|mime',
                                'iiurlwidth': 600})
    raw, _ = get('https://commons.wikimedia.org/w/api.php?' + q)
    pages = sorted((json.loads(raw).get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    ok = ('image/jpeg', 'image/png', 'image/svg+xml', 'image/webp', 'image/gif')
    return [p['imageinfo'][0].get('thumburl') or p['imageinfo'][0]['url'] for p in pages
            if p.get('imageinfo') and p['imageinfo'][0].get('mime') in ok]


def initials(name, color='#0176D3'):
    im = Image.new('RGB', (SIZE, SIZE), color)
    d = ImageDraw.Draw(im)
    txt = ''.join(w[0] for w in re.findall(r'\w+', name)[:2]).upper() or '?'
    try:
        font = ImageFont.truetype('arialbd.ttf', 170)
    except OSError:
        font = ImageFont.load_default()
    b = d.textbbox((0, 0), txt, font=font)
    d.text(((SIZE - b[2] - b[0]) / 2, (SIZE - b[3] - b[1]) / 2), txt, fill='white', font=font)
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=92)
    return out.getvalue()


def find_image(a):
    tried = []
    def attempt(src, url, cover=False):
        try:
            raw, ctype = get(url)
            if 'svg' in ctype or url.lower().split('?')[0].endswith('.svg'):
                raise ValueError('svg')
            return to_jpg(raw, cover), f'{src}: {url}'
        except Exception as e:
            tried.append(f'{src} {url[:90]} -> {str(e)[:60]}')
            return None
    if a.url:
        r = attempt('url', a.url, cover=a.mode == 'person')
        if r: return r
    if a.mode == 'person':
        # 1) gender/age-selectable AI face (watermark strip on top -> cropped off)
        try:
            q = urllib.parse.urlencode({'time': 1, 'gender': a.gender, 'age': a.age, 'etnic': 'all'})
            meta = json.loads(get('https://this-person-does-not-exist.com/new?' + q)[0])
            raw, _ = get('https://this-person-does-not-exist.com' + meta['src'])
            im = Image.open(io.BytesIO(raw)).convert('RGB')
            w, h = im.size
            im = im.crop((int(w * .07), int(h * .07), int(w * .93), int(h * .93)))
            buf = io.BytesIO(); im.save(buf, 'PNG')
            return to_jpg(buf.getvalue(), cover=True), f'ai-face ({a.gender}, {a.age})'
        except Exception as e:
            tried.append(f'ai-face gendered -> {str(e)[:60]}')
        # 2) random AI face (gender not selectable)
        r = attempt('ai-face-random', 'https://thispersondoesnotexist.com/random-person.jpeg', cover=True)
        if r: return r
    else:
        if a.domain:
            try:
                for u in site_logo_candidates(a.domain)[:8]:
                    r = attempt('site', u)
                    if r: return r
            except Exception as e:
                tried.append(f'site {a.domain} -> {str(e)[:60]}')
        for q in filter(None, [a.query, f'{a.name} logo']):
            try:
                for u in wikimedia(q):
                    r = attempt('wikimedia', u, cover=not re.search(r'logo', q, re.I))
                    if r: return r
            except Exception as e:
                tried.append(f'wikimedia {q} -> {str(e)[:60]}')
        if a.domain:
            r = attempt('favicon', f'https://www.google.com/s2/favicons?domain={a.domain}&sz=256')
            if r: return r
    sys.stderr.write('\n'.join(tried) + '\n')
    return initials(a.name, a.color), 'initials (no image found)'


def sf_json(cmd):
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8')
    return json.loads(out.stdout[out.stdout.find('{'):])['result']


def upload(org, account_id, jpg):
    """org = alias (str) or an Org object from replicate_to_coworker (reuses its cached auth)."""
    body = {'Title': 'logo', 'PathOnClient': 'logo.jpg', 'FirstPublishLocationId': account_id,
            'VersionData': base64.b64encode(jpg).decode()}
    if not isinstance(org, str):
        r = org.call('POST', '/sobjects/ContentVersion', body)
        return r['id'], org.light + f'/lightning/r/Account/{account_id}/view'
    tok = sf_json(f'sf org auth show-access-token -o "{org}" --json')
    inst = sf_json(f'sf org display -o "{org}" --json')['instanceUrl'].rstrip('/')
    req = urllib.request.Request(f'{inst}/services/data/v62.0/sobjects/ContentVersion', method='POST',
                                 data=json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + (tok.get('accessToken') or tok.get('token')),
                                          'Content-Type': 'application/json'})
    cv = json.load(urllib.request.urlopen(req))['id']
    return cv, inst.replace('.my.salesforce.com', '.lightning.force.com') + f'/lightning/r/Account/{account_id}/view'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--account', required=True)
    ap.add_argument('--mode', choices=['company', 'person'], required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('--domain')
    ap.add_argument('--query', help='Wikimedia search, e.g. "Walmart logo" or "supermarket storefront"')
    ap.add_argument('--url', help='direct image URL (highest priority)')
    ap.add_argument('--color', default='#0176D3', help='initials fallback background')
    ap.add_argument('--gender', choices=['male', 'female'], default='male', help='person mode: match the persona you invented')
    ap.add_argument('--age', choices=['19-25', '26-35', '35-50', '50+'], default='35-50', help='person mode')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    jpg, source = find_image(a)
    path = os.path.join(tempfile.gettempdir(), f'logo_{a.account}.jpg')
    open(path, 'wb').write(jpg)
    res = {'source': source, 'local_preview': path, 'bytes': len(jpg)}
    if not a.dry_run:
        res['contentVersionId'], res['account_url'] = upload(a.org, a.account, jpg)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == '__main__':
    main()
