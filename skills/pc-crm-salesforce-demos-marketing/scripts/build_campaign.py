"""Build the whole SDO Marketing demo chain in one run:
Campaign -> CMS Email (Archetype F/E) -> CMS WhatsApp (Quick Reply) -> linear Flow -> FlowRecord link
-> (optional) Data Cloud segment -> closing markdown block.

Usage (run from any shell; python handles auth via the sf CLI, no PowerShell quoting issues):
  python build_campaign.py --org demos2026 --spec campaign.json [--folder-id 9Pu...] [--reuse] [--dry-run]

The spec only carries the creative part (see example_spec.json). Everything mechanical
(record type, CMS space, contentId format, BusinessUnit, Flow JSON, FlowRecord PATCH, links) is here.

Re-runnable: progress is saved to <spec>.state.json after every step, so if a step fails you fix the
cause and run the same command again — finished steps are skipped (CMS content can't be edited or
deleted by API, so never re-creating it on retry avoids orphaned duplicates).
"""
import argparse, html, json, os, re, subprocess, sys, time, uuid

for _st in (sys.stdout, sys.stderr):                           # Windows consoles default to cp1252; copy and links are UTF-8
    _st.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
SEG_DIR = os.path.join(HERE, '..', '..', 'pc-crm-salesforce-demos-segmentos', 'scripts')
CATALOG = os.path.join(HERE, '..', 'references', 'segment-catalog.md')
sys.path.insert(0, SEG_DIR)
from sfdc import Org, log  # noqa: E402

CACHE = os.path.join(HERE, 'org_cache.json')
FONTS = {'corporate': "Arial, Helvetica, sans-serif",
         'modern': "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif"}
DATA_PROVIDER = [{'attributes': {'objectApiName': 'UnifiedIndividual__dlm'},
                  'definition': 'sfdc_cms__unifiedIndividualDataProvider', 'sfdcExpressionKey': '$unifiedIndividual'}]
BG = {'repeat': 'no-repeat', 'position': 'center center', 'size': 'cover'}


def fail(step, detail):
    log(f'\n[FALLO en {step}] {json.dumps(detail, ensure_ascii=False)[:1500]}')
    sys.exit(1)


def ok_or_fail(step, r):
    if isinstance(r, list) or (isinstance(r, dict) and r.get('success') is False):
        fail(step, r)
    return r


def tint(hex_color, white_ratio):
    h = hex_color.lstrip('#')
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return '#' + ''.join(f'{round(c + (255 - c) * white_ratio):02x}' for c in rgb)


def shade(hex_color, black_ratio):
    h = hex_color.lstrip('#')
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return '#' + ''.join(f'{round(c * (1 - black_ratio)):02x}' for c in rgb)


def luminance(hex_color):
    h = hex_color.lstrip('#')
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    ch = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


# ---------------- org constants (cached per instance) ----------------
def org_constants(o):
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    c = cache.get(o.instance, {})
    if not c.get('space_id'):
        spaces = o.query("SELECT Id, Name, ApiName FROM ManagedContentSpace")
        sp = next((s for s in spaces if s['ApiName'] == 'Default_Content_Workspace'), None) or \
            next((s for s in spaces if s['Name'] == 'Content Workspace for Marketing Cloud'), None)
        if not sp:
            fail('constantes', 'No hay workspace "Content Workspace for Marketing Cloud" en la org')
        d = ok_or_fail('constantes', o.call('GET', f"/connect/cms/spaces/{sp['Id']}"))
        api, typ = d['fullyQualifiedName'].split('--')          # "Default_Content_Workspace--marketing"
        c.update(space_id=sp['Id'], content_prefix=f'{typ}--{api}')
    if not c.get('record_type_id'):
        rt = o.query("SELECT Id FROM RecordType WHERE SobjectType='Campaign' AND DeveloperName='SDO_Marketing_ChildCampaign'")
        c['record_type_id'] = rt[0]['Id'] if rt else None
    if 'business_unit_id' not in c:
        try:
            bu = o.query("SELECT BusinessUnitId, COUNT(Id) n FROM Campaign WHERE BusinessUnitId != null "
                         "GROUP BY BusinessUnitId ORDER BY COUNT(Id) DESC LIMIT 1")
            c['business_unit_id'] = bu[0]['BusinessUnitId'] if bu else None
        except RuntimeError:                                       # field absent in single-BU orgs
            c['business_unit_id'] = None
    cache[o.instance] = c
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    return c


