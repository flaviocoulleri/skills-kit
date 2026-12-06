"""Motor genérico para armar una demo de Tableau Next por API.

Cadena: CSV -> objeto custom CRM (+ FLS + Bulk 2.0) -> Data Stream CRM (DLO) -> modelo semántico
(+ medidas calculadas) -> workspace -> visualizaciones -> dashboards.

Todo es idempotente: lo que ya existe se salta (objetos/streams/modelo/calcs) o se actualiza con
PATCH (visualizaciones/dashboards). Lo usa tn_build.py con un archivo de configuración por cliente
(ver references/ejemplo-oxxean/tn_config.py).
"""
import copy, json, re, time, unicodedata, os, shutil, subprocess, tempfile, urllib.parse
from xml.sax.saxutils import escape
import pandas as pd
from sfdc import Org, ok, log

# ----------------------------------------------------------------------------- spec desde CSV

def api_name(col):
    s = unicodedata.normalize('NFKD', col).encode('ascii', 'ignore').decode()
    s = s.replace('$', '').replace('%', 'Pct')
    s = re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
    s = re.sub(r'_+', '_', s)
    if s == 'Ano':
        s = 'Anio'
    if s[0].isdigit():
        s = 'X' + s
    return s[:37]


def build_spec(cfg):
    """Por cada SOURCE: columnas del CSV -> {col, api, label, type}.

    Tipos: Date (columnas 'Fecha*'), Number (medida), Text (dimensión) y Number0 (número entero usado
    como dimensión: año, mes, orden). Number0 y los códigos numéricos que deben ser texto se declaran
    en cfg.TYPE_OVERRIDES = {'Año': 'Number0', 'Cuenta': 'Text'}.
    """
    spec = {}
    for s in cfg.SOURCES:
        df = pd.read_csv(os.path.join(cfg.CSV_DIR, s['csv']), encoding='utf-8')
        fields = []
        for c in df.columns:
            t = getattr(cfg, 'TYPE_OVERRIDES', {}).get(c)
            if not t:
                if c.lower().startswith('fecha') or c.lower().startswith('date'):
                    t = 'Date'
                elif pd.api.types.is_numeric_dtype(df[c]):
                    t = 'Number'
                else:
                    t = 'Text'
            fields.append({'col': c, 'api': api_name(c), 'label': c[:40], 'type': t})
        spec[s['object']] = dict(s, fields=fields, rows=len(df))
    return spec


# ----------------------------------------------------------------------------- 1. objetos CRM

def step_objects(org, cfg, spec):
    root = tempfile.mkdtemp(prefix='tn_')
    json.dump({'packageDirectories': [{'path': 'force-app', 'default': True}], 'sourceApiVersion': '64.0'},
              open(os.path.join(root, 'sfdx-project.json'), 'w'))
    for o, v in spec.items():
        d = os.path.join(root, f'force-app/main/default/objects/{o}__c')
        os.makedirs(d + '/fields')
        code = re.sub(r'[^A-Z]', '', o.split('_', 1)[-1].upper())[:4] or 'REG'
        open(f'{d}/{o}__c.object-meta.xml', 'w', encoding='utf-8').write(f'''<?xml version="1.0" encoding="UTF-8"?>
<CustomObject xmlns="http://soap.sforce.com/2006/04/metadata">
    <deploymentStatus>Deployed</deploymentStatus>
    <label>{escape(v['label'])}</label>
    <pluralLabel>{escape(v['plural'])}</pluralLabel>
    <nameField><label>Registro</label><type>AutoNumber</type><displayFormat>{code}-{{000000}}</displayFormat><startingNumber>1</startingNumber></nameField>
    <sharingModel>ReadWrite</sharingModel>
    <enableReports>true</enableReports>
    <enableSearch>false</enableSearch>
    <enableActivities>false</enableActivities>
    <enableHistory>false</enableHistory>
    <enableBulkApi>true</enableBulkApi>
    <enableSharing>true</enableSharing>
    <enableStreamingApi>true</enableStreamingApi>
    <description>Demo Tableau Next {escape(cfg.WORKSPACE['label'])} - fuente {escape(v['csv'])}</description>
</CustomObject>
''')
        for f in v['fields']:
            body = {'Text': '<type>Text</type><length>255</length>', 'Date': '<type>Date</type>',
                    'Number': '<type>Number</type><precision>18</precision><scale>6</scale>',
                    'Number0': '<type>Number</type><precision>10</precision><scale>0</scale>'}[f['type']]
            open(f"{d}/fields/{f['api']}__c.field-meta.xml", 'w', encoding='utf-8').write(f'''<?xml version="1.0" encoding="UTF-8"?>
<CustomField xmlns="http://soap.sforce.com/2006/04/metadata">
    <fullName>{f['api']}__c</fullName>
    <label>{escape(f['label'])}</label>
    {body}
    <required>false</required>
</CustomField>
''')
    out = subprocess.run(f'sf project deploy start --source-dir force-app -o "{org.alias}" --wait 30 --json',
                         shell=True, cwd=root, capture_output=True, text=True, encoding='utf-8')
    res = json.loads(out.stdout[out.stdout.find('{'):]).get('result', {})
    log('deploy objetos:', res.get('status'), res.get('numberComponentsDeployed'), 'errores', res.get('numberComponentErrors'))
    if res.get('status') != 'Succeeded':
        raise SystemExit(json.dumps(res.get('details', {}).get('componentFailures'), ensure_ascii=False)[:2000])
    shutil.rmtree(root, ignore_errors=True)


