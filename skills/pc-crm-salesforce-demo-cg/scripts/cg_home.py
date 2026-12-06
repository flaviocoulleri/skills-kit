"""Home propio para la app de la demo + LWC "Inteligencia de Mercado" (alertas inteligentes) como el `aialertstucapel` de Tucapel.

  python cg_home.py --org cg2 --name "Starbrands" --alerts alerts.json --account 001... [--src-home RCG_IDO_Home_CG_Cloud_App_Home]

`alerts.json` (UTF-8, 4 alertas con datos REALES de la demo; Claude las escribe):
  {"title": "Inteligencia de Mercado",
   "alerts": [{"label": "Promoción en curso", "message": "La promo Kativa Coconut Precio Especial vence el 7 de noviembre y va 12% bajo lo planificado en Tottus Mall del Sur.",
               "hint": "Toca abajo para ver las promociones vigentes", "detail": "Texto que se despliega con Ver más: qué pasa y la acción sugerida.", "button": "Ver Promociones", "action": "promotions", "image": "ruta/producto.png"},
              {"label": "Oportunidad de Surtido", "message": "...", "hint": "...", "button": "Ver Cuenta", "action": "account", "image": "..."}]}
  action: "promotions" (lista de promociones de la cuenta) o "account" (la ficha de la cuenta). "detail" (opcional, por defecto "hint") es el texto que
  se despliega en la ficha de Cuenta al tocar "Ver más"; el componente de la cuenta está en español y es autocontenido.

Qué hace (probado con Starbrands, 2026-10-20) — dos páginas, mismas alertas:
  1. Genera el LWC `aiAlerts<Prospecto>` (tarjeta con imagen de producto, etiqueta, mensaje, ayuda, botón con navegación y "Descartar") y sube las
     imágenes como static resources `<prospecto>Alert1..4`.
  2. Duplica el home de CG de la org (`--src-home`) como `<Prospecto>_Home`, reemplazando el componente `aialertstucapel` por el LWC nuevo.
  3. Duplica la ficha de Cuenta de la org (FlexiPage `Account`, la que usa la app de Tucapel) como `<Prospecto>_Account`, reemplazando el LWC
     `alertasInteligentesTucapel` ("Alertas Inteligentes - Tucapel") por `alertasInteligentes<Prospecto>` (usa el componente compartido `smartAlertList`).
  4. Apunta los overrides de la app `<Prospecto>` (creada con cg_app.py): pestaña Inicio → `<Prospecto>_Home`, ficha de Cuenta → `<Prospecto>_Account`
     y ficha de Cotización (View/Quote) → `SDO_Sales_Quote_Default` (la página compartida con el botón de PDF por marca; no se duplica).
     Los demás homes, fichas y apps no cambian.
Despliega por partes y en orden (static resources, LWC, página, app): el deploy conjunto de metadata en cg2 falla a veces con UNKNOWN_EXCEPTION.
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


def deploy(org, tmp, paths, label):
    d = sh(f'sf project deploy start -o "{org}" --ignore-conflicts --json ' + ' '.join(f'-d "{p}"' for p in paths), tmp)
    res = d.get('result', {})
    ok = res.get('status') == 'Succeeded'
    fails = [x.get('problem') for x in (res.get('details', {}).get('componentFailures') or [])]
    print(('OK     ' if ok else 'FALLÓ  ') + label, '' if ok else (res.get('errorMessage') or fails))
    if not ok:
        raise SystemExit(2)


def js_str(s):
    return json.dumps(s, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', default='cg2')
    ap.add_argument('--name', required=True, help='nombre del prospecto = nombre de la app creada con cg_app.py')
    ap.add_argument('--alerts', required=True)
    ap.add_argument('--account', required=True, help='Id de la cuenta ancla (destino de los botones)')
    ap.add_argument('--src-home', default='RCG_IDO_Home_CG_Cloud_App_Home')
    ap.add_argument('--src-account', default='Account', help='FlexiPage de la ficha de Cuenta de la app de referencia')
    a = ap.parse_args()
    dev = re.sub(r'[^A-Za-z0-9]', '', a.name)
    lwc = f'aiAlerts{dev}'
    page = f'{dev}_Home'
    cfg = json.load(open(a.alerts, encoding='utf-8-sig'))
    alerts = cfg['alerts']
    tmp = tempfile.mkdtemp(prefix='cghome_')
    base = os.path.join(tmp, 'force-app', 'main', 'default')
    os.makedirs(base)
    open(os.path.join(tmp, 'sfdx-project.json'), 'w').write('{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"62.0"}')

    # 1) static resources + LWC
    sr = os.path.join(base, 'staticresources')
    os.makedirs(sr)
    imports, items = [], []
    for i, al in enumerate(alerts, 1):
        res = f'{dev[0].lower()}{dev[1:]}Alert{i}'
        shutil.copy(al['image'], os.path.join(sr, f'{res}.png'))
        open(os.path.join(sr, f'{res}.resource-meta.xml'), 'w', encoding='utf-8').write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<StaticResource xmlns="http://soap.sforce.com/2006/04/metadata">\n'
            '    <cacheControl>Public</cacheControl>\n    <contentType>image/png</contentType>\n</StaticResource>\n')
        imports.append(f"import IMG{i} from '@salesforce/resourceUrl/{res}';")
        items.append(f"        {{ id: 'a{i}', image: IMG{i}, label: {js_str(al['label'])}, message: {js_str(al['message'])}, hint: {js_str(al['hint'])}, "
                     f"button: {js_str(al['button'])}, action: {js_str(al['action'])} }}")
    d = os.path.join(base, 'lwc', lwc)
    os.makedirs(d)
    open(os.path.join(d, f'{lwc}.js'), 'w', encoding='utf-8').write(
        "import { LightningElement } from 'lwc';\nimport { NavigationMixin } from 'lightning/navigation';\n" + '\n'.join(imports) + f"""