# ---------------- payload builders ----------------
def render_email_html(spec):
    e = spec['email']
    accent = e['accent']
    tmpl = e.get('template', 'f').lower()                      # f = bold marketing (default), e = clean light
    tpl = open(os.path.join(HERE, f'email_archetype_{tmpl}.html'), encoding='utf-8').read()
    font = FONTS.get(e.get('font', 'corporate'), e.get('font'))
    light = luminance(accent) > 0.45                            # light brand colors (yellow...) get dark text on the hero
    on_accent = '#111111' if light else '#ffffff'
    rows = []
    n = len(e['items'])
    for i, (t, s) in enumerate(e['items']):
        if tmpl == 'f':
            rows.append(
                f'<tr><td style="padding:0 0 {0 if i == n - 1 else 12}px;"><table width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="background-color:#ffffff; border-radius:14px; border:1px solid #e3e6ec;"><tbody><tr>'
                f'<td width="48" style="padding:16px 0 16px 16px; vertical-align:middle;"><table cellpadding="0" cellspacing="0" border="0"><tbody><tr><td align="center" bgcolor="{accent}" width="38" height="38" style="width:38px; height:38px; border-radius:50%; background-color:{accent};">'
                f'<p style="font-family:{font}; font-size:17px; font-weight:900; color:{on_accent}; margin:0; line-height:38px; text-align:center;">{i + 1}</p></td></tr></tbody></table></td>'
                f'<td style="padding:16px 18px 16px 14px; vertical-align:middle;"><p style="font-family:{font}; font-size:17px; font-weight:800; color:#111111; margin:0;">{t}</p>'
                f'<p style="font-family:{font}; font-size:14px; line-height:20px; color:#5a5f70; margin:4px 0 0;">{s}</p></td></tr></tbody></table></td></tr>')
            continue
        border = '' if i == len(e['items']) - 1 else ' border-bottom:1px solid #f0f0f0;'
        rows.append(
            f'<tr><td style="padding:14px 0;{border}"><table width="100%" cellpadding="0" cellspacing="0" border="0"><tbody><tr>'
            f'<td width="8" style="vertical-align:top; padding-right:14px; padding-top:4px;"><span style="display:inline-block; width:8px; height:8px; border-radius:50%; background-color:{accent};"></span></td>'
            f'<td style="vertical-align:middle;"><p style="font-family:{font}; font-size:16px; font-weight:700; color:#111111; margin:0;">{t}</p>'
            f'<p style="font-family:{font}; font-size:13px; color:#4a4a4a; margin:4px 0 0;">{s}</p></td></tr></tbody></table></td></tr>')
    vals = dict(e, account=spec['account'], persona_name=spec['persona_name'], subject=html.escape(e['subject']),
                FONT=font, ACCENT=accent, TINT_LIGHT=e.get('tint_light') or tint(accent, 0.95),
                TINT=e.get('tint') or tint(accent, 0.86), ITEM_ROWS=''.join(rows),
                DARK=shade(accent, 0.12 if light else 0.42), ON_ACCENT=on_accent,
                MARK_BG='#111111' if light else '#ffffff', MARK_FG=accent if light else (e.get('accent_text') or accent),
                BTN_INV_BG='#111111' if light else '#ffffff', BTN_INV_FG='#ffffff' if light else (e.get('accent_text') or accent),
                HERO_IMAGE=(f'<tr><td style="padding:0;"><img src="{e["hero_image_url"]}" alt="" width="600" style="display:block; width:100%; max-width:600px; height:auto; border:0;" /></td></tr>') if e.get('hero_image_url') else '',
                ACCENT_TEXT=e.get('accent_text') or accent,      # dark text color for light accents (e.g. yellow brands)
                HEADER_PAD='24px 30px 16px' if e.get('logo_url') else '40px 30px 20px',
                LOGO_BLOCK=(f'<img src="{e["logo_url"]}" alt="{html.escape(spec["account"])}" width="{e.get("logo_width", 240)}" '
                            f'style="display:block; width:{e.get("logo_width", 240)}px; max-width:100%; height:auto; border:0; margin:0 auto;" /><!--') if e.get('logo_url') else '',
                LOGO_BLOCK_END='-->' if e.get('logo_url') else '',
                UNSUB=e.get('unsubscribe_text') or '¿No querés recibir más comunicaciones?')
    out = re.sub(r'\{\{(\w+)\}\}', lambda m: str(vals[m.group(1)]) if m.group(1) in vals else m.group(0), tpl)
    left = re.findall(r'\{\{\w+\}\}', out)
    if left:
        fail('email', f'faltan campos en spec.email: {sorted(set(left))}')
    return out