def step_perms(org, cfg, spec):
    """CRUD+FLS en todos los perfiles internos; Read/ViewAll+FLS al conector de Data Cloud."""
    ps = org.query("SELECT Id, Name FROM PermissionSet WHERE (IsOwnedByProfile=true AND Profile.UserType='Standard') "
                   "OR Name='sfdc_a360_sfcrm_data_extract'")
    a360 = [p['Id'] for p in ps if p['Name'] == 'sfdc_a360_sfcrm_data_extract']
    if not a360:
        log('AVISO: no existe el permset sfdc_a360_sfcrm_data_extract (¿Data Cloud habilitado?)')

    def push(recs, tag):
        okc, errs = 0, set()
        for i in range(0, len(recs), 200):
            for x in org.call('POST', '/composite/sobjects', {'allOrNone': False, 'records': recs[i:i + 200]}):
                if x.get('success'):
                    okc += 1
                else:
                    e = (x.get('errors') or [{}])[0]
                    if e.get('statusCode') != 'DUPLICATE_VALUE':
                        errs.add(e.get('statusCode'))
        log(f'{tag}: {okc} nuevos / {len(recs)} (otros errores: {sorted(errs)})')

    objp, flp = [], []
    for p in ps:
        conn = p['Id'] in a360
        for o, v in spec.items():
            objp.append({'attributes': {'type': 'ObjectPermissions'}, 'ParentId': p['Id'], 'SobjectType': o + '__c',
                         'PermissionsRead': True, 'PermissionsViewAllRecords': True,
                         'PermissionsCreate': not conn, 'PermissionsEdit': not conn, 'PermissionsDelete': not conn})
            for f in v['fields']:
                flp.append({'attributes': {'type': 'FieldPermissions'}, 'ParentId': p['Id'], 'SobjectType': o + '__c',
                            'Field': f"{o}__c.{f['api']}__c", 'PermissionsRead': True, 'PermissionsEdit': not conn})
    push(objp, 'permisos de objeto')
    push(flp, 'FLS')


def step_load(org, cfg, spec, reload=False):
    jobs = {}
    for o, v in spec.items():
        cnt = org.call('GET', '/query?q=' + urllib.parse.quote(f'SELECT COUNT() FROM {o}__c'))['totalSize']
        if cnt and not reload:
            log(f'{o}: ya tiene {cnt} registros, salto la carga (usar --reload para reemplazar)')
            continue
        if cnt and reload:
            ids = [r['Id'] for r in org.query(f'SELECT Id FROM {o}__c')]
            j = org.call('POST', '/jobs/ingest', {'object': o + '__c', 'operation': 'delete', 'contentType': 'CSV', 'lineEnding': 'LF'})
            org.call('PUT', f"/jobs/ingest/{j['id']}/batches", raw=('Id\n' + '\n'.join(ids) + '\n').encode(), ctype='text/csv')
            org.call('PATCH', f"/jobs/ingest/{j['id']}", {'state': 'UploadComplete'})
            wait_jobs(org, {o + ' (borrado)': j['id']})
        df = pd.read_csv(os.path.join(cfg.CSV_DIR, v['csv']), encoding='utf-8', dtype=str, keep_default_na=False)
        df = df[[f['col'] for f in v['fields']]]
        df.columns = [f['api'] + '__c' for f in v['fields']]
        for f in v['fields']:
            if f['type'] == 'Date':
                df[f['api'] + '__c'] = df[f['api'] + '__c'].str[:10]
        j = org.call('POST', '/jobs/ingest', {'object': o + '__c', 'operation': 'insert', 'contentType': 'CSV', 'lineEnding': 'LF'})
        org.call('PUT', f"/jobs/ingest/{j['id']}/batches", raw=df.to_csv(index=False, lineterminator='\n').encode('utf-8'), ctype='text/csv')
        org.call('PATCH', f"/jobs/ingest/{j['id']}", {'state': 'UploadComplete'})
        jobs[o] = j['id']
    wait_jobs(org, jobs)


