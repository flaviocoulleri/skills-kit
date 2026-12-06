"""PDF de la cotización de la marca (botón LWC + Visualforce) para una demo CG, en dos pasos probados con Kativa en cg2.

  python cg_quote_pdf.py gen    --brand brand.json --project <SFDX quote-pdf-alfa>      # genera Apex + page + LWC + static resources
  python cg_quote_pdf.py deploy --org cg2 --brand brand.json --project <SFDX> --quote 0Q0... --account 001... [--pdf out.pdf]

`brand.json` (UTF-8, tildes tal cual):
  {"suffix": "Kativa", "client_name": "Starbrands Kativa", "address": "Lima, Perú", "phone": "...", "website": "...", "email": "...",
   "payment_account": "...", "payment_iban": "...", "payment_swift": "...", "primary": "B8893A", "dark": "1A1A1A",
   "logo": "ruta/logo.png", "photo": "ruta/foto.png", "logo_w": 170, "logo_h": 30, "photo_w": 190, "photo_h": 247,
   "hero_eyebrow": "...", "hero_title_1": "...", "hero_title_2": "...", "hero_subtitle": "...", "dao": "QuotePdfDAO"}
El logo y la foto se copian tal cual como static resources (si el logo es blanco, componerlo antes sobre el color oscuro).
Antes de `deploy`, publicar el preview como Artifact y esperar el OK del usuario (ver pc-crm-salesforce-quote-pdf-builder).

`deploy` hace, en este orden, lo que falló o hubo que rodear en la práctica:
  1. Crea `Quote.PDF__c` (texto 80) por Tooling API si no existe. El deploy de metadata del campo falló con UNKNOWN_EXCEPTION en cg2.
  2. Da lectura+edición en todos los perfiles internos (el de licencia Platform no admite Quote: se ignora).
  3. Despliega por partes y en orden de dependencia (static resources, page, Service, Controller, LWC; antes BrandingConfig y PageController).
     El deploy de todo junto también falló con UNKNOWN_EXCEPTION; por partes anda.
  4. Pone el botón en `SDO_Sales_Quote_Default` con la regla {!Record.PDF__c} = <suffix> y marca PDF__c en la cotización
     (script quote_pdf_page.py de pc-crm-salesforce-demo-sales).
  5. Genera el PDF real por Apex y lo guarda para revisarlo.
"""
import argparse, base64, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from cg_org import Org, SfError

TPL = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'pc-crm-salesforce-quote-pdf-builder', 'assets', 'templates')
SALES_SCRIPTS = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'pc-crm-salesforce-demo-sales', 'scripts')
MD = os.path.join('force-app', 'main', 'default')


def rd(n):
    return open(os.path.join(TPL, n), encoding='utf-8').read()