const ACCOUNT_ID = '{a.account}';

/**
 * Tarjeta "{cfg.get('title', 'Inteligencia de Mercado')}" del home de la app {a.name}: alertas de retail execution con imagen de producto.
 * Contenido de demo fijo (como aialertstucapel de Tucapel); los botones navegan a la cuenta y a sus promociones reales.
 */
export default class {lwc[0].upper() + lwc[1:]} extends NavigationMixin(LightningElement) {{
    title = {js_str(cfg.get('title', 'Inteligencia de Mercado'))};
    dismissed = new Set();
    saved = new Set();
    alerts = [
{(','+chr(10)).join(items)}
    ];

    get visible() {{
        return this.alerts
            .filter((x) => !this.dismissed.has(x.id))
            .map((x, i, arr) => ({{ ...x, selected: this.saved.has(x.id), rowClass: i < arr.length - 1 ? 'row slds-border_bottom' : 'row' }}));
    }}

    handleAction(event) {{
        const id = event.currentTarget.dataset.id;
        const al = this.alerts.find((x) => x.id === id);
        this.saved = new Set(this.saved).add(id);
        if (al.action === 'promotions') {{
            this[NavigationMixin.Navigate]({{
                type: 'standard__recordRelationshipPage',
                attributes: {{ recordId: ACCOUNT_ID, objectApiName: 'Account', relationshipApiName: 'cgcloud__Promotions__r', actionName: 'view' }}
            }});
        }} else {{
            this[NavigationMixin.Navigate]({{
                type: 'standard__recordPage',
                attributes: {{ recordId: ACCOUNT_ID, objectApiName: 'Account', actionName: 'view' }}
            }});
        }}
    }}

    handleDismiss(event) {{
        this.dismissed = new Set(this.dismissed).add(event.currentTarget.dataset.id);
    }}
}}
""")
    open(os.path.join(d, f'{lwc}.html'), 'w', encoding='utf-8').write("""<template>
    <lightning-card title={title} variant="base">
        <div class="slds-card__body_inner">
            <template for:each={visible} for:item="al">
                <div key={al.id} class={al.rowClass}>
                    <div class="media">
                        <img class="thumb" src={al.image} alt={al.label} />
                        <div class="text">
                            <div class="label">{al.label}</div>
                            <div class="msg"><b>{al.message}</b></div>
                            <div class="hint">{al.hint}</div>
                            <div class="actions">
                                <lightning-button-stateful
                                    data-id={al.id}
                                    selected={al.selected}
                                    label-when-off={al.button}
                                    label-when-on="Guardado"
                                    label-when-hover="Quitar"
                                    icon-name-when-off="utility:add"
                                    icon-name-when-on="utility:check"
                                    icon-name-when-hover="action:remove"
                                    onclick={handleAction}
                                ></lightning-button-stateful>
                                <a href="javascript:void(0);" class="slds-m-left_small slds-text-link" data-id={al.id} onclick={handleDismiss}>Descartar</a>
                            </div>
                        </div>
                    </div>
                </div>
            </template>
            <template lwc:if={noAlerts}>
                <p class="slds-text-color_weak">No hay alertas por ahora.</p>
            </template>
        </div>
        <div slot="footer" class="footer">Ver más</div>
    </lightning-card>