def wait_jobs(org, jobs):
    while jobs:
        st = {k: org.call('GET', f'/jobs/ingest/{j}') for k, j in jobs.items()}
        if all(x['state'] in ('JobComplete', 'Failed', 'Aborted') for x in st.values()):
            for k, x in st.items():
                log(f"{k}: {x['state']} procesados {x.get('numberRecordsProcessed')} fallidos {x.get('numberRecordsFailed')} {x.get('errorMessage', '')}")
            return
        time.sleep(5)


# ----------------------------------------------------------------------------- 2. Data Cloud

def list_streams(org):
    out, off = {}, 0
    while True:
        r = org.call('GET', f'/ssot/data-streams?limit=200&offset={off}')
        items = r.get('dataStreams', []) if isinstance(r, dict) else []
        for s in items:
            out[s['name']] = s
        if len(items) < 200:
            return out
        off += 200


def step_streams(org, cfg, spec):
    TM = {'Text': 'Text', 'Date': 'Date', 'Number': 'Number', 'Number0': 'Number'}
    have = list_streams(org)
    for o, v in spec.items():
        name = o + '_Home'
        if name not in have:
            sf = [{'name': 'Id', 'dataType': 'Text'}, {'name': 'Name', 'dataType': 'Text'},
                  {'name': 'SystemModstamp', 'dataType': 'DateTime'}, {'name': 'CreatedDate', 'dataType': 'DateTime'}]
            sf += [{'name': f['api'] + '__c', 'dataType': TM[f['type']]} for f in v['fields']]
            body = {'name': name, 'label': v['plural'],
                    'connectorInfo': {'connectorType': 'SalesforceDotCom', 'connectorDetails': {'name': 'SalesforceDotCom_Home', 'sourceObject': o + '__c'}},
                    'dataLakeObjectInfo': {'name': name, 'label': v['plural'], 'category': 'Other', 'dataspaceInfo': [{'name': 'default'}],
                                           'recordModifiedFieldName': 'SystemModstamp',
                                           'dataLakeFieldInputRepresentations': [{'name': 'Id', 'label': 'Id', 'dataType': 'Text', 'isPrimaryKey': True}]},
                    'sourceFields': sf, 'refreshConfig': {'refreshMode': 'UPSERT', 'frequency': {'frequencyType': 'BATCH'}}}
            r = org.call('POST', '/ssot/data-streams', body, timeout=900)
            log(f'stream {name}:', 'creado' if isinstance(r, dict) else json.dumps(r, ensure_ascii=False)[:500])
        else:
            log(f'stream {name}: ya existe')
    have = list_streams(org)
    for o in spec:
        s = have.get(o + '_Home')
        if s:
            for _ in range(40):
                if s['status'] == 'ACTIVE':
                    break
                time.sleep(15); s = list_streams(org)[o + '_Home']
            r = org.call('POST', f"/ssot/data-streams/{s['recordId']}/actions/run", {})
            log(f"run {o}_Home:", r if isinstance(r, list) else 'ok')


def wait_ingest(org, spec, tries=40):
    """Espera a que cada DLO tenga tantas filas como el CSV."""
    pend = dict((o + '_Home__dll', v['rows']) for o, v in spec.items())
    for _ in range(tries):
        for dlo in list(pend):
            r = org.call('POST', '/ssot/query-sql', {'sql': f'SELECT COUNT(*) c FROM "{dlo}"'})
            n = r['data'][0][0] if isinstance(r, dict) and r.get('data') else -1
            if n >= pend[dlo]:
                log(f'{dlo}: {n} filas OK'); pend.pop(dlo)
        if not pend:
            return True
        time.sleep(20)
    log('Sin terminar de ingestar:', pend)
    return False