def email_body(spec, folder, raw_html):
    e = spec['email']
    attrs = {'lightning:borderRadius': '{!$brand.borderRadius.square}', 'lightning:borderWidth': '{!$brand.borderWeight.none}',
             'lightning:colorScheme': '{!$brand.colorScheme}', 'lightning:margin': '{!$brand.spacing.none}',
             'lightning:padding': '{!$brand.spacing.xSmall}', 'lightning:backgroundImage': BG}
    html_block = {'definition': 'lightning/html', 'id': str(uuid.uuid4()), 'type': 'block', 'attributes': {
        'lightning:borderRadius': '{!$brand.borderRadius.square}', 'lightning:borderWidth': '{!$brand.borderWeight.none}',
        'lightning:colorGroup': {'backgroundColor': '{!$brand.colorScheme.root}', 'borderColor': '{!$brand.colorScheme.neutral}',
                                 'linkColor': '{!$brand.colorScheme.primaryAccent}', 'textColor': '{!$brand.colorScheme.contrast}'},
        'lightning:margin': '{!$brand.spacing.none}', 'lightning:padding': '{!$brand.spacing.none}', 'rawHtml': raw_html}}
    column = {'definition': 'lightning/column', 'id': str(uuid.uuid4()), 'type': 'block',
              'attributes': dict(attrs, columnWidth=12, **{'lightning:verticalAlignment': 'top'}), 'children': [html_block]}
    section = {'definition': 'lightning/section', 'id': str(uuid.uuid4()), 'type': 'block',
               'attributes': dict(attrs, stackOnMobile=True), 'children': [column]}
    return {'contentSpaceOrFolderId': folder, 'title': e['title'], 'contentType': 'sfdc_cms__email', 'contentBody': {
        'backgroundColor': '#ffffff', 'lightning:brandSource': {'defaultBrandOption': 'sfdcBrand'},
        'lightning:colorScheme': '{!$brand.colorScheme}', 'lightning:dataProviders': DATA_PROVIDER,
        'lightning:padding': '{!$brand.spacing.none}', 'messagePurpose': 'promotional',
        'sfdc_cms:block': {'definition': 'sfdc_cms/rootContentBlock', 'id': str(uuid.uuid4()), 'type': 'block', 'children': [section]},
        'sfdc_cms:title': e['title'], 'subjectLine': e['subject'], 'lightning:expressions': [],
        'lightning:backgroundImage': BG, 'sfdc_cms:attachments': [], 'sfdc_cms:variants': []}}


def whatsapp_body(spec, folder):
    w = spec['whatsapp']
    if w.get('button'):
        buttons = [{'definition': 'sfdc_cms/waSessionInteractiveButton', 'type': 'block', 'id': str(uuid.uuid4()),
                    'attributes': {'id': b, 'title': b, 'type': 'reply'}}
                   for b in ([w['button']] if isinstance(w['button'], str) else w['button'])]
        block = {'definition': 'sfdc_cms__whatsappMessageTypeQuickReply', 'type': 'block', 'id': str(uuid.uuid4()),
                 'attributes': {'sfdc_cms:whatsappMessageBody': w['body'], 'type': 'QuickReply', 'actions': {
                     'definition': 'sfdc_cms/waSessionInteractiveActions', 'id': str(uuid.uuid4()),
                     'attributes': {'actionType': 'button', 'type': 'block', 'buttons': buttons}}}}
        mtype = 'QuickReply'
    else:
        block = {'definition': 'sfdc_cms__whatsappMessageTypeText', 'type': 'block', 'id': str(uuid.uuid4()),
                 'attributes': {'sfdc_cms:whatsappMessageBody': w['body'], 'type': 'Text'}}
        mtype = 'Text'
    return {'contentSpaceOrFolderId': folder, 'title': w['title'], 'contentType': 'sfdc_cms__whatsappSession',
            'contentBody': {'contentBlock': block, 'lightning:dataProviders': DATA_PROVIDER, 'messageType': mtype,
                            'sfdc_cms:title': w['title'], 'lightning:expressions': []}}