def wr(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write(s)


def gen(b, project):
    S = b['suffix']
    V = {'SUFFIX': S, 'CLIENT_NAME': b['client_name'], 'ADDRESS_LINE': b['address'], 'PHONE': b['phone'], 'WEBSITE': b['website'],
         'EMAIL': b['email'], 'PAYMENT_ACCOUNT': b['payment_account'], 'PAYMENT_IBAN': b['payment_iban'], 'PAYMENT_SWIFT': b['payment_swift'],
         'LOGO_RESOURCE_NAME': S + 'Logo', 'PHOTO_RESOURCE_NAME': S + 'ProductPhoto', 'PRIMARY_COLOR_HEX': b['primary'],
         'DARK_COLOR_HEX': b.get('dark', '1A1A1A'), 'DAO_CLASS_NAME': b.get('dao', 'QuotePdfDAO'), 'API_VERSION': '61.0',
         'LOGO_WIDTH': str(b['logo_w']), 'LOGO_HEIGHT': str(b['logo_h']), 'PHOTO_WIDTH': str(b['photo_w']), 'PHOTO_HEIGHT': str(b['photo_h']),
         'HERO_EYEBROW': b['hero_eyebrow'], 'HERO_TITLE_LINE_1': b['hero_title_1'], 'HERO_TITLE_LINE_2': b['hero_title_2'],
         'HERO_SUBTITLE': b['hero_subtitle'], 'CONTENT_TYPE': 'image/png'}

    def fill(s):
        for k, v in V.items():
            s = s.replace('{{' + k + '}}', v)
        left = re.findall(r'\{\{\w+\}\}', s)
        assert not left, f'placeholders sin resolver: {left}'
        return s
    P = os.path.join(project, MD)
    for base in ('QuotePdfBrandingConfig', 'QuotePdfPageController', 'QuotePdfService', 'QuotePdfController'):
        wr(f'{P}/classes/{base}{S}.cls', fill(rd(base + '.cls.tmpl')))
        wr(f'{P}/classes/{base}{S}.cls-meta.xml', fill(rd('ApexClass.cls-meta.xml.tmpl')))
    wr(f'{P}/pages/QuotePdfTemplate{S}.page', fill(rd('QuotePdfTemplate.page.tmpl')))
    wr(f'{P}/pages/QuotePdfTemplate{S}.page-meta.xml', fill(rd('ApexPage.page-meta.xml.tmpl')))
    d = f'{P}/lwc/quotePdfDownloadButton{S}'
    wr(f'{d}/quotePdfDownloadButton{S}.html', rd('lwc/quotePdfDownloadButton.html'))
    wr(f'{d}/quotePdfDownloadButton{S}.css', rd('lwc/quotePdfDownloadButton.css'))
    wr(f'{d}/quotePdfDownloadButton{S}.js', fill(rd('lwc/quotePdfDownloadButton.js.tmpl')))
    wr(f'{d}/quotePdfDownloadButton{S}.js-meta.xml', fill(rd('lwc/quotePdfDownloadButton.js-meta.xml.tmpl')))
    sr = f'{P}/staticresources'
    os.makedirs(sr, exist_ok=True)
    for n, src in ((S + 'Logo', b['logo']), (S + 'ProductPhoto', b['photo'])):
        dst = f'{sr}/{n}.png'
        if not (os.path.exists(dst) and os.path.samefile(src, dst)):   # si el origen ya es el recurso, no copiar: abrir el destino en 'wb' lo vacía (bug de 0 bytes)
            shutil.copyfile(src, dst)
        if os.path.getsize(dst) < 1000:
            raise SystemExit(f'{dst} quedó vacío o demasiado chico: revisar la imagen de origen')
        wr(f'{sr}/{n}.resource-meta.xml', fill(rd('StaticResource.resource-meta.xml.tmpl')))
    print('generado en', P)


def sf_deploy(org, project, paths):
    cmd = f'sf project deploy start -o "{org}" --ignore-conflicts --json ' + ' '.join(f'-d "{p}"' for p in paths)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8', cwd=project)
    out = r.stdout or ''
    j = json.loads(out[out.find('{'):])
    res = j.get('result', {})
    fails = [x.get('problem') for x in (res.get('details', {}).get('componentFailures') or [])]
    return res.get('status') == 'Succeeded', res.get('errorMessage') or ' / '.join(map(str, fails))


def ensure_field(o):
    if (o.desc('Quote') or {}).get('PDF__c'):
        print('Quote.PDF__c ya existe')
        return
    r = o.call('POST', '/tooling/sobjects/CustomField', {'FullName': 'Quote.PDF__c', 'Metadata': {
        'label': 'PDF', 'type': 'Text', 'length': 80, 'required': False, 'unique': False,
        'description': 'Cliente cuyo boton de cotizacion en PDF se muestra en esta Quote.'}})
    if not (isinstance(r, dict) and r.get('success')):
        raise SfError(f'crear Quote.PDF__c: {o.err(r)}')
    print('Quote.PDF__c creado')


def field_fls(o):
    ps = o.q("SELECT Id, Profile.Name FROM PermissionSet WHERE IsOwnedByProfile=true AND Profile.UserLicense.Name IN ('Salesforce','Salesforce Platform')")
    have = {x['ParentId'] for x in o.q("SELECT ParentId FROM FieldPermissions WHERE Field='Quote.PDF__c'")}
    ok = 0
    for p in ps:
        if p['Id'] in have:
            ok += 1
            continue
        r = o.call('POST', '/sobjects/FieldPermissions', {'Field': 'Quote.PDF__c', 'ParentId': p['Id'], 'SobjectType': 'Quote',
                                                           'PermissionsRead': True, 'PermissionsEdit': True})
        if isinstance(r, dict) and r.get('success'):
            ok += 1
        else:
            print(f"   FLS omitido en {p['Profile']['Name']}: {o.err(r)}")
    print(f'FLS: {ok}/{len(ps)} perfiles')


def pdf_test(o, suffix, quote, out):
    apex = (f"PageReference p = Page.QuotePdfTemplate{suffix}; p.getParameters().put('id','{quote}'); "
            "String s = EncodingUtil.base64Encode(p.getContentAsPDF()); "
            "for(Integer i=0;i<s.length();i+=2000){ System.debug('CH:' + s.substring(i, Math.min(i+2000,s.length()))); }")
    f = os.path.join(os.environ.get('TEMP', '.'), 'cg_pdf.apex')
    open(f, 'w', encoding='utf-8').write(apex)
    r = subprocess.run(f'sf apex run -o "{o.alias}" -f "{f}"', shell=True, capture_output=True, text=True, encoding='utf-8')
    b64 = ''.join(re.findall(r'CH:([A-Za-z0-9+/=]+)', r.stdout))
    if len(b64) < 1000:
        raise SfError('no se pudo generar el PDF: ' + (r.stdout or r.stderr)[-500:])
    open(out, 'wb').write(base64.b64decode(b64))
    print('PDF de prueba:', out)


def deploy(a, b):
    o, S, P = Org(a.org), b['suffix'], a.project
    ensure_field(o)
    field_fls(o)
    cls = lambda n: f'{MD}/classes/{n}{S}.cls'
    steps = [[cls('QuotePdfBrandingConfig')], [cls('QuotePdfPageController')],
             [f'{MD}/staticresources/{S}Logo.png', f'{MD}/staticresources/{S}ProductPhoto.png'],
             [f'{MD}/pages/QuotePdfTemplate{S}.page'], [cls('QuotePdfService')], [cls('QuotePdfController')],
             [f'{MD}/lwc/quotePdfDownloadButton{S}']]
    for st in steps:
        ok, msg = sf_deploy(a.org, P, st)
        print(('OK    ' if ok else 'FALLÓ '), ', '.join(os.path.basename(x) for x in st), msg or '')
        if not ok:
            raise SystemExit(2)
    for r in o.q(f"SELECT Name, BodyLength FROM StaticResource WHERE Name IN ('{S}Logo', '{S}ProductPhoto')"):
        if (r['BodyLength'] or 0) < 1000:
            raise SystemExit(f"El static resource {r['Name']} quedó vacío en la org ({r['BodyLength']} bytes): el PDF saldría con imágenes rotas")
    cmd = [sys.executable, os.path.join(SALES_SCRIPTS, 'quote_pdf_page.py'), '--org', a.org, '--component', f'quotePdfDownloadButton{S}',
           '--value', S, '--quote', a.quote] + (['--account', a.account] if a.account else [])
    subprocess.run(cmd, check=True, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    if a.pdf:
        pdf_test(o, S, a.quote, a.pdf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['gen', 'deploy'])
    ap.add_argument('--org', default='cg2')
    ap.add_argument('--brand', required=True)
    ap.add_argument('--project', required=True)
    ap.add_argument('--quote')
    ap.add_argument('--account')
    ap.add_argument('--pdf')
    a = ap.parse_args()
    b = json.load(open(a.brand, encoding='utf-8-sig'))
    if a.cmd == 'gen':
        gen(b, a.project)
    else:
        if not a.quote:
            raise SystemExit('--quote es obligatorio en deploy')
        deploy(a, b)


if __name__ == '__main__':
    main()