# ----------------------------------------------------------------------------- 3. modelo semántico

def step_model(org, cfg, spec):
    M = cfg.MODEL
    ex = org.call('GET', f"/ssot/semantic/models/{M['apiName']}")
    if not (isinstance(ex, dict) and ex.get('id')):
        sdos = []
        for o, v in spec.items():
            dlo = o + '_Home__dll'
            dl = {f['name'] for f in org.call('GET', f'/ssot/data-lake-objects/{dlo}?dataspace=default')['dataLakeObjects'][0]['fields']}
            dims, meas = [], []
            for f in v['fields']:
                fn = f['api'] + '_c__c'
                if fn not in dl:
                    log(f'AVISO {dlo} sin {fn}'); continue
                if f['type'] == 'Number':
                    meas.append({'apiName': f['api'], 'label': f['label'], 'dataObjectFieldName': fn, 'dataType': 'Number',
                                 'aggregationType': 'Sum', 'decimalPlace': 2, 'isVisible': True})
                else:
                    dims.append({'apiName': f['api'], 'label': f['label'], 'dataObjectFieldName': fn,
                                 'dataType': {'Text': 'Text', 'Date': 'Date', 'Number0': 'Number'}[f['type']], 'isVisible': True})
            dims.append({'apiName': 'Registro_Id', 'label': 'Id', 'dataObjectFieldName': 'Id__c', 'dataType': 'Text', 'isVisible': False})
            sdos.append({'apiName': v['sdo'], 'label': v.get('sdo_label', v['sdo']), 'dataObjectName': dlo, 'dataObjectType': 'Dlo',
                         'semanticDimensions': dims, 'semanticMeasurements': meas})
        r = org.call('POST', '/ssot/semantic/models', {'apiName': M['apiName'], 'label': M['label'], 'dataspace': 'default',
                                                       'description': M.get('description', ''), 'queryUnrelatedDataObjects': 'Exception',
                                                       'semanticDataObjects': sdos})
        log('modelo:', 'creado' if ok(r) else json.dumps(r, ensure_ascii=False)[:800])
        ex = org.call('GET', f"/ssot/semantic/models/{M['apiName']}")
    else:
        log('modelo: ya existe')
    have = {c['apiName'] for c in ex.get('semanticCalculatedMeasurements', [])}
    for api, label, expr, dec in cfg.CALCS:
        if api in have:
            continue
        r = org.call('POST', f"/ssot/semantic/models/{M['apiName']}/calculated-measurements",
                     {'apiName': api, 'label': label, 'expression': expr, 'dataType': 'Number',
                      'aggregationType': 'UserAgg', 'decimalPlace': dec, 'isVisible': True})
        log(f'calc {api}:', 'ok' if ok(r) else json.dumps(r, ensure_ascii=False)[:400])
    return ex['id']


def step_workspace(org, cfg, model_id):
    W = cfg.WORKSPACE
    ex = org.call('GET', f"/tableau/workspaces/{W['name']}")
    if not (isinstance(ex, dict) and ex.get('id')):
        r = org.call('POST', '/tableau/workspaces', W)
        log('workspace:', 'creado' if ok(r) else r)
    r = org.call('POST', f"/tableau/workspaces/{W['name']}/assets",
                 {'assetId': model_id, 'assetType': 'SemanticModel', 'assetUsageType': 'Referenced'})
    log('modelo en workspace:', 'ok' if isinstance(r, dict) else 'ya estaba / ' + str(r)[:150])


# ----------------------------------------------------------------------------- 4. visualizaciones

def NF(d=1, t='Number', suf='', pre=''):
    """t: Number | NumberShort | Percentage | Currency."""
    return {'numberFormatInfo': {'decimalPlaces': d, 'displayUnits': 'Auto', 'includeThousandSeparator': True,
                                 'negativeValuesFormat': 'Auto', 'prefix': pre, 'suffix': suf, 'type': t}}