def flow_body(full_name, label, email_title, email_cid, wa_cid):
    return {'FullName': full_name, 'Metadata': {
        'processType': 'AutoLaunchedFlow', 'status': 'Draft', 'apiVersion': 67, 'label': label,
        'interviewLabel': label + ' {!$Flow.CurrentDateTime}', 'environments': ['Default'], 'dataSpace': 'default',
        'processMetadataValues': [{'name': n, 'value': {'stringValue': v}} for n, v in
                                  (('BuilderType', 'LightningFlowBuilder'), ('CanvasMode', 'AUTO_LAYOUT_CANVAS'),
                                   ('OriginBuilderType', 'LightningFlowBuilder'))],
        'start': {'triggerType': 'Segment', 'locationX': 0, 'locationY': 0,
                  'connector': {'targetReference': 'Send_Email_Message_Action'}},
        'actionCalls': [
            {'name': 'Send_Email_Message_Action', 'label': email_title[:80], 'actionName': 'sendEmailMessage',
             'actionType': 'sendEmailMessage', 'locationX': 0, 'locationY': 0, 'flowTransactionModel': 'CurrentTransaction',
             'connector': {'targetReference': 'Wait_After_Email'},
             'inputParameters': [{'name': 'clickTracking', 'value': {'booleanValue': True}},
                                 {'name': 'openTracking', 'value': {'booleanValue': True}},
                                 {'name': 'contentId', 'value': {'stringValue': email_cid}}]},
            {'name': 'Send_Whatsapp_Message_Action', 'label': 'Send Whatsapp Message Action', 'actionName': 'sendWhatsAppMessage',
             'actionType': 'sendWhatsAppMessage', 'locationX': 0, 'locationY': 0, 'flowTransactionModel': 'CurrentTransaction',
             'inputParameters': [{'name': 'contentId', 'value': {'stringValue': wa_cid}}]}],
        'waits': [{'name': 'Wait_After_Email', 'label': 'Wait 1 Day', 'locationX': 0, 'locationY': 0,
                   'elementSubtype': 'WaitDuration', 'defaultConnectorLabel': 'Default Path',
                   'waitEvents': [{'label': 'el_0', 'conditionLogic': 'and', 'offset': 1, 'offsetUnit': 'Days',
                                   'connector': {'targetReference': 'Send_Whatsapp_Message_Action'}}]}]}}


# ---------------- spec validation ----------------
EMAIL_REQ = ['title', 'subject', 'accent', 'brand_part1', 'brand_part2', 'eyebrow', 'headline1', 'headline2_prefix',
             'headline2_highlight', 'hero', 'persona_line', 'badge', 'stat_label', 'stat_value', 'stat_sublabel',
             'cta_url', 'cta', 'items_title', 'items_subtitle', 'items', 'cmp_title', 'cmp_neg_label', 'cmp_neg',
             'cmp_pos_label', 'cmp_pos', 'cta2', 'alt_contact', 'domain', 'why']
SEG_OPS = {'equal', 'not equal', 'contains', 'in', 'greater than', 'greater than or equal', 'less than or equal',
           'has value', 'no value', 'before', 'after', 'in the next number of days', 'between'}


