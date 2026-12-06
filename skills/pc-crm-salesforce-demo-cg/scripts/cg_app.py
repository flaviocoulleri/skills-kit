"""Duplica la app Lightning de referencia de CG ("Tucapel") con el nombre de la demo (p. ej. "Starbrands").

  python cg_app.py --org cg2 --name "Starbrands" [--src Tucapel] [--color B8893A] [--dry-run]

Qué hace (probado con Starbrands, 2026-10-20):
  1. Recupera la app origen con `sf project retrieve` y la reescribe: etiqueta, nombre de desarrollo, color de encabezado y descripción.
     Las pestañas, la barra de utilidades y las páginas (inicio CG, ficha de visita, ficha de cuenta) se comparten con el origen.
  2. NO pone logo: lo carga el usuario desde el App Builder (el script imprime el link de edición de la app).
  3. Despliega la app nueva (nunca toca la original).
  4. Copia la visibilidad de la app por perfil (SetupEntityAccess) para que la vean los mismos usuarios que ven la original.
Es idempotente: si la app ya existe, solo reescribe y vuelve a desplegar.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from cg_org import Org


def sh(cmd, cwd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8', cwd=cwd)
    out = r.stdout or ''
    try:
        return json.loads(out[out.find('{'):])
    except ValueError:
        raise SystemExit(f'{cmd}\n{out[-600:]}\n{(r.stderr or "")[-600:]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', default='cg2')
    ap.add_argument('--name', required=True, help='etiqueta de la app nueva (nombre del prospecto)')
    ap.add_argument('--src', default='Tucapel')
    ap.add_argument('--color', default='B8893A', help='color del encabezado (hex sin #); usar el de la marca')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    dev = re.sub(r'[^A-Za-z0-9]', '', a.name)
    o = Org(a.org)
    srcs = o.q(f"SELECT Id, DeveloperName FROM CustomApplication WHERE DeveloperName='{a.src}'", tooling=True)
    if not srcs:
        raise SystemExit(f'No existe la app origen "{a.src}" en {a.org}')
    tmp = tempfile.mkdtemp(prefix='cgapp_')
    os.makedirs(os.path.join(tmp, 'force-app'))
    open(os.path.join(tmp, 'sfdx-project.json'), 'w').write('{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"62.0"}')
    j = sh(f'sf project retrieve start -o "{a.org}" -m "CustomApplication:{a.src}" --json', tmp)
    base = os.path.join(tmp, 'force-app', 'main', 'default')
    f_src = os.path.join(base, 'applications', f'{a.src}.app-meta.xml')
    x = open(f_src, encoding='utf-8').read()
    x = re.sub(r'<label>.*?</label>', f'<label>{a.name}</label>', x, count=1)
    x = re.sub(r'<headerColor>.*?</headerColor>', f'<headerColor>#{a.color.lstrip("#")}</headerColor>', x, count=1)
    x = re.sub(r'<description>.*?</description>', f'<description>Retail Execution con CG Cloud: {a.name}</description>', x, count=1)
    x = re.sub(r'\s*<logo>.*?</logo>\s*<logoVersion>.*?</logoVersion>', '\n        ', x, count=1)   # el logo del origen no sirve para la demo nueva
    f_new = os.path.join(base, 'applications', f'{dev}.app-meta.xml')
    open(f_new, 'w', encoding='utf-8', newline='\n').write(x)
    os.remove(f_src)   # solo se despliega la app nueva
    if a.dry_run:
        print('DRY-RUN', f_new)
        return
    d = sh(f'sf project deploy start -o "{a.org}" -d force-app --json', tmp)
    res = d.get('result', {})
    if res.get('status') != 'Succeeded':
        fails = [x.get('problem') for x in (res.get('details', {}).get('componentFailures') or [])]
        raise SystemExit(f"Deploy falló: {res.get('errorMessage') or fails}")
    print(f'App "{a.name}" desplegada ({dev}), sin logo (lo pone el usuario)')
    new = o.q(f"SELECT Id FROM CustomApplication WHERE DeveloperName='{dev}'", tooling=True)[0]['Id']
    acc = o.q(f"SELECT ParentId FROM SetupEntityAccess WHERE SetupEntityType='TabSet' AND SetupEntityId='{srcs[0]['Id']}'")
    have = {r['ParentId'] for r in o.q(f"SELECT ParentId FROM SetupEntityAccess WHERE SetupEntityType='TabSet' AND SetupEntityId='{new}'")}
    ok = 0
    for r in acc:
        if r['ParentId'] in have:
            ok += 1
            continue
        resp = o.call('POST', '/sobjects/SetupEntityAccess', {'ParentId': r['ParentId'], 'SetupEntityId': new})
        if isinstance(resp, dict) and resp.get('success'):
            ok += 1
        else:
            print('   acceso omitido:', o.err(resp))
    print(f'Visibilidad copiada a {ok}/{len(acc)} perfiles/conjuntos de permisos')
    print(f'Abrir: {o.light}/lightning/app/c__{dev}')
    print(f'App Builder (para poner el logo): {o.inst}/visualEditor/appBuilder.app?id={new}')
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