FONTS = {k: {'color': '#2e2e2e', 'size': 13} for k in ['axisTickLabels', 'fieldLabels', 'headers', 'legendLabels', 'markLabels', 'marks']}
FONTS['actionableHeaders'] = {'color': '#0250d9', 'size': 13}


def fld(obj, name, role, func=None):
    f = {'type': 'Field', 'fieldName': name, 'role': role, 'objectName': obj,
         'displayCategory': 'Continuous' if role == 'Measure' else 'Discrete'}
    if func:
        f['function'] = func
    return f


def calc(name):
    """Referencia a una medida calculada del modelo (sin objectName)."""
    return {'type': 'Field', 'fieldName': name, 'role': 'Measure', 'displayCategory': 'Continuous', 'function': 'UserAgg'}


def fmodel(fk, model, vals, op='In'):
    """Filtro de valores. model='Objeto.Campo', values siempre como texto."""
    return {'fieldKeys': [fk], 'filter': {'fields': [{'model': model}], 'includeNulls': False, 'operator': op,
                                          'values': [str(x) for x in vals]}, 'includeAllValues': False}


BRAND_PALETTE = ['#0b4f8a', '#14a3a8', '#f2a541', '#6cc3c7', '#e07b39', '#9fb3c8', '#001324', '#8b1e3f', '#9cc9a6', '#8a96a3']


def discrete(palette=None, custom=None):
    """Colores para una dimensión: paleta en orden + colores fijos por valor {valor: '#hex'}."""
    return {'type': 'Discrete', 'palette': {'type': 'Custom', 'colors': palette or BRAND_PALETTE},
            'customColors': [{'value': k, 'color': v} for k, v in (custom or {}).items()]}


def continuous(start, end):
    """Rampa de color para una medida (mapas de calor, tablas resaltadas)."""
    return {'type': 'Continuous', 'palette': {'start': start, 'end': end}}


def build_viz(ws, model, name, label, fields, rows, cols, mark, enc=None, filters=None, fmt=None, labels=False,
              sorts=None, mark_color='#0b5cab', font=None, colors=None, legend='Right'):
    """mark: Bar | Line | Text | Donut | Circle | Square. enc: [{fieldKey, type: Color|Size|Label|Detail|Angle|Tooltip}].
    colors: {fieldKey: discrete(...) | continuous(...)} para la encoding de color."""
    enc = enc or []
    meas = [k for k, f in fields.items() if f['role'] == 'Measure']
    fonts = copy.deepcopy(FONTS)
    if font:
        fonts['marks'] = fonts['markLabels'] = font
    style = {
        'axis': {'fields': {k: {'isVisible': True, 'isZeroLineVisible': True, 'range': {'includeZero': True, 'type': 'Auto'},
                                'scale': {'format': NF(1, 'NumberShort')}, 'ticks': {'majorTicks': {'type': 'Auto'}, 'minorTicks': {'type': 'Auto'}}}
                            for k in meas if k in rows + cols}},
        'encodings': {'fields': {**{k: {'defaults': {'format': (fmt or {}).get(k, NF(1))}} for k in meas},
                                 **{k: {'defaults': {'format': (fmt or {}).get(k, NF(1))}, 'colors': c} for k, c in (colors or {}).items()}}},
        'fieldLabels': {'columns': {'showDividerLine': False, 'showLabels': True}, 'rows': {'showDividerLine': False, 'showLabels': True}},
        'fit': 'Standard' if mark == 'Text' else 'Entire', 'fonts': fonts,
        'headers': {'columns': {'mergeRepeatedCells': True, 'showIndex': False, 'sizing': {'fieldHeight': {}}},
                    'fields': {k: {'hiddenValues': [], 'isVisible': True, 'showMissingValues': False}
                               for k, f in fields.items() if f['role'] == 'Dimension' and k in rows + cols},
                    'rows': {'mergeRepeatedCells': True, 'showIndex': False, 'sizing': {'fieldWidth': {}}}},
        'lines': {x: {'color': '#dde2e8'} for x in ['axisLine', 'fieldLabelDividerLine', 'separatorLine', 'zeroLine']},
        'marks': {'fields': {},
                  'headers': {'color': {'color': ''}, 'isAutomaticSize': True, 'label': {'canOverlapLabels': False, 'marksToLabel': {'type': 'All'}, 'showMarkLabels': False},
                              'range': {'reverse': True}, 'size': {'isAutomatic': True, 'type': 'Pixel', 'value': 13}},
                  'panes': {'color': {'color': '' if any(e['type'] == 'Color' for e in enc) else mark_color}, 'isAutomaticSize': True,
                            'isStackingAxisCentered': False, 'label': {'canOverlapLabels': False, 'marksToLabel': {'type': 'All'}, 'showMarkLabels': labels},
                            'range': {'reverse': True}, 'size': {'isAutomatic': mark != 'Line', 'type': 'Pixel', 'value': 3 if mark == 'Line' else 13}}},
        'referenceLines': {}, 'shading': {'backgroundColor': '#ffffff', 'banding': {'rows': {'color': '#f4f6f9'}}},
        'showDataPlaceholder': False, 'title': {'isVisible': True}}
    vs = {'columns': cols, 'rows': rows, 'forecasts': {}, 'layout': 'Vizql', 'measureValues': [], 'referenceLines': {},
          'legends': {e['fieldKey']: {'isVisible': bool(legend), 'position': legend or 'Right', 'title': {'isVisible': True}} for e in enc if e['type'] == 'Color'},
          'marks': {'fields': {}, 'headers': {'encodings': [], 'isAutomatic': True, 'stack': {'isAutomatic': True, 'isStacked': False}, 'type': 'Text'},
                    'panes': {'encodings': enc, 'isAutomatic': False, 'stack': {'isAutomatic': True, 'isStacked': mark == 'Bar'}, 'type': mark}},
          'style': style}
    if mark == 'Donut':  # con tamaño automático el donut sale como un punto
        style['marks']['panes'].update({'isAutomaticSize': False, 'size': {'isAutomatic': False, 'type': 'Percentage', 'value': 80}})
    ms = [k for k in rows + cols if fields[k]['role'] == 'Measure']
    if len(ms) > 1:  # varias medidas en filas/columnas: cada una necesita su entrada en marks.fields
        for k in ms:
            vs['marks']['fields'][k] = copy.deepcopy(vs['marks']['panes'])
            style['marks']['fields'][k] = copy.deepcopy(style['marks']['panes'])
    return {'name': name, 'label': label, 'workspace': {'name': ws}, 'dataSource': {'name': model, 'type': 'SemanticModel'},
            'fields': fields, 'interactions': [], 'visualSpecification': vs,
            'view': {'label': 'default', 'name': name + '_default',
                     'viewSpecification': {'filter': {'filters': filters or []},
                                           'sortOrders': sorts or {'columns': [], 'fields': {}, 'rows': []}}}}