def validate_spec(spec):
    """Fail fast (before any org write) on errors; log warnings for things that are legal but risky."""
    errs, warns = [], []
    for k in ('account', 'campaign', 'persona_name', 'email', 'whatsapp'):
        if not spec.get(k):
            errs.append(f'falta "{k}"')
    e, w = spec.get('email') or {}, spec.get('whatsapp') or {}
    errs += [f'email.{k} vacío o ausente' for k in EMAIL_REQ if not e.get(k)]
    if e.get('accent') and not re.fullmatch(r'#[0-9a-fA-F]{6}', e['accent']):
        errs.append(f'email.accent "{e["accent"]}" no es un hex #RRGGBB')
    if e.get('template', 'f').lower() not in ('e', 'f'):
        errs.append('email.template debe ser "e" o "f"')
    items = e.get('items') or []
    if items and not (2 <= len(items) <= 4 and all(isinstance(i, list) and len(i) == 2 for i in items)):
        errs.append('email.items: 2 a 4 pares [título, subtítulo]')
    if '{!' in json.dumps([e, w], ensure_ascii=False):
        errs.append('hay un merge tag {!...} en el copy (sin validar en la org): usá el nombre literal de la persona')
    if len(e.get('subject', '')) > 80:
        warns.append(f'subject de {len(e["subject"])} caracteres (>80 se corta en el inbox)')
    if len(e.get('hero', '')) > 110:
        warns.append('hero >110 caracteres: el preheader se corta')
    if e.get('cta_url') and not e['cta_url'].startswith('http'):
        errs.append('email.cta_url debe empezar con http(s)://')
    if not w.get('body'):
        errs.append('whatsapp.body vacío o ausente')
    if not w.get('title'):
        errs.append('whatsapp.title ausente')
    if len(w.get('body', '')) > 1024:
        errs.append(f'whatsapp.body de {len(w["body"])} caracteres (máx 1024)')
    for b in ([w['button']] if isinstance(w.get('button'), str) else (w.get('button') or [])):
        if len(b) > 20:
            errs.append(f'botón de WhatsApp "{b}" supera 20 caracteres ({len(b)})')
    seg = spec.get('segment')
    if seg:
        if not seg.get('name') or not seg.get('filters'):
            errs.append('segment necesita name y filters')
        for f in seg.get('filters', []):
            if 'field' not in f or ('value' not in f and f.get('op') not in ('has value', 'no value')):
                errs.append(f'filtro de segmento incompleto: {f}')
            if f.get('op') not in SEG_OPS:
                errs.append(f'operador de segmento no verificado: "{f.get("op")}"')
    cl = spec.get('closing') or {}
    for k in ('story', 'prompt_campaign_builder', 'prompt_segment'):
        if not cl.get(k):
            warns.append(f'closing.{k} ausente: el bloque final saldrá con un placeholder')
    for m in warns:
        log('[aviso]', m)
    if errs:
        fail('validación del spec', errs)