</template>
""")
    open(os.path.join(d, f'{lwc}.css'), 'w', encoding='utf-8').write(""".row { padding: 0.75rem 0; }
.row:first-child { padding-top: 0; }
.media { display: flex; gap: 0.75rem; align-items: flex-start; }
.thumb { width: 4.5rem; height: auto; flex: 0 0 4.5rem; border-radius: 0.25rem; }
.text { min-width: 0; flex: 1; }
.label { font-size: 0.8125rem; color: var(--lwc-colorTextWeak, #444); margin-bottom: 0.125rem; }
.msg { font-size: 1rem; line-height: 1.35; }
.hint { font-size: 0.875rem; margin: 0.25rem 0 0.5rem; color: var(--lwc-colorTextWeak, #444); }
.actions { display: flex; align-items: center; flex-wrap: wrap; }
.footer { font-size: 0.9125rem; }
""")
    js = open(os.path.join(d, f'{lwc}.js'), encoding='utf-8').read()
    js = js.replace("    get visible() {", "    get noAlerts() {\n        return this.visible.length === 0;\n    }\n\n    get visible() {", 1)
    open(os.path.join(d, f'{lwc}.js'), 'w', encoding='utf-8').write(js)
    open(os.path.join(d, f'{lwc}.js-meta.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<LightningComponentBundle xmlns="http://soap.sforce.com/2006/04/metadata">\n    <apiVersion>62.0</apiVersion>\n'
        f'    <isExposed>true</isExposed>\n    <masterLabel>Inteligencia de Mercado - {a.name}</masterLabel>\n    <targets>\n'
        '        <target>lightning__HomePage</target>\n        <target>lightning__AppPage</target>\n        <target>lightning__RecordPage</target>\n    </targets>\n</LightningComponentBundle>\n')

    # 1b) LWC de la ficha de Cuenta: "Alertas Inteligentes - <Prospecto>". Autocontenido y en español (no usa smartAlertList, que es compartido
    #     con otras demos y está en inglés): "Ver más" despliega el detalle de la alerta con una acción sugerida que navega a la cuenta o a sus promociones.
    lwc2 = f'alertasInteligentes{dev}'
    d2 = os.path.join(base, 'lwc', lwc2)
    os.makedirs(d2)
    NL = '\n'
    alert_items = [f"        {{ id: 'a{i}', image: IMG{i}, imageAlt: {js_str(al['label'])}, label: {js_str(al['label'])}, message: {js_str(al['message'])}, "
                   f"detail: {js_str(al.get('detail') or al['hint'])}, button: {js_str(al['button'])}, action: {js_str(al['action'])} }}" for i, al in enumerate(alerts, 1)]
    open(os.path.join(d2, f'{lwc2}.js'), 'w', encoding='utf-8').write(
        "import { LightningElement } from 'lwc';" + NL + "import { NavigationMixin } from 'lightning/navigation';" + NL + NL.join(imports) + f"""

const ACCOUNT_ID = '{a.account}';

/**
 * Alertas inteligentes de la ficha de Cuenta de la app {a.name}. Contenido de demo fijo (como alertasInteligentesTucapel).
 * "Ver más" despliega el detalle con la acción sugerida; el botón de la acción navega a la cuenta o a sus promociones reales.
 */
export default class {lwc2[0].upper() + lwc2[1:]} extends NavigationMixin(LightningElement) {{
    title = 'Alertas inteligentes';
    dismissed = new Set();
    expanded = new Set();
    alerts = [
{(',' + NL).join(alert_items)}
    ];

    get visibleAlerts() {{
        return this.alerts
            .filter((x) => !this.dismissed.has(x.id))
            .map((x) => {{
                const open = this.expanded.has(x.id);
                return {{ ...x, open, moreLabel: open ? 'Ver menos' : 'Ver más' }};
            }});
    }}

    get hasAlerts() {{
        return this.visibleAlerts.length > 0;
    }}

    handleMore(event) {{
        const id = event.currentTarget.dataset.id;
        const next = new Set(this.expanded);
        if (next.has(id)) {{
            next.delete(id);
        }} else {{
            next.add(id);
        }}
        this.expanded = next;
    }}

    handleDismiss(event) {{
        this.dismissed = new Set(this.dismissed).add(event.currentTarget.dataset.id);
    }}

    handleAction(event) {{
        const al = this.alerts.find((x) => x.id === event.currentTarget.dataset.id);
        if (al.action === 'promotions') {{
            this[NavigationMixin.Navigate]({{
                type: 'standard__recordRelationshipPage',
                attributes: {{ recordId: ACCOUNT_ID, objectApiName: 'Account', relationshipApiName: 'cgcloud__Promotions__r', actionName: 'view' }}
            }});
        }} else {{
            this[NavigationMixin.Navigate]({{
                type: 'standard__recordPage',
                attributes: {{ recordId: ACCOUNT_ID, objectApiName: 'Account', actionName: 'view' }}
            }});
        }}
    }}
}}
""")
    open(os.path.join(d2, f'{lwc2}.html'), 'w', encoding='utf-8').write("""<template>
    <section class="alert-panel" aria-label={title}>
        <header class="alert-panel__header">
            <lightning-icon icon-name="utility:einstein" size="x-small"></lightning-icon>
            <h2 class="alert-panel__title">{title}</h2>
        </header>
        <div class="alert-panel__body">
            <template lwc:if={hasAlerts}>
                <template for:each={visibleAlerts} for:item="al">
                    <article key={al.id} class="alert-card">
                        <div class="alert-card__row">
                            <img src={al.image} alt={al.imageAlt} class="alert-card__image" />
                            <div class="alert-card__content">
                                <p class="alert-card__message">{al.message}</p>
                                <div class="alert-card__actions">
                                    <button type="button" class="alert-card__more" data-id={al.id} onclick={handleMore}>{al.moreLabel}</button>
                                    <button type="button" class="alert-card__dismiss" data-id={al.id} onclick={handleDismiss}>Descartar</button>
                                </div>
                            </div>
                        </div>
                        <template lwc:if={al.open}>
                            <div class="alert-card__detail">
                                <p class="alert-card__detail-label">{al.label}</p>
                                <p class="alert-card__detail-text">{al.detail}</p>
                                <lightning-button variant="brand" size="small" label={al.button} data-id={al.id} onclick={handleAction}></lightning-button>
                            </div>
                        </template>
                    </article>
                </template>
            </template>
            <template lwc:else>
                <p class="alert-panel__empty">No hay alertas inteligentes por ahora.</p>
            </template>
        </div>
    </section>
</template>
""")
    open(os.path.join(d2, f'{lwc2}.css'), 'w', encoding='utf-8').write(""".alert-panel { display: flex; flex-direction: column; gap: var(--lwc-spacingSmall); }
.alert-panel__header { display: flex; align-items: center; gap: var(--lwc-spacingXSmall); padding: var(--lwc-spacingSmall) var(--lwc-spacingMedium);
    background-color: var(--lwc-colorBackgroundHighlight); border-radius: var(--lwc-borderRadiusMedium) var(--lwc-borderRadiusMedium) 0 0; }
.alert-panel__title { margin: 0; font-size: 1rem; font-weight: 700; color: var(--lwc-colorTextDefault); }
.alert-panel__body { display: flex; flex-direction: column; gap: var(--lwc-spacingMedium); padding: 0 var(--lwc-spacingMedium) var(--lwc-spacingMedium); }
.alert-panel__empty { color: var(--lwc-colorTextWeak); font-style: italic; }
.alert-card { display: flex; flex-direction: column; gap: var(--lwc-spacingSmall); padding: var(--lwc-spacingMedium); border: 1px solid var(--lwc-colorBorder);
    border-radius: var(--lwc-borderRadiusMedium); background-color: var(--lwc-colorBackground); }
.alert-card__row { display: flex; gap: var(--lwc-spacingMedium); }
.alert-card__image { width: 5.5rem; height: 5.5rem; object-fit: contain; flex-shrink: 0; border-radius: var(--lwc-borderRadiusSmall); background-color: var(--lwc-colorBackgroundAlt); }
.alert-card__content { display: flex; flex-direction: column; justify-content: space-between; gap: var(--lwc-spacingSmall); min-width: 0; }
.alert-card__message { margin: 0; color: var(--lwc-colorTextDefault); font-size: 0.8125rem; line-height: 1.4; }
.alert-card__actions { display: flex; align-items: center; gap: var(--lwc-spacingMedium); }
.alert-card__more { appearance: none; cursor: pointer; padding: var(--lwc-spacingXxSmall) var(--lwc-spacingMedium); border-radius: var(--lwc-borderRadiusMedium);
    border: 1px solid var(--lwc-colorBorderBrand); background-color: var(--lwc-colorBackground); color: var(--lwc-colorBrand); font-weight: 700; font-size: 0.8125rem; }
.alert-card__more:hover { background-color: var(--lwc-colorBackgroundHighlight); }
.alert-card__dismiss { appearance: none; cursor: pointer; padding: 0; border: none; background: transparent; color: var(--lwc-colorBrand); font-size: 0.8125rem; text-decoration: underline; }
.alert-card__detail { display: flex; flex-direction: column; gap: var(--lwc-spacingXSmall); align-items: flex-start; padding: var(--lwc-spacingSmall) var(--lwc-spacingMedium);
    border-left: 3px solid var(--lwc-colorBorderBrand); background-color: var(--lwc-colorBackgroundAlt); border-radius: var(--lwc-borderRadiusSmall); }
.alert-card__detail-label { margin: 0; font-size: 0.75rem; font-weight: 700; text-transform: uppercase; color: var(--lwc-colorTextWeak); }
.alert-card__detail-text { margin: 0; font-size: 0.8125rem; line-height: 1.45; color: var(--lwc-colorTextDefault); }
""")
    open(os.path.join(d2, f'{lwc2}.js-meta.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>' + NL + '<LightningComponentBundle xmlns="http://soap.sforce.com/2006/04/metadata">' + NL +
        '    <apiVersion>62.0</apiVersion>' + NL + '    <isExposed>true</isExposed>' + NL + f'    <masterLabel>Alertas Inteligentes - {a.name}</masterLabel>' + NL +
        '    <targets>' + NL + '        <target>lightning__RecordPage</target>' + NL + '        <target>lightning__AppPage</target>' + NL +
        '        <target>lightning__HomePage</target>' + NL + '    </targets>' + NL + '</LightningComponentBundle>' + NL)

    # 2) home duplicado
    j = sh(f'sf project retrieve start -o "{a.org}" -m "FlexiPage:{a.src_home}" -m "FlexiPage:{a.src_account}" -m "CustomApplication:{dev}" --json', tmp)
    fx = os.path.join(base, 'flexipages', f'{a.src_home}.flexipage-meta.xml')
    x = open(fx, encoding='utf-8').read()
    n = len(re.findall(r'<componentName>aialertstucapel</componentName>', x))
    if n != 1:
        raise SystemExit(f'El home origen no tiene el componente aialertstucapel (encontrado {n}): revisar --src-home')
    x = x.replace('<componentName>aialertstucapel</componentName>', f'<componentName>c:{lwc}</componentName>')
    x = x.replace('<identifier>c_aialertstucapel</identifier>', f'<identifier>c_{lwc}</identifier>')
    x = re.sub(r'<masterLabel>.*?</masterLabel>', f'<masterLabel>{a.name} Home</masterLabel>', x, count=1)
    open(os.path.join(base, 'flexipages', f'{page}.flexipage-meta.xml'), 'w', encoding='utf-8', newline='\n').write(x)
    os.remove(fx)

    # 2b) ficha de Cuenta duplicada
    fx2 = os.path.join(base, 'flexipages', f'{a.src_account}.flexipage-meta.xml')
    y = open(fx2, encoding='utf-8').read()
    n2 = len(re.findall(r'<componentName>alertasInteligentesTucapel</componentName>', y))
    if n2 != 1:
        raise SystemExit(f'La ficha de cuenta origen no tiene alertasInteligentesTucapel (encontrado {n2}): revisar --src-account')
    y = y.replace('<componentName>alertasInteligentesTucapel</componentName>', f'<componentName>c:{lwc2}</componentName>')
    y = y.replace('<identifier>c_alertasInteligentesTucapel</identifier>', f'<identifier>c_{lwc2}</identifier>')
    y = re.sub(r'<masterLabel>.*?</masterLabel>', f'<masterLabel>{a.name} Account</masterLabel>', y, count=1)
    page2 = f'{dev}_Account'
    open(os.path.join(base, 'flexipages', f'{page2}.flexipage-meta.xml'), 'w', encoding='utf-8', newline=chr(10)).write(y)
    os.remove(fx2)

    # 3) la app apunta al home nuevo y a la ficha de cuenta nueva
    fa = os.path.join(base, 'applications', f'{dev}.app-meta.xml')
    if not os.path.exists(fa):
        raise SystemExit(f'No existe la app {dev}: correr antes cg_app.py')
    ax = open(fa, encoding='utf-8').read()
    ax, k = re.subn(r'(<actionName>Tab</actionName>\s*<content>)[^<]*(</content>)', rf'\g<1>{page}\g<2>', ax)
    if k != 1:
        raise SystemExit('La app no tiene override de la pestaña Inicio')

    seen = []

    def _acc(m):
        blk = m.group(0)
        if '<actionName>View</actionName>' in blk and '<pageOrSobjectType>Account</pageOrSobjectType>' in blk:
            seen.append(1)
            return re.sub(r'(<content>)[^<]*(</content>)', lambda mm: mm.group(1) + page2 + mm.group(2), blk)
        return blk
    ax2 = re.sub(r'<actionOverrides>.*?</actionOverrides>', _acc, ax, flags=re.S)
    if not seen:
        raise SystemExit('La app no tiene override de la ficha de Cuenta (View/Account)')

    # la ficha de Cotización de la app es SDO_Sales_Quote_Default (donde vive el botón de PDF con marca de la Fase 5b)
    quote_ov = ('    <actionOverrides>\n        <actionName>View</actionName>\n        <content>SDO_Sales_Quote_Default</content>\n'
                '        <formFactor>Large</formFactor>\n        <skipRecordTypeSelect>false</skipRecordTypeSelect>\n'
                '        <type>Flexipage</type>\n        <pageOrSobjectType>Quote</pageOrSobjectType>\n    </actionOverrides>\n')
    qseen = []

    def _quote(m):
        blk = m.group(0)
        if '<actionName>View</actionName>' in blk and '<pageOrSobjectType>Quote</pageOrSobjectType>' in blk:
            qseen.append(1)
            return re.sub(r'(<content>)[^<]*(</content>)', r'\g<1>SDO_Sales_Quote_Default\g<2>', blk)
        return blk
    ax2 = re.sub(r'<actionOverrides>.*?</actionOverrides>', _quote, ax2, flags=re.S)
    if not qseen:
        last = list(re.finditer(r'</actionOverrides>\n', ax2))[-1]
        ax2 = ax2[:last.end()] + quote_ov + ax2[last.end():]
    open(fa, 'w', encoding='utf-8', newline='\n').write(ax2)

    rel = lambda *p: os.path.join('force-app', 'main', 'default', *p)
    deploy(a.org, tmp, [rel('staticresources', f) for f in os.listdir(sr)], 'static resources')
    deploy(a.org, tmp, [rel('lwc', lwc)], f'LWC {lwc}')
    deploy(a.org, tmp, [rel('lwc', lwc2)], f'LWC {lwc2}')
    deploy(a.org, tmp, [rel('flexipages', f'{page}.flexipage-meta.xml')], f'página {page}')
    deploy(a.org, tmp, [rel('flexipages', f'{page2}.flexipage-meta.xml')], f'página {page2}')
    deploy(a.org, tmp, [rel('applications', f'{dev}.app-meta.xml')], f'app {dev} → {page} y {page2}')
    o = Org(a.org)
    app = o.q(f"SELECT Id FROM CustomApplication WHERE DeveloperName='{dev}'", tooling=True)[0]['Id']
    pg = o.q(f"SELECT Id FROM FlexiPage WHERE DeveloperName='{page}'", tooling=True)[0]['Id']
    print(f'Abrir la app: {o.light}/lightning/app/c__{dev}')
    pg2 = o.q(f"SELECT Id FROM FlexiPage WHERE DeveloperName='{page2}'", tooling=True)[0]['Id']
    print(f'Page Builder de la ficha de Cuenta: {o.inst}/visualEditor/appBuilder.app?pageId={pg2}')
    print(f'Page Builder del home: {o.inst}/visualEditor/appBuilder.app?pageId={pg}')
    print(f'App Builder (logo): {o.inst}/visualEditor/appBuilder.app?id={app}')
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