class Areas:
    """Atajos para declarar visualizaciones por área en el config.

    areas = {'FIN': ('Finanzas', [('Anio', ['2026']), ('Mes_Cerrado', ['Sí'])]), ...}
    Cada área = (objeto semántico, filtros por defecto). Un filtro '!Campo' es NotIn.
    """

    def __init__(self, cfg, areas, kpi_color='#001324'):
        self.cfg, self.areas, self.kpi_color, self.V = cfg, areas, kpi_color, []

    def D(self, a, f, func=None):
        return fld(self.areas[a][0], f, 'Dimension', func)

    def M(self, a, f, func='Sum'):
        return fld(self.areas[a][0], f, 'Measure', func)

    def _filters(self, a, F, extra=None, skip=()):
        out, o, i = [], self.areas[a][0], len(F)
        for fname, vals in list(self.areas[a][1]) + list(extra or []):
            if fname in skip:
                continue
            op = 'In'
            if fname.startswith('!'):
                fname, op = fname[1:], 'NotIn'
            i += 1; k = f'F{i}'; F[k] = fld(o, fname, 'Dimension'); out.append(fmodel(k, f'{o}.{fname}', vals, op))
        return out

    def _name(self, a, n):
        return f"{self.cfg.PREFIX}_{a}_{n}"

    def kpi(self, a, n, label, measure, fmt, skip=(), extra=None):
        """measure = ('calc', 'Api') o ('sum', 'Campo')."""
        F = {'F1': calc(measure[1]) if measure[0] == 'calc' else self.M(a, measure[1])}
        b = build_viz(self.cfg.WORKSPACE['name'], self.cfg.MODEL['apiName'], self._name(a, 'KPI_' + n), label, F, [], [], 'Text',
                      [{'fieldKey': 'F1', 'type': 'Label'}], self._filters(a, F, extra, skip), {'F1': fmt},
                      font={'color': self.kpi_color, 'size': getattr(self.cfg, 'KPI_FONT', 16)})
        self.V.append(b); return b

    def chart(self, a, n, label, F, rows, cols, mark, color=None, extra=None, skip=(), fmt=None, labels=False, sort=None,
              size=None, angle=None, detail=None, colors=None, legend='Right'):
        """Un gráfico del área `a`.

        mark: Bar | Line | Text (tabla) | Donut | Circle (dispersión/burbujas) | Square (mapa de calor).
        - color: fieldKey para Color. Dimensión -> paleta de marca + cfg.COLOR_MAP; medida -> rampa clara->primario.
        - Text: `labels` = fieldKey de la medida a mostrar (con color=medida queda tabla resaltada).
        - Donut: color = dimensión, angle = medida, rows/cols vacíos.
        - Circle: medidas en rows/cols, detail = dimensión (un punto por valor), size = medida opcional.
        - sort=(dimKey, measureKey) ordena desc. colors={fk: discrete()/continuous()} pisa el automático.
        """
        enc = []
        if color:
            enc.append({'fieldKey': color, 'type': 'Color'})
        for fk, t in ((size, 'Size'), (angle, 'Angle'), (detail, 'Detail')):
            if fk:
                enc.append({'fieldKey': fk, 'type': t})
        if mark == 'Text' or (labels and labels is not True):
            enc.append({'fieldKey': labels, 'type': 'Label'}); labels = False
        if mark == 'Donut':
            labels = True
        auto = {}
        if color and not (colors and color in colors):
            B = getattr(self.cfg, 'BRAND', {})
            if F[color]['role'] == 'Dimension':
                auto[color] = discrete(B.get('palette'), getattr(self.cfg, 'COLOR_MAP', {}).get(F[color]['fieldName']))
            else:
                auto[color] = continuous(B.get('heat_start', '#e8f0f8'), B.get('primary', '#0b4f8a'))
        auto.update(colors or {})
        s = {'columns': [], 'fields': {sort[0]: {'byField': sort[1], 'order': 'Descending', 'type': 'Field'}}, 'rows': []} if sort else None
        b = build_viz(self.cfg.WORKSPACE['name'], self.cfg.MODEL['apiName'], self._name(a, n), label, F, rows, cols, mark, enc,
                      self._filters(a, F, extra, skip), fmt, labels, s, getattr(self.cfg, 'BRAND', {}).get('primary', '#0b5cab'),
                      colors=auto, legend=legend if color and F[color]['role'] == 'Dimension' else None)
        self.V.append(b); return b