def ensure_segment(spec, o, a, st, save):
    seg = spec.get('segment')
    if not seg or st.get('segment'):
        return
    seg_path = os.path.splitext(a.spec)[0] + '.segment.json'
    json.dump({k: seg[k] for k in ('name', 'description', 'operator', 'filters') if k in seg},
              open(seg_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, os.path.join(SEG_DIR, 'create_segment.py'), '--org', a.org, '--spec', seg_path],
                       capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    out = (r.stdout or '') + (r.stderr or '')
    last = next((l for l in reversed(out.strip().splitlines()) if l.startswith('{')), None)
    if r.returncode != 0 or not last:
        fail('segmento', out[-1200:] + '\n(la campaña ya está creada: corregí el bloque "segment" del spec y re-ejecutá el mismo comando)')
    res = json.loads(last)
    st['segment'] = res
    save()
    log('segment', res['id'], res.get('status'), res.get('members'))
    if res.get('status') == 'ERROR':
        log('[aviso] el segmento quedó en ERROR; los nombres son únicos: creá otro con un name distinto y borrá "segment" del state')
    row = (f"| {time.strftime('%Y-%m-%d')} | [{res['name']}]({res['url']}) | {res.get('members')} | {res.get('status')} | "
           f"{', '.join(f['field'] for f in seg['filters'])} ({spec['account']}, {seg.get('catalog_note', spec['campaign'])}) |\n")
    try:
        txt = open(CATALOG, encoding='utf-8').read()
        open(CATALOG, 'w', encoding='utf-8').write(txt + ('' if txt.endswith('\n') else '\n') + row)
    except OSError as ex:
        log('[aviso] no pude agregar la fila al catálogo:', ex)


def closing_markdown(spec, st, c, links):
    """The fixed final-output block (real markdown headers, no fence). Missing pieces become explicit placeholders."""
    cl = spec.get('closing') or {}
    ph = lambda k: cl.get(k) or f'[PENDIENTE: {k}]'
    seg = st.get('segment')
    out = ['# Data Cloud']
    for title, key in (('Data stream', 'data_stream'), ('Data model', 'data_model'), ('Identity resolution', 'identity_resolution')):
        if links.get(key):
            out += [f'## {title}', links[key], '']
    out += ['# Historia de la Campaña', ph('story'), '', '# Marketing', '## prompt campaing builder', links['home'],
            ph('prompt_campaign_builder'), '',
            f"## Campaña de marketing: {spec['campaign']}", links['campaign'], '',
            f"## {spec['email']['title']}", links['email'], '',
            f"## {spec['whatsapp']['title']}", links['whatsapp'], '']
    if links.get('flow'):
        out += [f"## Flow: {spec['campaign']} Flow", links['flow'], '']
    for n in (1, 2):
        if links.get(f'advanced_flow_{n}'):
            out += [f'## Flujo avanzado {n}', links[f'advanced_flow_{n}'], '']
    out += ['## prompt segmento → data space:default y en el otro account', ph('prompt_segment'), links['segment_home'], '',
            '## Segmento', seg['url'] if seg else '[PENDIENTE: el spec no tiene bloque "segment"]', '',
            '## Analytics → Marketing Executive Dashboard', links['analytics'], '']
    if c.get('executive_panel_url'):
        out += ['## Panel ejecutivo de marketing 2.0', c['executive_panel_url']]
    return '\n'.join(out).rstrip() + '\n'


# ---------------- main ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--spec', required=True)
    ap.add_argument('--folder-id', help='CMS folder Id (9Pu...) — default: workspace root')
    ap.add_argument('--reuse', action='store_true', help='reuse an existing Campaign with the same Name')
    ap.add_argument('--no-flow', action='store_true', help='only Campaign + Email + WhatsApp, skip Flow/FlowRecord')
    ap.add_argument('--mini', action='store_true', help='Campaign + Email + WhatsApp + Flow; no segment, output = just those 4 links')
    ap.add_argument('--dry-run', action='store_true', help='only render the email HTML + payloads, no org writes')
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding='utf-8'))
    validate_spec(spec)
    raw_html = render_email_html(spec)
    base = os.path.splitext(a.spec)[0]
    open(base + '.email.html', 'w', encoding='utf-8').write(raw_html)
    log(f'email HTML -> {base}.email.html ({len(raw_html)} chars)')
    if a.dry_run:
        return

    state_path = base + '.state.json'
    st = json.load(open(state_path, encoding='utf-8')) if os.path.exists(state_path) else {}
    save = lambda: json.dump(st, open(state_path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)

    o = Org(a.org)
    c = org_constants(o)
    folder = a.folder_id or st.get('folder') or c['space_id']
    st['folder'] = folder
    name = spec['campaign']

    # 1. Campaign
    if not st.get('campaign_id'):
        dup = o.query("SELECT Id FROM Campaign WHERE Name = '" + name.replace("'", "\\'") + "'")
        if dup and not a.reuse:
            fail('campaña', f'Ya existe "{name}" ({dup[0]["Id"]}). Corré con --reuse para usarla o cambiá el nombre en el spec.')
        if dup:
            st['campaign_id'] = dup[0]['Id']
        else:
            body = {'Name': name, 'Type': 'Advertisement', 'Status': 'Planned', 'IsActive': True}
            if c.get('record_type_id'):
                body['RecordTypeId'] = c['record_type_id']
            if c.get('business_unit_id'):
                body['BusinessUnitId'] = c['business_unit_id']
            st['campaign_id'] = ok_or_fail('campaña', o.call('POST', '/sobjects/Campaign', body))['id']
        save(); log('campaign', st['campaign_id'])

    # 2-3. CMS content
    for key, step, builder in (('email', 'email', lambda: email_body(spec, folder, raw_html)),
                               ('whatsapp', 'whatsapp', lambda: whatsapp_body(spec, folder))):
        if not st.get(key):
            r = ok_or_fail(step, o.call('POST', '/connect/cms/contents', builder()))
            st[key] = {'contentKey': r['contentKey'], 'managedContentId': r['managedContentId']}
            save(); log(key, st[key]['contentKey'])

    # 4. Flow
    if not a.no_flow and not st.get('flow_full_name'):
        full = f"flow_{st['campaign_id']}_{int(time.time() * 1000)}"
        email_cid = f"{c['content_prefix']}.sfdc_cms__email--{st['email']['contentKey']}"
        wa_cid = f"{c['content_prefix']}.sfdc_cms__whatsappSession--{st['whatsapp']['contentKey']}"
        r = ok_or_fail('flow', o.call('POST', '/tooling/sobjects/Flow',
                                      flow_body(full, f'{name} Flow', spec['email']['title'], email_cid, wa_cid)))
        st.update(flow_full_name=full, flow_id=r['id'])
        save(); log('flow', r['id'])

    # 5. FlowRecord -> Campaign
    if not a.no_flow and not st.get('flow_record_id'):
        fr = []
        for _ in range(10):
            fr = o.query(f"SELECT Id FROM FlowRecord WHERE ApiName = '{st['flow_full_name']}'")
            if fr:
                break
            time.sleep(2)
        if not fr:
            fail('flowrecord', 'El FlowRecord autogenerado no apareció')
        try:
            r = o.call('PATCH', f"/sobjects/FlowRecord/{fr[0]['Id']}", {'AssociatedRecordId': st['campaign_id']})
        except json.JSONDecodeError:                                # 204 No Content = success
            r = {}
        if isinstance(r, list) and r and r[0].get('errorCode') == 'MISMATCHING_TYPES':
            fail('flowrecord', 'MISMATCHING_TYPES: la org tiene varias Business Units y no se encontró una válida. '
                               'Borrá business_unit_id de org_cache.json, poné el Id correcto y re-ejecutá.')
        if isinstance(r, list) and r:
            fail('flowrecord', r)
        st['flow_record_id'] = fr[0]['Id']
        save(); log('flowrecord', st['flow_record_id'])

    if not a.mini:
        ensure_segment(spec, o, a, st, save)

    d = o.lightning
    links = {
        'campaign': f"{d}/lightning/r/Campaign/{st['campaign_id']}/view",
        'email': f"{d}/lightning/r/ManagedContent/{st['email']['managedContentId']}/view",
        'whatsapp': f"{d}/lightning/r/ManagedContent/{st['whatsapp']['managedContentId']}/view",
        'flow': f"{d}/lightning/r/FlowRecord/{st['flow_record_id']}/view" if st.get('flow_record_id') else None,
        'home': f'{d}/lightning/page/home', 'segment_home': f'{d}/lightning/o/MarketSegment/home',
        'analytics': f'{d}/lightning/page/analytics', 'data_stream': f'{d}/lightning/o/DataStream/list?filterName=__Recent',
    }
    if c.get('dlo_instance_id'):
        links['data_model'] = f"{d}/lightning/r/DataLakeObjectInstance/{c['dlo_instance_id']}/view"
    if c.get('identity_resolution_id'):
        links['identity_resolution'] = f"{d}/lightning/r/IdentityResolution/{c['identity_resolution_id']}/view"
    for n in (1, 2):                                               # standing demo Flows, same for every run
        if c.get(f'advanced_flow_{n}_record_id'):
            links[f'advanced_flow_{n}'] = f"{d}/lightning/r/FlowRecord/{c[f'advanced_flow_{n}_record_id']}/view"
    st['links'] = links
    save()
    if a.mini:
        closing = '\n'.join([f"## Campaña de marketing: {name}", links['campaign'], '',
                             f"## {spec['email']['title']}", links['email'], '',
                             f"## {spec['whatsapp']['title']}", links['whatsapp'], '',
                             f"## Flow: {name} Flow", links['flow']]) + '\n'
        open(base + '.closing.md', 'w', encoding='utf-8').write(closing)
        log('\nCLOSING_MARKDOWN (' + base + '.closing.md)\n' + closing)
        return
    closing = closing_markdown(spec, st, c, links)
    open(base + '.closing.md', 'w', encoding='utf-8').write(closing)
    log('\nCLOSING_MARKDOWN (' + base + '.closing.md)\n' + closing)
    log('\nRESULT ' + json.dumps({'campaign': name, 'email_title': spec['email']['title'],
                                  'whatsapp_title': spec['whatsapp']['title'], 'flow_label': f'{name} Flow',
                                  'links': links, 'segment': st.get('segment')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