def post_viz(org, b):
    ex = org.call('GET', '/tableau/visualizations/' + b['name'])
    method, path = ('PATCH', '/tableau/visualizations/' + b['name']) if isinstance(ex, dict) and ex.get('id') else ('POST', '/tableau/visualizations')
    r = org.call(method, path, b)
    log(b['name'], 'OK' if ok(r) else json.dumps(r, ensure_ascii=False)[:600])
    return ok(r)


# ----------------------------------------------------------------------------- 5. dashboards

def _text(name, parts, bg=None, radius=12):
    """Texto Quill. Sin bg hereda el widgetStyle del dashboard (tarjeta blanca); para un encabezado sobre el lienzo, bg = color del lienzo."""
    p = {'conditionalFormattingRules': [], 'content': parts, 'receiveFilterSource': {'filterMode': 'all', 'widgetIds': []}}
    if bg:
        p['widgetStyle'] = {'backgroundColor': bg, 'borderColor': bg, 'borderEdges': [], 'borderRadius': radius, 'borderWidth': 1}
    return {'actions': [], 'name': name, 'type': 'text', 'parameters': p}


def build_dash(cfg, key, d, labels):
    """d = {'name','label','subtitle','kpis':[...],'rows':[[...],[...]],'filters':[(obj, field, label)]}"""
    B = getattr(cfg, 'BRAND', {})
    navy, bg, sub = B.get('header', '#001324'), B.get('canvas', '#eef1f5'), B.get('subtitle', '#9fb3c8')
    card = {'backgroundColor': '#ffffff', 'borderColor': '#dde2e8', 'borderEdges': ['all'], 'borderRadius': 12, 'borderWidth': 1}
    W, L, t = {}, [], [1]
    W['text_1'] = _text('text_1', [{'attributes': {'size': '24px', 'bold': True, 'color': '#ffffff'}, 'insert': d['label']}, {'insert': '\n'},
                                   {'attributes': {'size': '14px', 'color': sub}, 'insert': d['subtitle']}, {'insert': '\n'}], navy)
    nf = len(d.get('filters', []))
    L.append({'name': 'text_1', 'column': 0, 'row': 0, 'colspan': 48 - 10 * nf, 'rowspan': 4})
    for i, (ob, f, lab) in enumerate(d.get('filters', [])):
        n = f'filter_{i + 1}'
        W[n] = {'actions': [], 'name': n, 'label': lab, 'type': 'filter', 'source': {'name': cfg.MODEL['apiName']},
                'parameters': {'filterOption': {'dataType': 'Text', 'fieldName': f, 'objectName': ob, 'selectionType': 'multiple'},
                               'receiveFilterSource': {'filterMode': 'all', 'widgetIds': []}, 'titleStyle': {}, 'valueStyle': {},
                               'viewType': 'listcard', 'widgetStyle': card}}
        L.append({'name': n, 'column': 48 - 10 * (nf - i), 'row': 0, 'colspan': 10, 'rowspan': 4})

    def title(col, row, cs, txt, size):
        t[0] += 1; n = f'text_{t[0]}'
        W[n] = _text(n, [{'attributes': {'size': size, 'bold': True, 'color': navy}, 'insert': txt}, {'insert': '\n'}], bg, 0)  # sobre el lienzo
        L.append({'name': n, 'column': col, 'row': row, 'colspan': cs, 'rowspan': 2})

    def viz(n, v):
        W[n] = {'actions': [], 'name': n, 'type': 'visualization', 'source': {'name': v},
                'parameters': {'legendPosition': 'Right', 'receiveFilterSource': {'filterMode': 'all', 'widgetIds': []}, 'widgetStyle': card}}

    k = len(d['kpis']); span = 48 // k
    for i, v in enumerate(d['kpis']):
        vn = f"{cfg.PREFIX}_{key}_KPI_{v}"; cs = span if i < k - 1 else 48 - i * span
        title(i * span, 4, cs, labels.get(vn, v).upper(), '12px'); viz(f'visualization_{i + 1}', vn)
        L.append({'name': f'visualization_{i + 1}', 'column': i * span, 'row': 6, 'colspan': cs, 'rowspan': 4})
    r, idx = 10, k
    for line in d['rows']:
        h = 14 if len(line) > 1 else 16
        items = [x if isinstance(x, tuple) else (x, None) for x in line]   # ('Viz', columnas) fija el ancho (de 48)
        free = 48 - sum(c for _, c in items if c); nfree = sum(1 for _, c in items if not c)
        col = 0
        for j, (v, c) in enumerate(items):
            span = c or (free // nfree if nfree else 0)
            if j == len(items) - 1:
                span = 48 - col
            idx += 1; vn = f"{cfg.PREFIX}_{key}_{v}"
            title(col, r, span, labels.get(vn, v), '16px'); viz(f'visualization_{idx}', vn)
            L.append({'name': f'visualization_{idx}', 'column': col, 'row': r + 2, 'colspan': span, 'rowspan': h})
            col += span
        r += h + 2
    return {'name': d['name'], 'label': d['label'], 'workspaceIdOrApiName': cfg.WORKSPACE['name'], 'style': {'widgetStyle': card},
            'widgets': W, 'layouts': [{'name': 'default', 'columnCount': 48, 'rowHeight': 20,
                                       'style': {'backgroundColor': bg, 'cellSpacingX': 8, 'cellSpacingY': 6, 'gutterColor': bg},
                                       'pages': [{'label': 'Page 1', 'name': 'page1', 'widgets': L}]}]}


def post_dash(org, b):
    ex = org.call('GET', '/tableau/dashboards/' + b['name'])
    method, path = ('PATCH', '/tableau/dashboards/' + b['name']) if isinstance(ex, dict) and ex.get('id') else ('POST', '/tableau/dashboards')
    r = org.call(method, path, b)
    log(b['name'], 'OK' if ok(r) else json.dumps(r, ensure_ascii=False)[:600])
    return ok(r)
