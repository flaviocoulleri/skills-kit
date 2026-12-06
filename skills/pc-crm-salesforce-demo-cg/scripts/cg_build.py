"""Construye una demo de Consumer Goods Cloud completa desde UN spec JSON.

Uso:
  python cg_build.py --org cg2 --spec spec.json --validate-only        # sin DML: errores + plan
  python cg_build.py --org cg2 --spec spec.json [--replicate [coworker4]]  # crea todo; --replicate sin valor copia a la org de Cowork por defecto (COWORK_ORG)

Escribe un manifiesto (cg_manifest_<slug>.json, junto al spec) con cada registro creado, en orden,
apenas se crea. `cg_cleanup.py --manifest ...` borra exactamente eso. Al final corre la auditoría
de mezclas (cg_audit.py) e imprime links, resumen del equipo y contexto reutilizable.
Formato del spec: ../references/spec-format.md. Cada error nuevo se arregla ACÁ, una vez.
"""
import argparse, datetime, json, os, random, re, subprocess, sys, zlib
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
from cg_org import Org, SfError, fetch, ids_in

HERE = os.path.dirname(os.path.abspath(__file__))
SALES_SKILL = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'pc-crm-salesforce-demo-sales', 'scripts')
TODAY = datetime.date.today()
MESES = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']
PROMO_TEMPLATES = ['Selectable Promotion', 'New Item Introduction', 'Consumer Promotion',
                   'Customer Promotion (Adv.)', 'Campaign Promotion']
TACTIC_FOR = {'Selectable Promotion': 'Display', 'New Item Introduction': 'Display'}  # resto: Build Promo
FAR = '2099-12-31'
# Usuarios que tienen que ver las cuentas en la app CG Offline, por Username: en cg2 hay DOS "Mario"
# (el de la app es crep@, el otro es un admin). El primero queda como Main. Se puede pisar con spec.team.app_viewers.
APP_VIEWERS = ['crep@procontacto.com.mx', 'lxin.vmnzzoiwktzw@procontacto.com.mx', 'tdriver@procontacto.com.mx', 'jdurb.cb8xoo62ubux@procontacto.com.mx']
# Template del dashboard de forecast: se clona y se filtra por el set de la demo.
FC_TEMPLATE = {'dashboard': 'Pronóstico Reynera por zona', 'folder': 'Pronóstico Reynera',
               'reports': ['Pronóstico por zona y mes', 'Pronóstico vs objetivo por zona (mes)']}
# Criterios 1-6 del producto: la org fija el nivel de cada uno (validation rule).
CRIT_LEVELS = ['Category', 'SubCategory', 'Brand', 'Flavor', 'Package', 'Product']
COWORK_ORG = 'coworker4'   # org de Cowork por defecto (flavio.coulleri@demos2026.4.com.mx); la vieja `coworker` (demos2026.3) se quedó sin tokens
TAX = {'CL': 1.19, 'MX': 1.16, 'AR': 1.21, 'CO': 1.19, 'PE': 1.18, 'PA': 1.07}  # IVA por país (valor bruto de pedidos)
GS1 = {'MX': '750', 'CL': '780', 'AR': '779', 'CO': '770', 'PE': '775', 'PA': '745'}  # prefijo GTIN por país


def d(days):
    return (TODAY + datetime.timedelta(days=days)).isoformat()


def month_add(dt, n):
    y, m = divmod(dt.month - 1 + n, 12)
    return datetime.date(dt.year + y, m + 1, 1)


class Build:
    def __init__(self, a):
        self.a = a
        self.spec = json.load(open(a.spec, encoding='utf-8-sig'))  # tolera BOM (Set-Content de PowerShell lo agrega)
        self.o = Org(a.org)
        self.errors, self.warn = [], []
        self.slug = self.spec.get('slug') or re.sub(r'\W+', '-', self.spec['brand']['name'].lower())
        self.manifest_path = a.manifest or os.path.join(os.path.dirname(os.path.abspath(a.spec)), f'cg_manifest_{self.slug}.json')
        self.man = {'org': a.org, 'slug': self.slug, 'created': [], 'ids': {}, 'coworker': []}
        self.brand = self.spec['brand']['name']
        self.rnd = random.Random((self.spec.get('visits') or {}).get('seed', 7))

    # ------------------------------------------------------------ manifiesto
    def track(self, obj, rid, label=''):
        self.man['created'].append({'o': obj, 'id': rid, 'label': label})
        json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return rid

    def ins(self, obj, body, label=''):
        return self.track(obj, self.o.insert(obj, body), label)

    def ins_many(self, obj, bodies, labels):
        res, ok = self.o.insert_many(obj, bodies), []
        for (rid, err), lab in zip(res, labels):
            if rid:
                self.track(obj, rid, lab)
            else:
                self.errors.append(f'{obj} "{lab}": {err}')
            ok.append(rid)
        return ok

    # ------------------------------------------------------------ resolución
    def rt(self, obj, dev):
        r = self.o.q1(f"SELECT Id FROM RecordType WHERE SobjectType='{obj}' AND DeveloperName='{dev}'")
        if not r:
            self.errors.append(f'RecordType {obj}.{dev} no existe')
        return r and r['Id']

    def by_name(self, obj, name, extra=''):
        r = self.o.q1(f"SELECT Id FROM {obj} WHERE Name='{name}' {extra}")
        if not r:
            self.errors.append(f'{obj} "{name}" no existe')
        return r and r['Id']

    def user(self, name):
        fld = 'Username' if '@' in name else 'Name'
        rows = self.o.q(f"SELECT Id, Name, Username, Profile.Name FROM User WHERE IsActive=true AND {fld}='{name}'")
        rows.sort(key=lambda u: 0 if 'CGCloud' in (u['Profile'] or {}).get('Name', '') else 1)
        if len(rows) > 1:
            self.warn.append(f'Hay {len(rows)} usuarios activos "{name}": se usa {rows[0]["Username"]} (perfil CG). Poner el Username en el spec para elegir otro.')
        if not rows:
            self.errors.append(f'Usuario "{name}" no existe o está inactivo')
            return None
        return rows[0]['Id']

    def resolve(self):
        o, c = self.o, {}
        if o.desc('cgcloud__Promotion__c') is None:
            raise SystemExit(f'La org {o.alias} no tiene Consumer Goods Cloud (namespace cgcloud).')
        so = o.q1("SELECT Id, Name FROM cgcloud__Sales_Organization__c WHERE Name='0001'")
        if not so:
            self.errors.append('Sales Org 0001 no existe')
        c['so_id'], c['so'] = (so or {}).get('Id'), '0001'
        c['acc_tpl'] = {n: self.by_name('cgcloud__Account_Template__c', n, "AND cgcloud__Sales_Org__c='0001'") for n in ('Customer', 'Wholesaler')}
        c['prod_tpl'] = self.by_name('cgcloud__Product_Template__c', 'Product', "AND cgcloud__Sales_Org__c='0001'")
        c['rt'] = {'acc': self.rt('Account', 'Customer'), 'prod': self.rt('Product2', 'Product'),
                   'promo': self.rt('cgcloud__Promotion__c', 'SellablePromotion'),
                   'tactic': self.rt('cgcloud__Tactic__c', 'DisplayPerAbs'), 'visit': self.rt('Visit', 'Editable')}
        c['promo_tpl'] = {n: self.by_name('cgcloud__Promotion_Template__c', n, "AND cgcloud__Sales_Org__c='0001'") for n in PROMO_TEMPLATES}
        c['tactic_tpl'] = {n: self.by_name('cgcloud__Tactic_Template__c', n) for n in ('Display', 'Build Promo')}
        vt = (self.spec.get('visits') or {}).get('template', 'Grocery / Sales')
        c['visit_tpl'] = self.by_name('cgcloud__Visit_Template__c', vt, "AND cgcloud__Active__c=true")
        jobs = o.q("SELECT Id, cgcloud__Description_Language_1__c FROM cgcloud__Job_Definition_Template__c")
        c['job'] = {}
        for j in jobs:
            dd = (j.get('cgcloud__Description_Language_1__c') or '')
            if dd == 'Precio':
                c['job']['Precio'] = j['Id']
            elif dd == 'Frentes (de producto)':
                c['job']['Frentes'] = j['Id']
            elif dd.startswith('Frentes') and 'góndola' not in dd and 'Frentes' not in c['job']:
                c['job']['Frentes'] = j['Id']   # nunca las "Frentes de góndola <Marca>" (tipo PDV) de otras demos
        for k in ('Precio', 'Frentes'):
            if k not in c['job']:
                self.errors.append(f'Job Definition Template "{k}" no existe')
        c['sf_tpl'] = self.by_name('cgcloud__Sales_Folder_Template__c', 'Customer Sales Folder')
        c['pa_tpl'] = self.by_name('cgcloud__Product_Assortment_Template__c', 'Listing', "AND cgcloud__Sales_Org__c='0001'") if o.desc('Assortment') else None
        c['std_pb'] = o.q1('SELECT Id FROM Pricebook2 WHERE IsStandard=true')['Id']
        gpb = o.q1("SELECT Id FROM Pricebook2 WHERE Name LIKE 'Global Price Book%' AND IsActive=true")
        c['global_pb'] = gpb and gpb['Id']
        c['me'] = o.q1(f"SELECT Id FROM User WHERE Username='{o.username}'")['Id']
        c['acc_fields'] = o.desc('Account')
        c['prod_fields'] = o.desc('Product2')
        # equipo
        t = self.spec.get('team') or {}
        if not t:
            cg = [u['Name'] for u in o.q("SELECT Name FROM User WHERE IsActive=true AND Profile.Name='CGCloud_User_Profile' AND Name != 'Tour Driver' ORDER BY Name")]
            rvp = o.q1("SELECT Name FROM User WHERE IsActive=true AND Profile.Name='SDO-Sales' AND UserRole.Name LIKE 'RVP%' ORDER BY Name")
            t = {'regional': rvp and rvp['Name'], 'vendedores': cg[:2], 'promotores': cg[2:5]}
            self.spec['team'] = t
        vu = t.get('app_viewers') or APP_VIEWERS
        vrows = {u['Username']: u['Id'] for u in o.q("SELECT Id, Username FROM User WHERE IsActive=true AND Username IN ('" + "','".join(vu) + "')")}
        c['viewers'] = [vrows[u] for u in vu if u in vrows]
        if not c['viewers']:
            self.warn.append('Ningún usuario de APP_VIEWERS existe en esta org: las cuentas solo bajan a la app para el equipo de la demo')
        c['team'] = {'regional': t.get('regional') and self.user(t['regional']),
                     'vendedores': [(n, self.user(n)) for n in t.get('vendedores', [])],
                     'promotores': [(n, self.user(n)) for n in t.get('promotores', [])]}
        # forecast: period group de un set existente
        fs = o.q1("SELECT ForecastPeriodGroupId FROM AdvAccountForecastSet WHERE ForecastFactObjectName='AdvAccountForecastFact' AND ForecastPeriodGroupId != null LIMIT 1") if o.desc('AdvAccountForecastSet') else None
        c['fc_group'] = fs and fs['ForecastPeriodGroupId']
        self.c = c

    def prevalidate(self):
        s, o = self.spec, self.o
        names = [p['name'].replace("'", "\\'") for p in s['products']]
        dup = o.q(f"SELECT Name FROM Product2 WHERE Name IN {ids_in(names)}")
        if dup:
            self.errors.append('Ya existen productos con estos nombres (cambiar o limpiar antes): ' + ', '.join(x['Name'] for x in dup))
        stores = [st for ch in s['chains'] for st in ch['stores']]
        accn = [st['name'].replace("'", "\\'") for st in stores] + [w['name'].replace("'", "\\'") for w in s.get('wholesale', [])]
        dup = o.q(f"SELECT Name FROM Account WHERE Name IN {ids_in(accn)}")
        if dup:
            self.errors.append('Ya existen cuentas con estos nombres: ' + ', '.join(x['Name'] for x in dup))
        keys = {st['key'] for st in stores}
        if s['anchor'] not in keys:
            self.errors.append(f'anchor "{s["anchor"]}" no es una tienda del spec')
        pk = {p['key'] for p in s['products']}
        for i, pr in enumerate(s.get('promotions', [])):
            if pr['template'] not in PROMO_TEMPLATES:
                self.errors.append(f'promo {i}: template "{pr["template"]}" no soportado ({PROMO_TEMPLATES})')
            if pr['template'] == 'Selectable Promotion' and pr.get('products') != 'lines':
                self.errors.append(f'promo {i}: la Selectable tiene que usar "products": "lines"')
            if isinstance(pr.get('products'), list) and not set(pr['products']) <= pk:
                self.errors.append(f'promo {i}: productos desconocidos {set(pr["products"]) - pk}')
            if isinstance(pr.get('stores'), list) and not set(pr['stores']) <= keys:
                self.errors.append(f'promo {i}: tiendas desconocidas {set(pr["stores"]) - keys}')
        if s.get('promotions') and not any(p.get('from_days', 0) <= 0 <= p.get('thru_days', 0) for p in s['promotions']):
            self.warn.append('Ninguna promoción está vigente hoy')
        for st in (s.get('forecast') or {}).get('stories', []):
            if st.get('type') not in ('catalog', 'credit_block'):
                self.errors.append(f'forecast.stories: type "{st.get("type")}" no soportado (catalog / credit_block)')
            if st.get('store') not in keys:
                self.errors.append(f'forecast.stories: tienda "{st.get("store")}" no está en el spec')
            if not set(st.get('add', []) + st.get('remove', [])) <= pk:
                self.errors.append(f'forecast.stories: productos desconocidos {set(st.get("add", []) + st.get("remove", [])) - pk}')
        zf = self.c['acc_fields'].get('Zona__c')
        if zf:
            zv = [v['value'] for v in zf.get('picklistValues', []) if v.get('active')]
            for st in stores + s.get('wholesale', []):
                if st.get('zona') and st['zona'] not in zv:
                    self.errors.append(f'zona "{st["zona"]}" ({st.get("name")}) no está en Account.Zona__c {zv}')
        stages = [v['value'] for v in self.o.desc('Opportunity')['StageName']['picklistValues'] if v.get('active')]
        for op in (s.get('sales') or {}).get('opportunities', []):
            if op['StageName'] not in stages:
                self.errors.append(f'StageName "{op["StageName"]}" no existe {stages}')

    def plan(self):
        s = self.spec
        stores = [st for ch in s['chains'] for st in ch['stores']]
        fam = sorted({p['family'] for p in s['products']})
        fc = s.get('forecast') or {}
        nmonths = fc.get('months_back', 6) + fc.get('months_fwd', 6) if fc.get('enabled') else 0
        team = s.get('team') or {}
        npeople = len(team.get('vendedores', [])) + len(team.get('promotores', []))
        rows = [('Catálogo', 'Product2 Package + 3 UoM + PricebookEntry', len(s['products'])),
                ('Catálogo', 'Jerarquía criterios 1-6 (nodos + Product_Hierarchy)', 'sí' if s.get('hierarchy') is not False else 'no'),
                ('Catálogo', 'Product2 nivel Product (líneas)', len(fam)),
                ('Cadenas', 'Account + extensión CG + RetailStore + logo', len(stores)),
                ('Surtido', 'Assortment por cadena + StoreAssortment + StoreProduct', f"{len(s['chains'])} / {len(stores)} / {len(stores) * len(s['products'])}"),
                ('Sales', 'Contactos / Lead / Opps / Acuerdo / Contrato / Orden / Cotización', 'según spec'),
                ('Mayoreo', 'Account Wholesaler + RetailStore + Opp + tarea', len(s.get('wholesale', []))),
                ('Maps', 'Cuentas de la ciudad principal (envío + facturación + coordenadas)', 0 if (s.get('maps') or {}).get('enabled') is False else max(30, min(int((s.get('maps') or {}).get('count', 36)), 40))),
                ('TPM', 'Promotion + Tactic + productos + tiendas', len(s.get('promotions', []))),
                ('TPM', 'Sales Folder + Sell Sheets + imágenes', len((s.get('sales_folder') or {}).get('sell_sheets', []))),
                ('Ejecución', 'Visit (+2 Visit_Job c/u)', npeople * (s.get('visits') or {}).get('per_person', 4)),
                ('Extras', 'Activos / PDV / Casos / Pedidos CG / Invitaciones de encuesta', '/'.join(str(len((s.get('extras') or {}).get(k, []))) for k in ('assets', 'pos', 'cases', 'orders', 'surveys'))),
                ('Forecast', 'Historias (catalogación / crédito bloqueado)', len(fc.get('stories') or [])),
                ('Forecast', 'Report type + reportes + dashboard por zona', 'sí' if fc.get('enabled') and fc.get('dashboard') is not False else 'no'),
                ('Forecast', 'Set + partners + facts', f"1 + {len(stores)} + {len(stores) * len(s['products']) * nmonths}" if nmonths else 'no')]
        print('\n| Bloque | Qué | Cantidad |\n|---|---|---|')
        for r in rows:
            print(f'| {r[0]} | {r[1]} | {r[2]} |')

    # ------------------------------------------------------------ bloques
    def catalog(self):
        s, c, o = self.spec, self.c, self.o
        pre = self.spec['brand'].get('code_prefix') or re.sub(r'[^A-Z]', '', self.brand.upper())[:3]
        rubro = self.spec['brand'].get('rubro', '')
        cat_ok = False
        cf = c['prod_fields'].get('cgcloud__Category__c')
        if cf and (cf['type'] != 'picklist' or rubro in [v['value'] for v in cf.get('picklistValues', [])]):
            cat_ok = True

        def base(name, level):
            b = {'Name': name, 'IsActive': True, 'RecordTypeId': c['rt']['prod'], 'Family': 'Product',
                 'cgcloud__Product_Level__c': level, 'cgcloud__State__c': '4', 'cgcloud__Product_Template__c': c['prod_tpl'],
                 'cgcloud__Description_1_Language_1__c': name[:255], 'cgcloud__Short_Description_Language_1__c': name[:40],
                 'cgcloud__Field_Valid_From__c': '2000-01-01', 'cgcloud__Field_Valid_Thru__c': FAR,
                 'cgcloud__KAM_Valid_From__c': '2000-01-01', 'cgcloud__KAM_Valid_Thru__c': FAR}
            if cat_ok and rubro:
                b['cgcloud__Category__c'] = rubro
            return b

        bodies = []
        for i, p in enumerate(s['products'], 1):
            b = base(p['name'], 'Package')
            b.update({'cgcloud__Product_Type__c': 'Commodity', 'cgcloud__Delivery_Valid_From__c': '2000-01-01', 'cgcloud__Delivery_Valid_Thru__c': FAR})  # sin esto la lista de pedido sale vacía
            code = f'{pre}-{i:03d}'
            b.update({'ProductCode': code, 'cgcloud__Consumer_Goods_Product_Code__c': code,
                      'cgcloud__GTIN__c': p.get('gtin') or f"{GS1.get(self.spec['brand'].get('country', 'MX'), '750')}{self.rnd.randint(10**9, 10**10 - 1)}"})
            bodies.append(b)
        ids = self.ins_many('Product2', bodies, [p['name'] for p in s['products']])
        self.prod = {p['key']: pid for p, pid in zip(s['products'], ids) if pid}
        self.price = {p['key']: float(p['price_usd']) for p in s['products']}
        # UoM
        uoms, labs = [], []
        for p in s['products']:
            pid = self.prod.get(p['key'])
            if not pid:
                continue
            pack = int(p.get('pack', 6))
            # La unidad de consumo es también la de precio, y cada unidad indica cuántas lleva su unidad padre (sin esto la lista de la orden en la app queda vacía).
            for ut, oa, iou, icu, pcs, srt, par in (('ConsumerUnit', False, False, True, 1, 1, pack), ('SalesUnit', True, True, False, pack, 2, 24),
                                                    ('Layer', False, False, False, pack * 24, 3, 1)):
                uoms.append({'cgcloud__Product__c': pid, 'cgcloud__Unit_Type__c': ut, 'cgcloud__Order_Ability__c': oa,
                             'cgcloud__Is_Order_Unit__c': iou, 'cgcloud__Is_Consumer_Unit__c': icu, 'cgcloud__Is_Price_Unit__c': ut == 'ConsumerUnit',
                             'cgcloud__Pieces_per_Smallest_Unit__c': pcs, 'cgcloud__Pieces_per_parent_unit__c': par, 'cgcloud__Sort__c': srt})
                labs.append(f"{p['name']} {ut}")
        self.ins_many('cgcloud__Unit_of_Measure__c', uoms, labs)
        # precios
        pbes, labs = [], []
        for p in s['products']:
            pid = self.prod.get(p['key'])
            for pb in [c['std_pb']] + ([c['global_pb']] if c['global_pb'] else []):
                if pid:
                    pbes.append({'Pricebook2Id': pb, 'Product2Id': pid, 'UnitPrice': p['price_usd'], 'IsActive': True})
                    labs.append(p['name'])
        res = self.ins_many('PricebookEntry', pbes, labs)
        self.pbe = {}
        for b, rid in zip(pbes, res):
            if rid and b['Pricebook2Id'] == c['std_pb']:
                self.pbe[b['Product2Id']] = rid
        # líneas nivel Product
        fams = sorted({p['family'] for p in s['products']})
        lnames = [f'Línea {f} {self.brand}'[:80] for f in fams]
        ids = self.ins_many('Product2', [base(n, 'Product') for n in lnames], lnames)
        self.lines = [x for x in ids if x]
        self.man['ids'].update({'products': self.prod, 'lines': self.lines})

    def hierarchy(self):
        """Criterios 1-6 de cada SKU: Category > SubCategory > Brand > Flavor (familia) > Package (variedad) > Product (grado/formato).
        Los campos Código/Descripción de criterio son fórmulas del nodo elegido. Nodos propios de la marca (nunca los de otra demo),
        códigos CG de 12 dígitos únicos y enlaces cgcloud__Product_Hierarchy__c (Sales)."""
        s, o, c = self.spec, self.o, self.c
        if not o.desc('cgcloud__Product_Hierarchy__c') or s.get('hierarchy') is False:
            return
        rubro = s['brand'].get('category') or s['brand'].get('rubro') or 'Consumo masivo'
        pre = GS1.get(s['brand'].get('country', 'MX'), '750')[:2]
        for cand in [pre] + [f'9{x}' for x in range(10)]:   # prefijo de 2 dígitos sin códigos tomados
            if not o.q1(f"SELECT Id FROM Product2 WHERE cgcloud__Consumer_Goods_Product_Code__c LIKE '{cand}%'"):
                pre = cand
                break
        else:
            self.errors.append('jerarquía: no hay prefijo de código libre')
            return

        def node(name, level, code, chain):
            b = {'Name': name[:80], 'IsActive': True, 'RecordTypeId': c['rt']['prod'], 'Family': 'Product', 'cgcloud__Product_Level__c': level,
                 'cgcloud__State__c': '4', 'cgcloud__Product_Template__c': c['prod_tpl'], 'cgcloud__Description_1_Language_1__c': name[:255],
                 'cgcloud__Short_Description_Language_1__c': name[:40], 'cgcloud__Consumer_Goods_Product_Code__c': code, 'ProductCode': code,
                 'cgcloud__Field_Valid_From__c': '2000-01-01', 'cgcloud__Field_Valid_Thru__c': FAR, 'cgcloud__KAM_Valid_From__c': '2000-01-01', 'cgcloud__KAM_Valid_Thru__c': FAR}
            b.update({f'cgcloud__Criterion_{i}_Product__c': x for i, x in enumerate(chain, 1)})
            return self.ins('Product2', b, f'jerarquía {level} {name}')

        links = []
        tree = {}
        for p in s['products']:
            tree.setdefault(p.get('subcategory') or p['family'], {}).setdefault(p['family'], {}).setdefault(p.get('variety') or p['name'], []).append(p)
        cat = node(rubro, 'Category', f'{pre}0000000000', [])
        for i, (sub, fams) in enumerate(tree.items(), 1):
            sid = node(sub, 'SubCategory', f'{pre}{i}000000000', [cat])
            bid = node(self.brand, 'Brand', f'{pre}{i}100000000', [cat, sid])
            links += [(cat, sid), (sid, bid)]
            for j, (fam, vars_) in enumerate(fams.items(), 1):
                fid = node(fam, 'Flavor', f'{pre}{i}1{j:02d}000000', [cat, sid, bid])
                links.append((bid, fid))
                for k, (var, prods) in enumerate(vars_.items(), 1):
                    vid = node(var, 'Package', f'{pre}{i}1{j:02d}{k:02d}0000', [cat, sid, bid, fid])
                    links.append((fid, vid))
                    for m, p in enumerate(prods, 1):
                        gid = node(p.get('grade') or 'Estándar', 'Product', f'{pre}{i}1{j:02d}{k:02d}{m:02d}00', [cat, sid, bid, fid, vid])
                        links.append((vid, gid))
                        if self.prod.get(p['key']):
                            o.update('Product2', self.prod[p['key']], {f'cgcloud__Criterion_{n}_Product__c': x for n, x in enumerate([cat, sid, bid, fid, vid, gid], 1)})
                            links.append((gid, self.prod[p['key']]))
        self.ins_many('cgcloud__Product_Hierarchy__c', [{'cgcloud__Parent_Product__c': a, 'cgcloud__Child_Product__c': b, 'cgcloud__Structure_Type__c': 'Sales',
                                                          'cgcloud__Valid_From__c': '2000-01-01', 'cgcloud__Valid_Thru__c': FAR} for a, b in links], ['jerarquía'] * len(links))

    def chains(self):
        s, c, o = self.spec, self.c, self.o
        self.store, self.rstore, self.store_meta = {}, {}, {}
        af = c['acc_fields']
        for ch in s['chains']:
            pre = re.sub(r'[^A-Z]', '', ch['name'].upper())[:4] or 'CAD'
            for n, st in enumerate(ch['stores'], 1):
                b = {'Name': st['name'], 'RecordTypeId': c['rt']['acc'], 'cgcloud__Account_Template__c': c['acc_tpl'][ch.get('template', 'Customer')],
                     'Type': 'Enterprise', 'Industry': 'Retail', 'AccountNumber': f'{pre}-{n:04d}',
                     'BillingStreet': st.get('street'), 'BillingCity': st.get('city'), 'BillingState': st.get('state'),
                     'BillingCountry': {'MX': 'Mexico', 'AR': 'Argentina', 'CL': 'Chile', 'CO': 'Colombia', 'PE': 'Peru', 'PA': 'Panama'}.get(self.spec['brand'].get('country', 'MX'), 'Mexico'),
                     'Website': ch.get('domain') and f"https://www.{ch['domain']}",
                     'Description': st.get('description') or f"Tienda de {ch['name']} en {st.get('city', '')}. Cliente de {self.brand} ({self.spec['brand'].get('rubro', '')})."}
                # La app CG Offline muestra la dirección de ENVÍO (Shipping), no Billing: se cargan ambas, con CP y coordenadas si vienen.
                for k in ('Street', 'City', 'State', 'Country'):
                    b['Shipping' + k] = b.get('Billing' + k)
                for pre in ('Billing', 'Shipping'):
                    b[pre + 'PostalCode'], b[pre + 'Latitude'], b[pre + 'Longitude'] = st.get('postal'), st.get('lat'), st.get('lng')
                if 'Zona__c' in af and st.get('zona'):
                    b['Zona__c'] = st['zona']
                aid = self.ins('Account', {k: v for k, v in b.items() if v is not None}, st['name'])
                self.store[st['key']] = aid
                self.store_meta[st['key']] = dict(st, chain=ch['name'], domain=ch.get('domain'))
                self.extension(aid, 'Retailer')
                self.account_managers(aid, st['name'])
                self.rstore[st['key']] = self.ins('RetailStore', {'Name': st['name'], 'AccountId': aid}, st['name'])
        self.anchor = self.store[s['anchor']]
        self.man['ids'].update({'stores': self.store, 'anchor': self.anchor})
        # logos (uno por cadena, subido a cada tienda)
        for ch in s['chains']:
            if not ch.get('domain'):
                continue
            accs = [self.store[st['key']] for st in ch['stores']]
            path = self.logo(ch['name'], ch['domain'], accs[0])
            if path:
                data = open(path, 'rb').read()
                for a in accs:
                    try:
                        self.track('ContentDocument', self.o.upload(data, 'logo', 'logo.jpg', [a]), f"logo {ch['name']}")
                    except SfError as e:
                        self.warn.append(f'logo {ch["name"]}: {e}')

    def account_managers(self, aid, label):
        # Sin cgcloud__Account_Manager__c la cuenta NO baja a la app offline (lista Clientes vacía).
        # Se asigna a los usuarios de la app (APP_VIEWERS, por Username) + el equipo, copiando el Org Unit que ya usa cada uno.
        t = self.c['team']
        uids = [u for _, u in t['vendedores'] + t['promotores'] if u] + [t['regional'], self.c['me']]
        uids = self.c['viewers'] + uids
        main = uids[0] if uids else None  # en cg2: Mario crep@ (el usuario de la app)
        bodies, labs = [], []
        for uid in dict.fromkeys(u for u in uids if u):
            ou = self.o.q1(f"SELECT cgcloud__Org_Unit__c FROM cgcloud__Account_Manager__c WHERE cgcloud__User__c='{uid}' AND cgcloud__Org_Unit__c != null LIMIT 1")
            b = {'cgcloud__Account__c': aid, 'cgcloud__User__c': uid, 'cgcloud__Management_Type__c': 'Sales', 'cgcloud__Valid_From__c': '2000-01-01',
                 'cgcloud__Valid_Thru__c': FAR, 'cgcloud__Main__c': uid == main, 'cgcloud__Active__c': True}
            if ou:
                b['cgcloud__Org_Unit__c'] = ou['cgcloud__Org_Unit__c']
            bodies.append(b)
            labs.append(f'{label} manager {uid}')
        self.ins_many('cgcloud__Account_Manager__c', bodies, labs)
        # La app offline baja las cuentas por AccountTeamMember (no alcanza con Account_Manager). Mismo patrón que Zorro/Popuseria.
        self.ins_many('AccountTeamMember', [{'AccountId': aid, 'UserId': b['cgcloud__User__c'], 'TeamMemberRole': 'AccountManager',
                                             'AccountAccessLevel': 'Edit', 'OpportunityAccessLevel': 'None', 'CaseAccessLevel': 'None'} for b in bodies],
                      [f'{label} team {b["cgcloud__User__c"]}' for b in bodies])
        self.ins_many('cgcloud__Flatten_Account_Hierarchy__c', [{'cgcloud__Account__c': aid, 'cgcloud__Account_Level_01__c': aid, 'cgcloud__Node_Level__c': 1,
                                                                  'cgcloud__Result_Level__c': 'Store', 'cgcloud__UpsertID__c': aid}], [f'{label} flatten'])
        self.ins_many('cgcloud__Account_Visit_Setting__c', [{'cgcloud__Account__c': aid, 'cgcloud__Active__c': True, 'cgcloud__Day_Of_Week__c': 'mon',
                                                              'cgcloud__Duration__c': 60, 'cgcloud__Frequency__c': 1, 'cgcloud__Initial_Year__c': '2000',
                                                              'cgcloud__Management_Type__c': 'Sales', 'cgcloud__Planning_Mode__c': 'StartWeek', 'cgcloud__Start_Week__c': 1,
                                                              'cgcloud__Time_Of_Day__c': '09:00', 'cgcloud__Valid_From__c': '2000-01-01', 'cgcloud__Valid_Thru__c': FAR,
                                                              'cgcloud__Visit_Template__c': self.c['visit_tpl']}], [f'{label} visit setting'])
        # La cuenta también tiene que estar en el Org Unit de esos usuarios (cgcloud__Account_Org_Unit__c).
        # OJO: las carpetas de ventas de otras demos le llegan a toda cuenta de esa unidad -> solo con team.share_org_unit = true.
        share_ou = (self.spec.get('team') or {}).get('share_org_unit', False)
        for ou in dict.fromkeys(b['cgcloud__Org_Unit__c'] for b in bodies if b.get('cgcloud__Org_Unit__c') and share_ou):
            self.ins_many('cgcloud__Account_Org_Unit__c', [{'cgcloud__Account__c': aid, 'cgcloud__Org_Unit__c': ou, 'cgcloud__Active__c': True,
                                                            'cgcloud__Valid_From__c': '2000-01-01', 'cgcloud__Valid_Thru__c': FAR}], [f'{label} org unit {ou}'])

    # Lo que necesita la cuenta para "Crear pedido" en la app (igual que Líder Híper Vespucio de Tucapel): tipo de precio, quien pide = Direct, roles de entrega y pagador.
    ORDER_READY_EXT = {'cgcloud__Customer_Role_Price_Type__c': 'factory', 'cgcloud__Order_Role_Orderer_Type__c': 'Direct',
                       'cgcloud__Delivery_Role_Valid_From__c': '2000-01-01', 'cgcloud__Delivery_Role_Valid_Thru__c': FAR,
                       'cgcloud__Payer_Role_Valid_From__c': '2000-01-01', 'cgcloud__Payer_Role_Valid_Thru__c': FAR, 'cgcloud__Date_Closure__c': FAR,
                       'cgcloud__Class_Of_Trade__c': 'SM'}

    def extension(self, aid, ctype):
        ex = self.o.q1(f"SELECT Id FROM cgcloud__Account_Extension__c WHERE cgcloud__Account__c='{aid}'")
        if ex:
            try:
                # State 010 = activo: sin esto la cuenta no baja a la app offline.
                self.o.update('cgcloud__Account_Extension__c', ex['Id'], dict(self.ORDER_READY_EXT, cgcloud__Company_Type__c=ctype, cgcloud__State__c='010'))
            except SfError as e:
                self.warn.append(str(e))
            return
        b = dict(self.ORDER_READY_EXT, cgcloud__Account__c=aid, cgcloud__Sales_Organization__c=self.c['so_id'], cgcloud__Company_Type__c=ctype, cgcloud__State__c='010')
        for pre in ('cgcloud__Customer_Role_Valid', 'cgcloud__Store_Role_Valid', 'cgcloud__Order_Role_Valid', 'cgcloud__Promotion_Valid'):
            b[pre + '_From__c'], b[pre + '_Thru__c'] = '2000-01-01', FAR
        try:
            self.ins('cgcloud__Account_Extension__c', b, f'extensión {aid}')
        except SfError as e:
            self.errors.append(str(e))

    def logo(self, name, domain, aid):
        script = os.path.join(SALES_SKILL, 'account_logo.py')
        if not os.path.exists(script):
            self.warn.append('account_logo.py no encontrado: logo omitido')
            return None
        r = subprocess.run([sys.executable, script, '--org', self.a.org, '--account', aid, '--mode', 'company', '--name', name,
                            '--domain', domain, '--dry-run'], capture_output=True, text=True, encoding='utf-8')
        m = re.findall(r'([A-Za-z]:\\[^\s"\']+\.jpg|/[^\s"\']+\.jpg)', (r.stdout or '') + (r.stderr or ''))
        if not m:
            self.warn.append(f'logo {name}: sin imagen ({(r.stdout or r.stderr)[-200:]})')
            return None
        return m[-1]

    def assortment(self):
        s, o = self.spec, self.o
        if o.desc('Assortment') is None:
            self.warn.append('Assortment no disponible: surtido omitido')
            return
        start = d(-60)
        for ch in s['chains']:
            try:
                # La Sales Org del surtido sale de su Product Assortment Template (Listing, 0001); sin él falla AssortmentProduct.
                asid = self.ins('Assortment', {'Name': f"Surtido {self.brand} - {ch['name']}"[:80],
                                               'cgcloud__Description_Language_1__c': f"Surtido {self.brand} - {ch['name']}"[:80],
                                               'cgcloud__Product_Assortment_Template__c': self.c['pa_tpl'],
                                               'cgcloud__Valid_From__c': start, 'cgcloud__Valid_Thru__c': FAR}, ch['name'])
            except SfError as e:
                self.errors.append(f'Assortment {ch["name"]}: {e}')
                continue
            prods = [k for k in self.prod]
            self.ins_many('AssortmentProduct', [{'AssortmentId': asid, 'ProductId': self.prod[k], 'cgcloud__Facings__c': self.rnd.choice([2, 3, 4, 6])} for k in prods], prods)
            # StoreAssortment y StoreProduct aceptan UNA sola gama: cuenta O tienda. Se usa la cuenta (lo que muestra Store 360).
            for st in ch['stores']:
                self.ins_many('cgcloud__Product_Assortment_Store__c', [{'cgcloud__Store__c': self.store[st['key']], 'cgcloud__Assortment__c': asid}], [f"{st['name']} PA store"])
                self.ins_many('StoreAssortment', [{'AssortmentId': asid, 'AccountId': self.store[st['key']], 'StartDate': start, 'EndDate': FAR}], [st['name']])
                pk = {p['key']: p for p in s['products']}
                self.ins_many('StoreProduct', [{'ProductId': self.prod[k], 'StartDate': start, 'AccountId': self.store[st['key']],
                                               'DefaultOrderQuantity': int(pk[k].get('pack', 6)),
                                               'DisplayOrder': i + 1} for i, k in enumerate(prods)], [f"{st['name']} {k}" for k in prods])
            # Surtido de venta del cliente (Customer Selling Assortment): la plantilla de pedido Standard lo exige; Direct solo usa el de autorización (Listing).
            sell_tpl = o.q1("SELECT Id FROM cgcloud__Product_Assortment_Template__c WHERE Name='Customer Selling Assortment'")
            if sell_tpl:
                try:
                    sid = self.ins('Assortment', {'Name': f"Surtido de venta {self.brand} - {ch['name']}"[:80], 'cgcloud__Description_Language_1__c': f"Surtido de venta {self.brand} - {ch['name']}"[:80],
                                                  'cgcloud__Product_Assortment_Template__c': sell_tpl['Id'], 'cgcloud__Listing_Module__c': 'Base Module',
                                                  'cgcloud__Valid_From__c': '2000-01-01', 'cgcloud__Valid_Thru__c': FAR}, f"venta {ch['name']}")
                    pre_ = re.sub(r'[^A-Z]', '', ch['name'].upper())[:3] or 'CLI'
                    self.ins_many('AssortmentProduct', [{'AssortmentId': sid, 'ProductId': self.prod[k], 'cgcloud__Account_Product_Number__c': f'{pre_}-{i + 1:03d}', 'cgcloud__Active__c': True,
                                                         'cgcloud__Distribution__c': 'Distributed', 'cgcloud__Facings__c': 3, 'cgcloud__Price_Survey__c': self.price[k],
                                                         'cgcloud__Valid_From__c': '2000-01-01', 'cgcloud__Valid_Thru__c': FAR} for i, k in enumerate(prods)], [f'venta {k}' for k in prods])
                    for st in ch['stores']:
                        self.ins_many('StoreAssortment', [{'AssortmentId': sid, 'AccountId': self.store[st['key']], 'StartDate': '2000-01-01', 'EndDate': FAR}], [f"venta {st['name']}"])
                except SfError as e:
                    self.errors.append(f'Surtido de venta {ch["name"]}: {e}')

    def quote_activities(self, qid, sp, store_name):
        """Actividades de la cotización: 2 tareas completadas (envío y seguimiento), 2 abiertas (negociación y vigencia) y 2 reuniones (una pasada,
        una futura) con la compradora. Textos desde la marca y la cotización; override con sales.quote.activities
        ([{"kind": "task|event", "subject": "...", "days": -6, "status": "Completed", "priority": "High", "hour": 15, "minutes": 60, "description": "..."}])."""
        qn = sp['quote']['Name']
        who = self.contact_ids[0] if getattr(self, 'contact_ids', None) else None
        brand = self.brand
        acts = sp['quote'].get('activities') or [
            {'kind': 'task', 'subject': f'Enviar la cotización de {brand} a la compradora de {store_name}', 'days': -6, 'status': 'Completed', 'priority': 'High',
             'description': f'Se envió la cotización "{qn}" con los SKUs de {brand}.'},
            {'kind': 'task', 'subject': f'Llamada de seguimiento: dudas de precio de {brand}', 'days': -2, 'status': 'Completed', 'priority': 'Normal',
             'description': 'La compradora pidió revisar precios frente a la competencia.'},
            {'kind': 'task', 'subject': f'Negociar descuento por volumen de {brand}', 'days': 3, 'status': 'Not Started', 'priority': 'High',
             'description': 'Proponer una escala de descuento por volumen para los SKUs de mayor rotación.'},
            {'kind': 'task', 'subject': 'Confirmar la vigencia de la cotización antes de la campaña', 'days': 7, 'status': 'In Progress', 'priority': 'Normal',
             'description': 'Validar que los precios cotizados cubran la próxima campaña comercial.'},
            {'kind': 'event', 'subject': f'Presentación de la línea {brand} en {store_name}', 'days': -8, 'hour': 15, 'minutes': 60,
             'description': f'Presentación de las líneas de {brand} a la compradora de categoría.'},
            {'kind': 'event', 'subject': 'Reunión de revisión de la cotización', 'days': 4, 'hour': 16, 'minutes': 60,
             'description': f'Revisión de precios, volúmenes y condiciones de "{qn}".'}]
        for a in acts:
            try:
                if a.get('kind') == 'event':
                    st = datetime.datetime.combine(TODAY + datetime.timedelta(days=a.get('days', 3)), datetime.time(a.get('hour', 15), 0))
                    self.ins('Event', {'Subject': a['subject'][:255], 'WhatId': qid, 'WhoId': who, 'StartDateTime': st.isoformat() + 'Z',
                                       'EndDateTime': (st + datetime.timedelta(minutes=a.get('minutes', 60))).isoformat() + 'Z',
                                       'Description': a.get('description'), 'Location': store_name}, a['subject'])
                else:
                    self.ins('Task', {'Subject': a['subject'][:255], 'WhatId': qid, 'WhoId': who, 'ActivityDate': d(a.get('days', 3)), 'Status': a.get('status', 'Not Started'),
                                      'Priority': a.get('priority', 'Normal'), 'Description': a.get('description')}, a['subject'])
            except SfError as e:
                self.warn.append(f'actividad de la cotización: {str(e)[:150]}')

    def pname_by_key(self):
        return {p['key']: p['name'] for p in self.spec['products']}

    def sales(self):
        sp, c, o = self.spec.get('sales') or {}, self.c, self.o
        acc, name = self.anchor, self.store_meta[self.spec['anchor']]['name']
        self.sales_ids = {}
        self.contact_ids = []
        for ct in sp.get('contacts', []):
            self.contact_ids.append(self.ins('Contact', dict(ct, AccountId=acc), f"{ct.get('FirstName')} {ct.get('LastName')}"))
        if sp.get('lead'):
            self.sales_ids['lead'] = self.ins('Lead', dict(sp['lead']), sp['lead'].get('Company', ''))  # Status: default de la org
        main = None
        for op in sp.get('opportunities', []):
            b = {'Name': op['Name'], 'AccountId': acc, 'StageName': op['StageName'], 'CloseDate': d(op.get('close_days', 45)),
                 'Description': op.get('Description'), 'NextStep': op.get('NextStep')}
            if op.get('lines'):
                b['Pricebook2Id'] = c['std_pb']
            oid = self.ins('Opportunity', {k: v for k, v in b.items() if v}, op['Name'])
            if op.get('lines') and not main:
                main = (oid, op)
                self.ins_many('OpportunityLineItem', [{'OpportunityId': oid, 'PricebookEntryId': self.pbe[self.prod[l['product']]],
                                                       'Quantity': l['qty'], 'UnitPrice': self.price[l['product']]} for l in op['lines']],
                              [l['product'] for l in op['lines']])
        self.sales_ids['opp'] = main and main[0]
        ag = sp.get('agreement')
        if ag:
            try:
                said = self.ins('SalesAgreement', {'Name': ag['Name'], 'AccountId': acc, 'StartDate': d(-30), 'ScheduleCount': ag.get('months', 12),
                                                   'ScheduleFrequency': 'Monthly', 'PricebookId': c['std_pb']}, ag['Name'])
                self.sales_ids['agreement'] = said
                self.ins_many('SalesAgreementProduct', [{'SalesAgreementId': said, 'PricebookEntryId': self.pbe[self.prod[x['product']]],
                                                         'Name': self.pname_by_key()[x['product']][:80], 'InitialPlannedQuantity': x['qty'], 'SalesPrice': self.price[x['product']]}
                                                        for x in ag.get('products', [])], [x['product'] for x in ag.get('products', [])])
            except SfError as e:
                self.errors.append(f'SalesAgreement: {e}')
        ctr = sp.get('contract')
        if ctr:
            try:
                self.sales_ids['contract'] = self.ins('Contract', {'Name': ctr['Name'], 'AccountId': acc, 'StartDate': d(-30), 'ContractTerm': ctr.get('months', 12), 'Status': 'Draft'}, ctr['Name'])
            except SfError as e:
                self.errors.append(f'Contract: {e}')
        od = sp.get('order')
        if od:
            try:
                oid = self.ins('Order', {'Name': od['Name'], 'AccountId': acc, 'EffectiveDate': d(od.get('days', -20)), 'Status': 'Draft', 'Pricebook2Id': c['std_pb']}, od['Name'])
                self.ins_many('OrderItem', [{'OrderId': oid, 'PricebookEntryId': self.pbe[self.prod[l['product']]], 'Quantity': l['qty'],
                                             'UnitPrice': self.price[l['product']]} for l in od.get('lines', [])], [l['product'] for l in od.get('lines', [])])
                act = [v['value'] for v in o.desc('Order')['Status']['picklistValues'] if v.get('active') and v['value'] != 'Draft']
                if 'Activated' in act:
                    try:
                        o.update('Order', oid, {'Status': 'Activated'})
                    except SfError as e:
                        self.warn.append(f'Order no se pudo activar: {e}')
                self.sales_ids['order'] = oid
            except SfError as e:
                self.errors.append(f'Order: {e}')
        if sp.get('quote') and main:
            try:
                am = self.store_meta[self.spec['anchor']]
                pais = {'MX': 'Mexico', 'AR': 'Argentina', 'CL': 'Chile', 'CO': 'Colombia', 'PE': 'Peru', 'PA': 'Panama'}.get(self.spec['brand'].get('country', 'MX'), 'Mexico')
                # Validez +30 días y dirección de la tienda: el PDF de la cotización no debe mostrar "—" ni una dirección vacía.
                qid = self.ins('Quote', {'Name': sp['quote']['Name'], 'OpportunityId': main[0], 'Pricebook2Id': c['std_pb'], 'Status': 'Draft',
                                         'ExpirationDate': d(30), 'BillingStreet': am.get('street'), 'BillingCity': am.get('city'),
                                         'BillingState': am.get('state'), 'BillingCountry': pais}, sp['quote']['Name'])
                self.ins_many('QuoteLineItem', [{'QuoteId': qid, 'PricebookEntryId': self.pbe[self.prod[l['product']]], 'Product2Id': self.prod[l['product']],
                                                 'Quantity': l['qty'], 'UnitPrice': self.price[l['product']]} for l in main[1]['lines']],
                              [l['product'] for l in main[1]['lines']])
                self.sales_ids['quote'] = qid
                self.quote_activities(qid, sp, name)
            except SfError as e:
                self.errors.append(f'Quote: {e}')
        for ev in sp.get('events', []):
            st = datetime.datetime.combine(TODAY + datetime.timedelta(days=ev.get('days', -3)), datetime.time(16, 0))
            self.ins('Event', {'Subject': ev['Subject'], 'WhatId': acc, 'StartDateTime': st.isoformat() + 'Z',
                               'EndDateTime': (st + datetime.timedelta(hours=1)).isoformat() + 'Z'}, ev['Subject'])
        for tk in sp.get('tasks', []):
            self.ins('Task', {'Subject': tk['Subject'], 'WhatId': acc, 'ActivityDate': d(tk.get('days', 3)), 'Status': tk.get('Status', 'Not Started'),
                              'Priority': tk.get('Priority', 'Normal')}, tk['Subject'])
        self.man['ids']['sales'] = self.sales_ids

    def maps_accounts(self):
        """30-40 cuentas de la ciudad principal del país (dirección de envío y facturación, con coordenadas) para Salesforce Maps:
        prospección de mercado, rutas y planes de visita. País y ciudad salen de brand.country / maps.city. Cuentas simples (sin plantilla CG):
        no entran a la app offline. Se pueden apagar con maps.enabled = false. Las direcciones son de ejemplo."""
        mp = self.spec.get('maps') or {}
        if mp.get('enabled') is False:
            return
        import cg_geo
        o, c = self.o, self.c
        country = self.spec['brand'].get('country', 'PE')
        count = max(30, min(int(mp.get('count', 36)), 40))
        pre = self.spec['brand'].get('code_prefix') or re.sub(r'[^A-Z]', '', self.brand.upper())[:3]
        giros = mp.get('giros') or ['Bodega', 'Minimarket', 'Tienda de barrio', 'Autoservicio']
        rows = cg_geo.generate(country, count, giros, self.brand, pre, mp.get('city'), seed=(self.spec.get('visits') or {}).get('seed', 7),
                               customer_ratio=mp.get('customer_ratio', 0.3))
        af = c['acc_fields']
        tp = {v['value'] for v in af['Type'].get('picklistValues', []) if v.get('active')} if af.get('Type') else set()
        taken = {r['Name'] for r in o.q("SELECT Name FROM Account WHERE Name LIKE '%" + giros[0].replace("'", "\\'") + "%'")}
        bodies, labels = [], []
        for r in rows:
            nm = r['name'] if r['name'] not in taken else f"{r['name']} ({r['district']})"
            b = {'Name': nm, 'RecordTypeId': c['rt']['acc'], 'Industry': 'Retail', 'AccountNumber': r['number'],
                 'Description': f"Punto de venta {'cliente' if r['kind'] == 'Customer' else 'potencial'} de {self.brand} ({r['giro']}) en {r['district']}, {r['city']}. Dirección de ejemplo para Salesforce Maps.",
                 'BillingStreet': f"{r['street']}, {r['district']}", 'BillingCity': r['city'], 'BillingState': r['city'], 'BillingCountry': r['country'],
                 'BillingPostalCode': r['postal'], 'BillingLatitude': r['lat'], 'BillingLongitude': r['lng']}
            for k in ('Street', 'City', 'State', 'Country', 'PostalCode', 'Latitude', 'Longitude'):
                b['Shipping' + k] = b.get('Billing' + k)
            if r['kind'] in tp:
                b['Type'] = r['kind']
            bodies.append({k: v for k, v in b.items() if v is not None})
            labels.append(nm)
        ids = self.ins_many('Account', bodies, labels)
        self.man['ids']['maps_accounts'] = [i for i in ids if i]
        print(f"   {len([i for i in ids if i])} cuentas de {rows[0]['city']} para Maps")

    def wholesale(self):
        ws, c, o = self.spec.get('wholesale') or [], self.c, self.o
        if not ws:
            return
        af = c['acc_fields']
        vend = defaultdict(lambda: c['me'], dict(c['team']['vendedores']))   # sin vendedor en el spec: queda a nombre del usuario de la corrida
        self.wh = {}
        stages = [v['value'] for v in o.desc('Opportunity')['StageName']['picklistValues'] if v.get('active')]
        openst = [x for x in stages if not x.startswith('Closed')] or stages
        pick = lambda *opts: next((x for x in opts if x in stages), openst[0])
        for n, w in enumerate(ws, 1):
            b = {'Name': w['name'], 'RecordTypeId': c['rt']['acc'], 'cgcloud__Account_Template__c': c['acc_tpl']['Wholesaler'],
                 'Type': 'Small Business', 'Industry': 'Retail', 'AccountNumber': f'MAY-{n:04d}', 'BillingStreet': w.get('street'),
                 'BillingCity': w.get('city'), 'BillingState': w.get('state'), 'Description': w.get('description') or f"Cliente de mayoreo ({w.get('giro')}, {w.get('formato')}).",
                 'OwnerId': vend[w.get('vendedor')]}
            for f, v in (('Zona__c', w.get('zona')), ('CreditLimit__c', w.get('credito_usd')), ('Credit_Balance__c', w.get('saldo_usd')),
                         ('SDO_MAPS_Segment_c__c', ' · '.join(x for x in (w.get('giro'), w.get('formato')) if x)),
                         ('Partnership_Status__c', w.get('estatus')), ('SDO_Contract_Signed__c', w.get('contrato')),
                         ('SDO_SPM_Upside_Potential__c', w.get('potencial_usd'))):
                if f in af and v is not None:
                    b[f] = v
            nm = w['name'].replace("'", "\'")
            prev = o.q(f"SELECT Id FROM Account WHERE Name='{nm}' AND AccountNumber='MAY-{n:04d}'")   # reintento tras un corte: reusa lo ya creado
            if prev:
                aid = prev[0]['Id']
                if not o.q(f"SELECT Id FROM cgcloud__Account_Extension__c WHERE cgcloud__Account__c='{aid}'"):
                    self.extension(aid, 'Wholesaler')
                rs = o.q(f"SELECT Id FROM RetailStore WHERE AccountId='{aid}'")
                self.rstore['wh:' + w['name']] = rs[0]['Id'] if rs else self.ins('RetailStore', {'Name': w['name'], 'AccountId': aid}, w['name'])
                self.wh[w['name']] = aid
            else:
                aid = self.ins('Account', {k: v for k, v in b.items() if v is not None}, w['name'])
                self.wh[w['name']] = aid
                self.extension(aid, 'Wholesaler')
                self.rstore['wh:' + w['name']] = self.ins('RetailStore', {'Name': w['name'], 'AccountId': aid}, w['name'])
            est = w.get('estatus', 'Pending')
            stage = {'Active': pick('Closed Won'), 'Onboarding': pick('Negotiation/Review', 'Negotiation', 'Proposal/Price Quote', 'Proposal/Quote'),
                     'Pending': pick('Qualification', 'Discovery', 'Prospecting')}.get(est, openst[0])
            self.ins('Opportunity', {'Name': f"Alta {self.brand} - {w['name']}"[:120], 'AccountId': aid, 'StageName': stage,
                                     'CloseDate': d(-15 if est == 'Active' else 30), 'Amount': w.get('potencial_usd'),
                                     'OwnerId': vend[w.get('vendedor')], 'NextStep': w.get('falta')}, w['name'])
            if w.get('falta'):
                self.ins('Task', {'Subject': f"{w['falta']} - {w['name']}"[:255], 'WhatId': aid, 'ActivityDate': d(5), 'Status': 'Not Started',
                                  'OwnerId': vend[w.get('vendedor')]}, w['name'])
        self.man['ids']['wholesale'] = self.wh

    def tpm(self):
        s, c, o = self.spec, self.c, self.o
        self.promos = []
        all_stores = list(self.store.values())
        for i, pr in enumerate(s.get('promotions', [])):
            f, t = d(pr.get('from_days', 0)), d(pr.get('thru_days', 30))
            body = {'RecordTypeId': c['rt']['promo'], 'cgcloud__Promotion_Template__c': c['promo_tpl'][pr['template']],
                    'cgcloud__Anchor_Account__c': self.anchor, 'cgcloud__Slogan_Language_1__c': pr['slogan'][:80],
                    'cgcloud__Date_From__c': f, 'cgcloud__Date_Thru__c': t, 'cgcloud__Placement_Date_From__c': f,
                    'cgcloud__Placement_Date_Thru__c': t, 'cgcloud__Delivery_Date_From__c': f, 'cgcloud__Delivery_Date_Thru__c': t,
                    'cgcloud__Phase__c': 'Planning'}
            try:
                pid = self.ins('cgcloud__Promotion__c', body, pr['slogan'])
            except SfError as e:
                self.errors.append(f"Promoción {pr['slogan']}: {e}")
                self.promos.append(None)
                continue
            tt = TACTIC_FOR.get(pr['template'], 'Build Promo')
            tb = {'RecordTypeId': c['rt']['tactic'], 'cgcloud__Promotion__c': pid, 'cgcloud__Tactic_Template__c': c['tactic_tpl'][tt],
                  'cgcloud__Date_From__c': f, 'cgcloud__Date_Thru__c': t, 'cgcloud__Compensation_Model__c': 'LumpSum',
                  'cgcloud__Payment_Method__c': 'Deduction'}
            if pr.get('amount'):
                tb['cgcloud__Amount__c'] = pr['amount']
            try:
                tid = self.ins('cgcloud__Tactic__c', tb, f"táctica {pr['slogan']}")
            except SfError as e:
                self.errors.append(f"Táctica {pr['slogan']}: {e}")
                tid = None
            prods = self.lines if pr.get('products') == 'lines' else (list(self.prod.values()) if pr.get('products') == 'all' else [self.prod[k] for k in pr.get('products', []) if k in self.prod])
            if tid:
                self.ins_many('cgcloud__Tactic_Product__c', [{'cgcloud__Tactic__c': tid, 'cgcloud__Product__c': p} for p in dict.fromkeys(prods)], [pr['slogan']] * len(dict.fromkeys(prods)))
            sts = all_stores if pr.get('stores', 'all') == 'all' else [self.store[k] for k in pr['stores']]
            self.ins_many('cgcloud__Promotion_Store__c', [{'cgcloud__Promotion__c': pid, 'cgcloud__Store__c': a} for a in sts], [pr['slogan']] * len(sts))
            self.promos.append({'id': pid, 'slogan': pr['slogan'], 'template': pr['template'], 'from': f, 'thru': t,
                                'stores': set(sts), 'products': set(prods)})
        self.man['ids']['promotions'] = [p and p['id'] for p in self.promos]

    def images(self):
        """Baja una vez cada image_url. Devuelve {key: (bytes, filename)}."""
        out = {}
        for p in self.spec['products']:
            if p.get('image_url'):
                try:
                    data = fetch(p['image_url'], referer=self.spec['brand'].get('site'))
                    ext = os.path.splitext(p['image_url'].split('?')[0])[1].lower() or '.jpg'
                    out[p['key']] = (data, re.sub(r'\W+', '_', p['name'])[:60] + ext)
                except Exception as e:
                    self.warn.append(f"imagen {p['key']}: {e}")
        return out

    def sales_folder(self):
        sf, c = self.spec.get('sales_folder'), self.c
        if not sf:
            return
        imgs = self.images()
        self.man['ids']['images'] = list(imgs)
        fid = self.ins('cgcloud__Sales_Folder__c', {'Name': sf['name'][:80], 'cgcloud__Description_Language_1__c': sf['name'][:80],
                                                    'cgcloud__Account__c': self.anchor, 'cgcloud__Sales_Folder_Template__c': c['sf_tpl'],
                                                    'cgcloud__Sales_Org__c': c['so'], 'cgcloud__Active__c': True,
                                                    'cgcloud__Valid_From__c': d(-30), 'cgcloud__Valid_Thru__c': d(365)}, sf['name'])
        self.folder = fid
        for n, ss in enumerate(sf.get('sell_sheets', []), 1):
            sid = self.ins('cgcloud__Sell_Sheet__c', {'Name': ss['name'][:80], 'cgcloud__Description_Language_1__c': ss['name'][:80],
                                                      'cgcloud__Note__c': ss.get('note'), 'cgcloud__Sales_Org__c': c['so'], 'cgcloud__Active__c': True}, ss['name'])
            self.ins('cgcloud__Sales_Folder_Sell_Sheet__c', {'cgcloud__Sales_Folder__c': fid, 'cgcloud__Sell_Sheet__c': sid, 'cgcloud__Sort__c': n,
                                                            'cgcloud__Sales_Org__c': c['so']}, ss['name'])  # la junction también lleva Sales Org
            for k in ss.get('images', []):
                if k in imgs:
                    self.track('ContentDocument', self.o.upload(imgs[k][0], f"{self.brand}_{k}", imgs[k][1], [sid]), f'img {k}')
        pi = sf.get('promotion')
        if pi is not None and pi < len(self.promos) and self.promos[pi]:
            pid = self.promos[pi]['id']
            self.ins('cgcloud__Promotion_Sales_Folder__c', {'cgcloud__Promotion__c': pid, 'cgcloud__Sales_Folder__c': fid}, 'promo-folder')
            for k in list(imgs)[:6]:
                self.track('ContentDocument', self.o.upload(imgs[k][0], f"{self.brand}_{k}", imgs[k][1], [pid]), f'img {k}')
        # imagen en cada producto (app / Store 360)
        for k, (data, fn) in imgs.items():
            if k in self.prod:
                self.track('ContentDocument', self.o.upload(data, f"{self.brand}_{k}", fn, [self.prod[k]]), f'img prod {k}')

    # Plantilla de visita PROPIA + listas de trabajo propias: las de "Grocery / Sales" no tienen restricción de cuentas
    # y meten productos/preguntas de otras demos en "Capturar encuesta" / Establecimiento.
    GENERIC_JDL = [  # (nombre en la demo, descripción origen, preguntas a copiar (None = todas))
        ('Impulsar ventas', '*Impulsar ventas', None),
        ('Tienda Perfecta', '*Tienda Perfecta', None),
        ('Evaluación estándar de promociones (enfocada en góndola)', 'Evaluación estándar de promociones (enfocada en góndola)', ['¿La tienda cumple?'])]

    def visit_template(self):
        o, c = self.o, self.c
        src = c['visit_tpl']
        nm = f"{self.spec['brand']['name']} / Ventas"
        d = o.desc('cgcloud__Visit_Template__c')
        ex = o.q1(f"SELECT Id FROM cgcloud__Visit_Template__c WHERE Name='{nm}'")
        fv = [f for f, v in d.items() if v['createable'] and v['type'] not in ('address', 'location')
              and f not in ('cgcloud__Description__c', 'Name', 'OwnerId', 'CurrencyIsoCode', 'RecordTypeId')]
        if ex:
            vt = ex['Id']
        else:
            s = o.q1(f"SELECT {','.join(fv)} FROM cgcloud__Visit_Template__c WHERE Id='{src}'")
            body = {k: v for k, v in s.items() if k in fv and v is not None}
            body['Name'] = nm
            if 'cgcloud__Description_Language_1__c' in d:
                body['cgcloud__Description_Language_1__c'] = nm
            vt = self.ins('cgcloud__Visit_Template__c', body, nm)
        c['visit_tpl'] = vt
        self.man['ids']['visit_template'] = vt
        dj = o.desc('cgcloud__Job_Definition_List__c')
        fj = [f for f, v in dj.items() if v['createable'] and v['type'] not in ('address', 'location') and f not in ('cgcloud__Standard_Jobs__c', 'cgcloud__Description__c')]
        dr = o.desc('cgcloud__Job_DL_Job_Definition_Template__c')
        fr = [f for f, v in dr.items() if v['createable'] and f not in (
            'cgcloud__Job_Definition_List__c', 'cgcloud__Condition__c', 'cgcloud__Composite_Key__c', 'cgcloud__POS_Composite_Key__c',
            'cgcloud__Condition_Description__c', 'cgcloud__Description__c')]
        self.jdl = {}
        lists = list(self.GENERIC_JDL) + [(f"Promoción Surtido Básico {self.spec['brand']['name']}", 'Specials Drinks',
                                            ['¿Material publicitario colocado?', '¿Participa en la promoción?', '¿Área promocional (pallets)?'])]
        for name, srcdesc, only in lists:
            s = o.q1(f"SELECT Id, {','.join(fj)} FROM cgcloud__Job_Definition_List__c WHERE cgcloud__Visit_Template__c='{src}' "
                     f"AND cgcloud__Description_Language_1__c='{srcdesc}' AND cgcloud__Active__c=true")
            if not s:
                self.warn.append(f'lista de visita origen "{srcdesc}" no encontrada: se omite')
                continue
            body = {k: v for k, v in s.items() if k in fj and v is not None}
            body.update({'cgcloud__Visit_Template__c': vt, 'cgcloud__Description_Language_1__c': name,
                         'cgcloud__Valid_From__c': '2000-01-01', 'cgcloud__Valid_Thru__c': FAR})
            body.pop('cgcloud__Promotion__c', None)
            ej = o.q1(f"SELECT Id FROM cgcloud__Job_Definition_List__c WHERE cgcloud__Visit_Template__c='{vt}' AND cgcloud__Description_Language_1__c='{name}'")
            j = ej['Id'] if ej else self.ins('cgcloud__Job_Definition_List__c', body, f'JDL {name}')
            self.jdl[name] = (j, name.startswith('Promoción'))
            src_rows = o.q(f"SELECT Id, cgcloud__Job_Definition_Template__r.cgcloud__Description_Language_1__c, {','.join(fr)} "
                           f"FROM cgcloud__Job_DL_Job_Definition_Template__c WHERE cgcloud__Job_Definition_List__c='{s['Id']}' ORDER BY cgcloud__Sort__c")
            want = [r for r in src_rows if only is None or r['cgcloud__Job_Definition_Template__r']['cgcloud__Description_Language_1__c'] in only]
            have = {r['cgcloud__Job_Definition_Template__c'] for r in o.q(
                f"SELECT cgcloud__Job_Definition_Template__c FROM cgcloud__Job_DL_Job_Definition_Template__c WHERE cgcloud__Job_Definition_List__c='{j}'")}
            for r in want:
                if r['cgcloud__Job_Definition_Template__c'] in have:
                    continue
                b = {k: v for k, v in r.items() if k in fr and v is not None}
                b['cgcloud__Job_Definition_List__c'] = j
                self.ins('cgcloud__Job_DL_Job_Definition_Template__c', b, f'{name}: pregunta')
            keep_t = {r['cgcloud__Job_Definition_Template__c'] for r in want}
            extra = [r['Id'] for r in o.q(
                f"SELECT Id, cgcloud__Job_Definition_Template__c FROM cgcloud__Job_DL_Job_Definition_Template__c WHERE cgcloud__Job_Definition_List__c='{j}'")
                if r['cgcloud__Job_Definition_Template__c'] not in keep_t]
            if extra:   # al insertar la lista se agregan solas ~14 preguntas en inglés de la plantilla de lista
                o.delete_many(extra)

    def visit_lists(self):
        """Después de tiendas y TPM: la lista de promoción lleva la Selectable y los SKU; todas, solo las tiendas de la demo."""
        o = self.o
        sel = next((p for p in self.promos if p and p['template'] == 'Selectable Promotion'), None)
        for name, (j, is_promo) in getattr(self, 'jdl', {}).items():
            if is_promo and sel:
                o.update('cgcloud__Job_Definition_List__c', j, {'cgcloud__Promotion__c': sel['id']})
                self.ins_many('cgcloud__Job_Definition_List_Product__c',
                              [{'cgcloud__Job_Definition_List__c': j, 'cgcloud__Product__c': pid, 'cgcloud__Sales_Org__c': '0001'} for pid in self.prod.values()],
                              [f'{name} producto' for _ in self.prod])
            bodies = [{'cgcloud__Job_Definition_List__c': j, 'cgcloud__Account__c': aid, 'cgcloud__Sales_Org__c': '0001'} for aid in self.store.values()]
            for (rid, err) in o.insert_many('cgcloud__Job_Definition_List_Account__c', bodies):
                if rid:
                    self.track('cgcloud__Job_Definition_List_Account__c', rid, f'{name} cuenta')
                # sin id: la plantilla de la lista no considera clientes -> aplica a toda la plantilla de visita, que es propia de la demo

    def visits(self):
        v, c, o = self.spec.get('visits') or {}, self.c, self.o
        back, fwd, per = v.get('days_back', 10), v.get('days_fwd', 7), v.get('per_person', 4)
        noshow = v.get('no_show_rate', 0.15)
        retail = [(k, self.store[k], self.rstore[k], self.store_meta[k]) for k in self.store]
        whs = [(n, a, self.rstore['wh:' + n], {'name': n, 'street': '', 'zona': ''}) for n, a in (getattr(self, 'wh', {}) or {}).items()]
        prods = list(self.prod.items())
        self.visit_rows = []
        jobs_body, jobs_lab = [], []
        rubro = self.spec['brand'].get('rubro', 'Ventas')
        people = [(n, u, 'promotor') for n, u in c['team']['promotores'] if u] + [(n, u, 'vendedor') for n, u in c['team']['vendedores'] if u]
        for pname, uid, role in people:
            targets = retail if role == 'promotor' or not whs else whs
            days = sorted(self.rnd.sample(range(-back, fwd + 1), min(per, back + fwd + 1)))
            for dd in days:
                key, aid, rs, meta = self.rnd.choice(targets)
                start = datetime.datetime.combine(TODAY + datetime.timedelta(days=dd), datetime.time(self.rnd.choice([15, 16, 17, 18, 19]), 0))
                past = dd < 0
                status = ('Abandoned' if self.rnd.random() < noshow else 'Completed') if past else 'Planned'
                fmt = 'Mayoreo' if role == 'vendedor' and whs else meta.get('chain', 'Tienda')
                b = {'RecordTypeId': c['rt']['visit'], 'AccountId': aid, 'PlaceId': rs, 'Status': status,
                     'PlannedVisitStartTime': start.isoformat() + 'Z', 'PlannedVisitEndTime': (start + datetime.timedelta(hours=1)).isoformat() + 'Z',
                     'cgcloud__Visit_Template__c': c['visit_tpl'], 'OwnerId': uid, 'cgcloud__Responsible__c': uid, 'cgcloud__Accountable__c': uid,
                     'cgcloud__Subject__c': f"{meta['name']} | {meta.get('street') or meta.get('city') or ''} ({fmt}) {rubro} / {'Merchandising' if role == 'promotor' else 'Ventas'}"[:255]}
                if status == 'Completed':
                    b['ActualVisitStartTime'] = (start + datetime.timedelta(minutes=5)).isoformat() + 'Z'
                    b['ActualVisitEndTime'] = (start + datetime.timedelta(minutes=50)).isoformat() + 'Z'
                try:
                    vid = self.ins('Visit', b, f'{pname} {meta["name"]} {start.date()}')
                except SfError as e:
                    self.errors.append(f'Visit {pname}: {e}')
                    continue
                self.visit_rows.append({'id': vid, 'person': pname, 'role': role, 'status': status, 'date': start.date().isoformat(), 'account': meta['name'], 'acc_id': aid})
                for jt in (['Precio', 'Frentes'] if role == 'promotor' else ['Precio']):
                    pk, pid = self.rnd.choice(prods)
                    jb = {'cgcloud__Visit__c': vid, 'cgcloud__Job_Definition_Template__c': c['job'][jt], 'cgcloud__Product__c': pid}
                    if status == 'Completed':
                        fx = float(self.spec['brand'].get('fx') or 1)  # precio de góndola en MONEDA LOCAL; price_usd ya es el de góndola convertido
                        jb['cgcloud__Value__c'] = str(round(self.price[pk] * fx * self.rnd.uniform(0.95, 1.08))) if jt == 'Precio' else str(self.rnd.choice([2, 3, 4, 6]))
                        jb['cgcloud__Done__c'] = True
                    jobs_body.append(jb)
                    jobs_lab.append(f'{jt} {pk}')
        self.ins_many('cgcloud__Visit_Job__c', jobs_body, jobs_lab)
        photo = self.spec.get('gondola_photo')
        if photo and os.path.exists(photo):
            done = [r for r in self.visit_rows if r['acc_id'] == self.anchor and r['status'] == 'Completed'] or [r for r in self.visit_rows if r['status'] == 'Completed']
            if done:
                self.track('ContentDocument', self.o.upload(open(photo, 'rb').read(), f'Góndola {self.brand}', os.path.basename(photo), [done[-1]['id']]), 'foto góndola')
        self.man['ids']['visits'] = [r['id'] for r in self.visit_rows]

    def forecast(self):
        fc, c, o = self.spec.get('forecast') or {}, self.c, self.o
        if not fc.get('enabled'):
            return
        if not c.get('fc_group') or o.desc('AdvAccountForecastFact') is None:
            self.warn.append('Advanced Account Forecast no disponible: forecast omitido')
            return
        dev = 'Pronostico_' + re.sub(r'\W', '_', self.slug)[:30]
        try:
            sid = self.ins('AdvAccountForecastSet', {'DeveloperName': dev, 'MasterLabel': f'Pronostico {self.brand}'[:80], 'ForecastSetName': f'Pronóstico {self.brand}'[:80],
                                                     'ForecastPeriodGroupId': c['fc_group'], 'ForecastFactObjectName': 'AdvAccountForecastFact', 'Status': 'Active',
                                                     'Language': 'es', 'CalculationFrequency': 'Monthly', 'AccountFieldName': 'AccountId', 'PeriodFieldName': 'PeriodId',
                                                     'ForecastQuantityFieldName': 'ForecastedQuantity', 'ForecastRevenueFieldName': 'ForecastedRevenue',
                                                     'RolloverFrequency': 'Monthly', 'ForecastSetFieldName': 'AdvAcctForecastSetPartnerId', 'ForecastStatusFieldName': 'Status',
                                                     'Description': f'Pronóstico sell-in / sell-out por zona y cadena - demo {self.brand}'}, dev)
        except SfError as e:
            self.errors.append(f'Forecast set: {e}')
            return
        # Sin periodo de ajuste (AdvAcctForecastAdjPeriod) el forecast avanzado no deja editar medidas:
        # "No puede actualizar ninguna medida para la previsión porque el periodo de ajuste no está abierto".
        for prof in o.q("SELECT Id FROM Profile WHERE Name IN ('Administrador del sistema', 'System Administrator', 'CGCloud_User_Profile')"):
            try:
                self.ins('AdvAcctForecastAdjPeriod', {'AdvAccountForecastSetId': sid, 'ProfileId': prof['Id'], 'AdjustmentDayCount': 31,
                                                      'StartDay': 1, 'Frequency': 'Month'}, f"ajuste {prof['Id']}")
            except SfError as e:
                self.warn.append(f'periodo de ajuste del forecast: {e}')
        # Sin dimensión Producto ni medidas en el set, la pantalla "Previsión avanzada" queda plana (solo "Cantidad/Ingresos
        # pronosticados" sin producto). Se copian de un set que ya las tenga (el de Reynera) a este set.
        try:
            tpl = o.q1("SELECT AdvAccountForecastSetId FROM AdvAcctForecastMeasureDef WHERE AdvAccountForecastSetId != '" + sid + "' AND AdvAccountForecastSetId IN (SELECT Id FROM AdvAccountForecastSet WHERE ForecastFactObjectName='AdvAccountForecastFact') LIMIT 1")
            if tpl:
                ts = tpl['AdvAccountForecastSetId']
                for d in o.q(f"SELECT AdvAcctForecastDimName, HierarchySequenceNumber, AdvAcctForecastDimSourceId, DimensionFieldName FROM AdvAcctForecastDimension WHERE AdvAcctForecastSetId='{ts}'"):
                    self.ins('AdvAcctForecastDimension', {**{k: v for k, v in d.items() if k != 'attributes'}, 'AdvAcctForecastSetId': sid}, 'dimensión Producto')
                for m in o.q(f"SELECT AdvAcctForecastMeasureDefName, ForecastMeasureType, ForecastMeasureName, ForecastDataMeasureName, AggregationType, ComputationMethod, IsAdjustmentTracked FROM AdvAcctForecastMeasureDef WHERE AdvAccountForecastSetId='{ts}'"):
                    self.ins('AdvAcctForecastMeasureDef', {**{k: v for k, v in m.items() if k != 'attributes'}, 'AdvAccountForecastSetId': sid}, m['AdvAcctForecastMeasureDefName'])
            else:
                self.warn.append('forecast: no hay set de referencia con mediciones; la pantalla quedará plana')
        except SfError as e:
            self.warn.append(f'mediciones/dimensión del forecast: {e}')
        months = [month_add(TODAY.replace(day=1), k) for k in range(-fc.get('months_back', 6), fc.get('months_fwd', 6))]
        per = {r['StartDate']: r['Id'] for r in o.q(f"SELECT Id, StartDate FROM Period WHERE Type='Month' AND StartDate >= {months[0].isoformat()} AND StartDate <= {months[-1].isoformat()}")}
        ff = o.desc('AdvAccountForecastFact')
        custom = {k for k in ('Objetivo__c', 'Sell_Out_Pronostico__c', 'Sell_Out_Real__c', 'Uplift_Promocion__c', 'Mes__c') if k in ff}
        base = fc.get('base_units') or {}
        facts, labs = [], []
        self.fc_partner = {}
        short = lambda s, n: (s[:n] + '…') if len(s) > n else s
        for key, aid in self.store.items():
            meta = self.store_meta[key]
            try:
                partner = self.ins('AdvAcctForecastSetPartner', {'Name': f"Pronóstico {self.brand} - {meta['name']}"[:80], 'AdvAccountForecastSetId': sid, 'AccountId': aid}, meta['name'])
                self.fc_partner[key] = partner
            except SfError as e:
                self.errors.append(f'Forecast partner {meta["name"]}: {e}')
                continue
            for pk, pid in self.prod.items():
                bu = base.get(pk) or max(40, int(2400 / max(self.price[pk], 0.5)))
                bu = int(bu * self.rnd.uniform(0.7, 1.3))
                for m in months:
                    if m.isoformat() not in per:
                        continue
                    season = 1 + 0.12 * (m.month in (11, 12)) - 0.08 * (m.month in (1, 2))
                    uplift = 0
                    for p in self.promos:
                        if p and aid in p['stores'] and p['from'] <= month_add(m, 1).isoformat() and p['thru'] >= m.isoformat() and (pid in p['products'] or p['products'] & set(self.lines)):
                            uplift = max(uplift, self.rnd.choice([10, 15, 20]))
                    units = int(bu * season * (1 + uplift / 100))
                    past = m < TODAY.replace(day=1)
                    b = {'Name': f"{short(meta['name'], 30)} · {short(self.spec['products'][[p['key'] for p in self.spec['products']].index(pk)]['name'], 28)} · {MESES[m.month - 1]} {m.year}",
                         'AccountId': aid, 'ProductId': pid, 'PeriodId': per[m.isoformat()], 'AdvAcctForecastSetPartnerId': partner,
                         'ForecastedQuantity': units, 'ForecastedRevenue': round(units * self.price[pk], 2)}
                    if past:
                        sell_in = int(units * self.rnd.uniform(0.9, 1.08))
                        b.update({'OrderQuantity': sell_in, 'OrderRevenue': round(sell_in * self.price[pk], 2),
                                  'LastYearOrderQuantity': int(sell_in * 0.9), 'LastYearOrderRevenue': round(sell_in * 0.9 * self.price[pk], 2)})
                    if 'Mes__c' in custom:
                        b['Mes__c'] = m.isoformat()
                    if 'Objetivo__c' in custom:
                        b['Objetivo__c'] = round(units * self.price[pk] * self.rnd.uniform(0.95, 1.1), 0)
                    if 'Sell_Out_Pronostico__c' in custom:
                        b['Sell_Out_Pronostico__c'] = int(units * 0.97)
                    if 'Sell_Out_Real__c' in custom and past:
                        b['Sell_Out_Real__c'] = int(units * self.rnd.uniform(0.85, 1.02))
                    if 'Uplift_Promocion__c' in custom:
                        b['Uplift_Promocion__c'] = uplift
                    facts.append(b)
                    labs.append(b['Name'])
        self.ins_many('AdvAccountForecastFact', facts, labs)
        self.man['ids']['forecast_set'] = sid
        self.man['ids']['forecast_partners'] = {self.store_meta[k]['name']: v for k, v in self.fc_partner.items()}
        self.forecast_stories(fc.get('stories') or [])

    def forecast_stories(self, stories):
        """Historias como en Reynera. 'catalog': altas (add) sin venta hasta el mes pasado y con uplift desde este mes,
        bajas (remove) con forecast 0 desde el mes que viene (queda brecha). 'credit_block': mes pasado sin pedidos,
        este mes con forecast 0."""
        c0 = TODAY.replace(day=1)
        prev, cur, nxt, q = (month_add(c0, -1).isoformat(), c0.isoformat(), month_add(c0, 1).isoformat(), month_add(c0, 3).isoformat())
        F = 'Id, ProductId, Mes__c, ForecastedQuantity, ForecastedRevenue, Sell_Out_Pronostico__c, Sell_Out_Real__c'
        ups = []
        for st in stories:
            part = self.fc_partner.get(st.get('store'))
            if not part:
                self.warn.append(f'historia de forecast: tienda "{st.get("store")}" sin partner')
                continue
            add = {self.prod[k] for k in st.get('add', []) if k in self.prod}
            rem = {self.prod[k] for k in st.get('remove', []) if k in self.prod}
            for r in self.o.q(f"SELECT {F} FROM AdvAccountForecastFact WHERE AdvAcctForecastSetPartnerId='{part}'"):
                m, b = r['Mes__c'], {'Id': r['Id']}
                if st['type'] == 'catalog' and r['ProductId'] in add and m < cur:
                    b.update(ForecastedQuantity=None, ForecastedRevenue=None, Objetivo__c=0, Sell_Out_Pronostico__c=None,
                             Sell_Out_Real__c=0, OrderRevenue=0, OrderQuantity=0)
                elif st['type'] == 'catalog' and r['ProductId'] in add:
                    k = 1.6 if m < q else 1.25
                    b.update(ForecastedQuantity=round((r['ForecastedQuantity'] or 0) * k), ForecastedRevenue=round((r['ForecastedRevenue'] or 0) * k, 2),
                             Sell_Out_Pronostico__c=round((r['Sell_Out_Pronostico__c'] or 0) * k), Uplift_Promocion__c=60 if k > 1.5 else 25)
                elif st['type'] == 'catalog' and r['ProductId'] in rem and m >= nxt:
                    b.update(ForecastedQuantity=0, ForecastedRevenue=0, Sell_Out_Pronostico__c=0)
                elif st['type'] == 'credit_block' and m == prev:
                    b.update(OrderRevenue=0, OrderQuantity=0, ForecastedQuantity=None, ForecastedRevenue=None,
                             Sell_Out_Real__c=round((r['Sell_Out_Real__c'] or 0) * 0.65))
                elif st['type'] == 'credit_block' and m == cur:
                    b.update(ForecastedQuantity=0, ForecastedRevenue=0, Sell_Out_Pronostico__c=round((r['Sell_Out_Pronostico__c'] or 0) * 0.4))
                else:
                    continue
                ups.append(b)
        for i in range(0, len(ups), 200):
            res = self.o.call('PATCH', '/composite/sobjects', {'allOrNone': False, 'records': [dict(x, attributes={'type': 'AdvAccountForecastFact'}) for x in ups[i:i + 200]]})
            for x in (res if isinstance(res, list) else []):
                if not x.get('success'):
                    self.errors.append(f"historia forecast: {x.get('errors')}")

    def forecast_dashboard(self):
        """Report type + carpetas + 2 reportes + dashboard propios, filtrados por el set de la demo.
        AdvAccountForecastFact es compartido: sin el filtro por partner los dashboards de las demos se mezclan."""
        o, fc = self.o, self.spec.get('forecast') or {}
        if not fc.get('enabled') or not self.man['ids'].get('forecast_set') or fc.get('dashboard') is False:
            return
        tdash = o.q1(f"SELECT Id FROM Dashboard WHERE Title='{FC_TEMPLATE['dashboard']}'")
        treps = {x['Name']: x['Id'] for x in o.q(f"SELECT Id, Name FROM Report WHERE FolderName='{FC_TEMPLATE['folder']}'")}
        if not tdash or not all(n in treps for n in FC_TEMPLATE['reports']):
            self.warn.append('Template del dashboard de forecast (Reynera) no encontrado: dashboard omitido')
            return
        dev = 'Pronostico_' + re.sub(r'\W', '_', self.brand)[:25]
        label = f'Pronóstico {self.brand}'
        cols = ['Name', 'Mes__c', 'Venta_Estimada__c', 'Objetivo__c', 'Brecha__c', 'ForecastedRevenue', 'OrderRevenue', 'ForecastedQuantity', 'OrderQuantity',
                'Sell_Out_Real__c', 'Sell_Out_Pronostico__c', 'Uplift_Promocion__c', 'Account.Name', 'Account.Zona__c', 'Product.Name', 'AdvAcctForecastSetPartner.Name']
        body = ''.join(f'        <columns>\n            <checkedByDefault>{"true" if c in cols[:5] else "false"}</checkedByDefault>\n'
                       f'            <field>{c}</field>\n            <table>AdvAccountForecastFact</table>\n        </columns>\n' for c in cols)
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<ReportType xmlns="http://soap.sforce.com/2006/04/metadata">\n'
               '    <baseObject>AdvAccountForecastFact</baseObject>\n    <category>other</category>\n    <deployed>true</deployed>\n'
               f'    <description>Pronóstico sell-in / sell-out por zona y cadena - demo {self.brand}.</description>\n    <label>{label}</label>\n'
               f'    <sections>\n{body}        <masterLabel>Pronóstico</masterLabel>\n    </sections>\n</ReportType>\n')
        proj = os.path.join(os.path.dirname(self.manifest_path), f'md_{self.slug}')
        rtd = os.path.join(proj, 'force-app', 'main', 'default', 'reportTypes')
        os.makedirs(rtd, exist_ok=True)
        open(os.path.join(proj, 'sfdx-project.json'), 'w').write('{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"62.0"}')
        open(os.path.join(rtd, f'{dev}.reportType-meta.xml'), 'w', encoding='utf-8').write(xml)
        r = subprocess.run(f'sf project deploy start -o "{self.a.org}" -m "ReportType:{dev}" --json', shell=True, cwd=proj, capture_output=True, text=True, encoding='utf-8')
        if '"status": 0' not in (r.stdout or ''):
            self.errors.append(f'deploy report type {dev}: {(r.stdout or r.stderr)[-400:]}')
            return
        self.track('ReportType', dev, label)
        fids = {}
        for typ in ('report', 'dashboard'):
            ex = o.q1(f"SELECT Id FROM Folder WHERE DeveloperName='{dev}' AND Type='{typ.capitalize()}'")
            fids[typ] = ex['Id'] if ex else self.track('Folder', o.call('POST', '/folders', {'label': label, 'name': dev, 'type': typ})['id'], f'{typ} {label}')
        filt = {'column': 'AdvAccountForecastFact.AdvAcctForecastSetPartner.Name__lookup', 'filterType': 'fieldValue', 'isRunPageEditable': False,
                'operator': 'startsWith', 'value': f'Pronóstico {self.brand}'}
        rmap = {}
        for n in FC_TEMPLATE['reports']:
            m = o.call('GET', f'/analytics/reports/{treps[n]}/describe')['reportMetadata']
            keep = {k: m[k] for k in ('aggregates', 'detailColumns', 'groupingsDown', 'groupingsAcross', 'reportFormat', 'standardDateFilter', 'showGrandTotal',
                                      'showSubtotals', 'hasDetailRows', 'chart', 'sortBy', 'scope') if m.get(k) is not None}
            keep.update(name=n, reportType={'type': f'{dev}__c'}, folderId=fids['report'],
                        reportFilters=[f for f in m['reportFilters'] if 'AdvAcctForecastSetPartner' not in f['column']] + [filt])
            res = o.call('POST', '/analytics/reports', {'reportMetadata': keep})
            if isinstance(res, list):
                self.errors.append(f'reporte {n}: {o.err(res)}')
                return
            rmap[treps[n]] = self.track('Report', res['reportMetadata']['id'], n)
        res = o.call('POST', f"/analytics/dashboards?cloneId={tdash['Id']}", {'name': f'{label} por zona', 'folderId': fids['dashboard']})
        if isinstance(res, list):
            self.errors.append(f'dashboard: {o.err(res)}')
            return
        did = self.track('Dashboard', res['attributes']['dashboardId'] if 'attributes' in res else res['id'], f'{label} por zona')
        dd = o.call('GET', f'/analytics/dashboards/{did}/describe')
        comps = [dict({k: v for k, v in c.items() if k in ('id', 'header', 'title', 'footer', 'properties', 'type')}, reportId=rmap.get(c['reportId'], c['reportId']))
                 for c in dd['components']]
        res = o.call('PATCH', f'/analytics/dashboards/{did}', {'name': f'{label} por zona', 'folderId': fids['dashboard'], 'components': comps, 'layout': dd.get('layout')})
        if isinstance(res, list):
            self.errors.append(f'dashboard componentes: {o.err(res)}')
        o.call('PUT', f'/analytics/dashboards/{did}', {})
        self.man['ids']['forecast_dashboard'] = did

    def load_existing(self):
        """Modo --extras-only: retoma una demo ya creada (manifiesto + spec) sin volver a crear nada."""
        self.man = json.load(open(self.manifest_path, encoding='utf-8'))
        ids = self.man['ids']
        self.prod, self.store, self.anchor = ids['products'], ids['stores'], ids['anchor']
        self.price = {p['key']: float(p['price_usd']) for p in self.spec['products']}
        self.store_meta = {st['key']: dict(st, chain=ch['name'], domain=ch.get('domain')) for ch in self.spec['chains'] for st in ch['stores']}
        self.sales_ids = {}

    def extras(self):
        """Datos de la cuenta ancla que completan la ficha 360 en la app: activos, PDV, casos, pedidos CG e invitaciones de encuesta.
        Las RESPUESTAS de encuesta (SurveyResponse / SurveyQuestionResponse) no son creables por API: solo se generan al responder desde el enlace."""
        ex = self.spec.get('extras') or {}
        if not ex:
            return
        o, c, acc = self.o, self.c, self.anchor
        sp = self.spec.get('sales') or {}
        out = self.man['ids'].setdefault('extras', {})
        done_blocks = out.setdefault('done', [])
        if not getattr(self, 'contact_ids', None):
            em = {x['Email']: x['Id'] for x in o.q(f"SELECT Id, Email FROM Contact WHERE AccountId='{acc}'")}
            self.contact_ids = [em.get(ct.get('Email')) for ct in sp.get('contacts', [])]
        cid = lambda i: self.contact_ids[i] if i is not None and i < len(self.contact_ids) else None
        me = (c.get('viewers') or [c['me']])[0]   # usuario de la app (Mario crep@ en cg2)
        pack = {p['key']: int(p.get('pack', 6)) for p in self.spec['products']}
        # --- activos (exhibidores / equipos de la marca en la tienda)
        rta = o.q1("SELECT Id FROM RecordType WHERE SobjectType='Asset' AND DeveloperName='Asset_Custom'")
        assets = out.get('asset_map', {})
        for a in ([] if 'assets' in done_blocks else ex.get('assets', [])):
            b = {'Name': a['name'][:255], 'AccountId': acc, 'SerialNumber': a.get('serial'), 'Status': a.get('status', 'Installed'),
                 'InstallDate': d(a.get('install_days', -120)), 'PurchaseDate': d(a.get('install_days', -120) - 14), 'Price': a.get('price_usd'),
                 'ContactId': cid(a.get('contact')), 'RecordTypeId': rta and rta['Id']}
            assets[a['key']] = self.ins('Asset', {k: v for k, v in b.items() if v is not None}, a['name'])
        if 'assets' not in done_blocks:
            out['assets'], out['asset_map'] = list(assets.values()), assets
            done_blocks.append('assets')
        # --- PDV (cgcloud__POS__c): puntos de exhibición de la cuenta
        out.setdefault('pos', [])
        for pv in ([] if 'pos' in done_blocks else ex.get('pos', [])):
            tpl = self.by_name('cgcloud__POS_Template__c', pv.get('template', 'Snacks Shelf'))
            if tpl:
                out['pos'].append(self.ins('cgcloud__POS__c', {'cgcloud__Account__c': acc, 'cgcloud__Description_Language_1__c': pv['description'],
                                                               'cgcloud__POS_Template__c': tpl, 'cgcloud__Valid_From__c': d(-180), 'cgcloud__Valid_Thru__c': FAR}, pv['description']))
        if 'pos' not in done_blocks:
            done_blocks.append('pos')
        # --- casos
        bh = o.q1("SELECT Id FROM BusinessHours WHERE IsDefault=true")
        rtc = o.q1("SELECT Id FROM RecordType WHERE SobjectType='Case' AND DeveloperName='SDO_Service_Case'")
        cases = out.get('case_ids', [])
        for cs in ([] if 'cases' in done_blocks else ex.get('cases', [])):
            b = {'AccountId': acc, 'ContactId': cid(cs.get('contact')), 'Subject': cs['subject'], 'Description': cs.get('description'),
                 'Priority': cs.get('priority', 'Medium'), 'Origin': cs.get('origin', 'Phone'), 'Status': cs.get('status', 'New'), 'Type': cs.get('type'),
                 'BusinessHoursId': bh and bh['Id'], 'AssetId': assets.get(cs.get('asset')), 'RecordTypeId': rtc and rtc['Id']}
            try:
                cases.append(self.ins('Case', {k: v for k, v in b.items() if v is not None}, cs['subject'][:60]))
            except SfError as e:
                self.errors.append(f'Case "{cs["subject"][:40]}": {e}')
                cases.append(None)
        if 'cases' not in done_blocks:
            out['case_ids'], out['cases'] = cases, [x for x in cases if x]
            done_blocks.append('cases')
        # --- pedidos CG (Pedidos del Cliente) con sus líneas
        tpl = self.by_name('cgcloud__Order_Template__c', 'Direct')
        sch = self.by_name('cgcloud__CP_Calculation_Schema__c', '1003')
        oit = self.by_name('cgcloud__Order_Item_Template__c', 'Standard')
        done = [v['Id'] for v in o.q(f"SELECT Id FROM Visit WHERE AccountId='{acc}' AND Status='Completed' ORDER BY PlannedVisitStartTime")]
        tax = TAX.get(self.spec['brand'].get('country', 'MX'), 1.16)
        out.setdefault('orders', [])
        for n, od in ([] if 'orders' in done_blocks else enumerate(ex.get('orders', []), 1)):
            lines = [(l['product'], l['qty'], round(self.price[l['product']] * pack[l['product']], 2)) for l in od['lines']]
            net = round(sum(q * pr for _, q, pr in lines), 2)
            gross = round(net * tax, 2)
            day = d(od.get('days', -7))
            b = {'cgcloud__Order_Account__c': acc, 'cgcloud__Payer__c': acc, 'cgcloud__Delivery_Recipient__c': acc, 'cgcloud__Bill_Recipient_Account__c': acc,
                 'cgcloud__Order_Template__c': tpl, 'cgcloud__Calculation_Schema__c': sch, 'cgcloud__Document_Type__c': 'OrderEntry', 'cgcloud__Phase__c': od.get('phase', 'Initial'),
                 'cgcloud__Calculation_Status__c': str(od.get('calc', 1)), 'cgcloud__Currency__c': 'USD', 'cgcloud__Payment__c': od.get('payment', 'Debit'),
                 'cgcloud__Order_Date__c': day, 'cgcloud__Initiation_Date__c': day, 'cgcloud__Pricing_Date__c': day, 'cgcloud__Delivery_Date__c': d(od.get('days', -7) + od.get('delivery_days', 4)),
                 'cgcloud__Accountable__c': me, 'cgcloud__Responsible__c': me, 'cgcloud__Distribution_Relevant__c': True, 'cgcloud__Print_Status__c': 'NotPrinted',
                 'cgcloud__Warehouse__c': 'NA',   # Release_Platform y Workflow los copia el Order Template: no son escribibles
                 'cgcloud__Order_Id__c': f"OE{self.slug.replace('-', '')[:6]}{n:04d}", 'cgcloud__Merchandise_Value_Receipt__c': net,
                 'cgcloud__Total_Value__c': net, 'cgcloud__Value__c': net, 'cgcloud__Gross_Total_Value__c': gross, 'cgcloud__Gross_Total_Value_Receipt__c': gross,
                 'cgcloud__Visit__c': done[od['visit']] if od.get('visit') is not None and od['visit'] < len(done) else None}
            try:
                oid = self.ins('cgcloud__Order__c', {k: v for k, v in b.items() if v is not None}, f'pedido {n}')
            except SfError as e:
                self.errors.append(f'Pedido {n}: {e}')
                continue
            out['orders'].append(oid)
            self.ins_many('cgcloud__Order_Item__c', [{'cgcloud__Order__c': oid, 'cgcloud__Product__c': self.prod[k], 'cgcloud__Quantity__c': q, 'cgcloud__UoM__c': 'SalesUnit',
                                                      'cgcloud__Base_Price__c': pr, 'cgcloud__Base_Price_Receipt__c': pr, 'cgcloud__Value__c': round(q * pr, 2),
                                                      'cgcloud__Value_Receipt__c': round(q * pr, 2), 'cgcloud__Gross_Value_Receipt__c': round(q * pr * tax, 2),
                                                      'cgcloud__Listed__c': True, 'cgcloud__Erp_Id__c': str(10 * (i + 1)), 'cgcloud__Order_Item_Template__c': oit}
                                                     for i, (k, q, pr) in enumerate(lines)], [f'pedido {n} {k}' for k, _, _ in lines])
        if 'orders' not in done_blocks and len(out['orders']) == len(ex.get('orders', [])):
            done_blocks.append('orders')
        # --- invitaciones de encuesta (+ SurveySubject hacia la cuenta o el caso). Piden un sitio de Experience Cloud.
        out.setdefault('invitations', [])
        site = o.q1(f"SELECT Id FROM Network WHERE Name='{ex.get('survey_site', 'SDO - Consumer')}' AND Status='Live'")
        if ex.get('surveys') and not site:
            self.errors.append('Sitio de Experience Cloud para encuestas no encontrado (extras.survey_site)')
        for sv in ([] if 'surveys' in done_blocks or not site else ex.get('surveys', [])):
            s = o.q1(f"SELECT Id FROM Survey WHERE Name='{sv['survey']}'")
            if not s:
                self.errors.append(f'Survey "{sv["survey"]}" no existe')
                continue
            case = cases[sv['case']] if sv.get('case') is not None and sv['case'] < len(cases) else None
            b = {'Name': sv['name'][:80], 'SurveyId': s['Id'], 'ParticipantId': cid(sv.get('contact')), 'OptionsAllowParticipantAccessTheirResponse': False,
                 'OptionsCollectAnonymousResponse': False, 'OptionsAllowGuestUserResponse': True, 'Case__c': case, 'CommunityId': site['Id']}
            try:
                inv = self.ins('SurveyInvitation', {k: v for k, v in b.items() if v is not None}, sv['name'][:60])
                self.ins('SurveySubject', {'Name': sv['name'][:80], 'ParentId': inv, 'SubjectId': case or acc}, 'sujeto ' + sv['name'][:50])
                out['invitations'].append(inv)
            except SfError as e:
                self.errors.append(f'Invitación "{sv["name"][:40]}": {e}')
        if 'surveys' not in done_blocks and site and len(out['invitations']) == len(ex.get('surveys', [])):
            done_blocks.append('surveys')
        json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # ------------------------------------------------------------ cierre
    def replicate(self, target):
        if not os.path.exists(os.path.join(SALES_SKILL, 'replicate_to_coworker.py')):
            self.warn.append('replicate_to_coworker.py (skill pc-crm-salesforce-demo-sales) no encontrado: copia omitida')
            return
        sys.path.insert(0, SALES_SKILL)
        import replicate_to_coworker as rep
        s_org, t_org = rep.Org(self.a.org), rep.Org(target)
        name = self.store_meta[self.spec['anchor']]['name']
        ex_acc = t_org.q("SELECT Id FROM Account WHERE Name='" + name.replace("'", "\\'") + "'")
        if ex_acc:
            self.warn.append(f'Ya existe "{name}" en {target}: no se vuelve a copiar; se completan historia y datos de Cowork')
            t = Org(target)
            self.man.setdefault('coworker', [])
            self.cowork_history(t, ex_acc[0]['Id'])
            self.replicate_cowork_extras(t, ex_acc[0]['Id'])
            return
        r = rep.Replicator(s_org, t_org, False)
        r.run(self.anchor, self.sales_ids.get('lead'), '')
        mp = r.map
        errs = [x for x in r.report if x[2] == 'ERROR']
        for e in errs:
            self.warn.append(f'copia {target}: {e[0]} {e[1]} {e[3][:120]}')
        t = Org(target)
        self.man['coworker_org'] = target
        cw = [v for v in mp.values() if isinstance(v, str) and len(v) in (15, 18)]
        for obj, label, tid, note in r.report:
            if obj == 'Product2' and note == 'created' and isinstance(tid, str):
                cw.insert(0, tid)
            if obj == 'File' and isinstance(tid, str) and tid.startswith('068'):
                doc = t.q1(f"SELECT ContentDocumentId FROM ContentVersion WHERE Id='{tid}'")
                if doc:
                    cw.append(doc['ContentDocumentId'])
        self.man['coworker'] = cw
        json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        self.replicate_sellout(t, mp.get(self.anchor), mp)
        self.cowork_history(t, mp.get(self.anchor))
        self.replicate_cowork_extras(t, mp.get(self.anchor))
        self.man['coworker_links'] = {'Cuenta': f"{t.light}/lightning/r/Account/{mp.get(self.anchor)}/view"}
        json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    def replicate_sellout(self, t, tacc, mp=None):
        """Sell-out mensual de la cuenta ancla en coworker (objeto Sell_Out_Mensual__c de la demo Reynera), si existe.
        Se puede correr solo (mp vacío) sobre una copia ya hecha: busca los productos por nombre."""
        mp = mp or {}
        if t.desc('Sell_Out_Mensual__c') and self.spec.get('forecast', {}).get('enabled'):
            rows = self.o.q(f"SELECT ProductId, Product.Name, Mes__c, Sell_Out_Real__c, ForecastedRevenue, ForecastedQuantity FROM AdvAccountForecastFact WHERE AccountId='{self.anchor}' AND Sell_Out_Real__c != null")
            bodies = []
            for r_ in rows:
                tp = mp.get(r_['ProductId']) or (t.q1("SELECT Id FROM Product2 WHERE Name='" + r_['Product']['Name'].replace("'", "\\'") + "' LIMIT 1") or {}).get('Id')
                if not tp:
                    tp = t.insert('Product2', {'Name': r_['Product']['Name'], 'IsActive': True})
                    self.man['coworker'].append(tp)
                q = r_['Sell_Out_Real__c'] or 0
                # precio unitario: del forecast; si el mes no tiene (crédito bloqueado) el de lista del producto
                unit = (r_['ForecastedRevenue'] / r_['ForecastedQuantity']) if r_.get('ForecastedQuantity') and r_.get('ForecastedRevenue') \
                    else next((self.price[k] for k, i in self.prod.items() if i == r_['ProductId']), 0)
                bodies.append({'Cuenta__c': tacc, 'Producto__c': tp, 'Mes__c': r_['Mes__c'], 'Piezas_Vendidas__c': q,
                               'Venta_Sell_Out__c': round(unit * q, 2),
                               'Inventario_Tienda__c': int(q * self.rnd.uniform(0.2, 0.9)), 'Fuente__c': 'Pavis'})
            if tacc and bodies:
                for rid, err in t.insert_many('Sell_Out_Mensual__c', bodies):
                    if rid:
                        self.man['coworker'].append(rid)
                    else:
                        self.warn.append(f'Sell_Out_Mensual__c: {err}')

    def cowork_history(self, t, tacc):
        """Cowork responde SIEMPRE las 4 preguntas tipo de la guía (crédito / ¿libero el pedido?, qué se queda sin stock,
        sell-in de 6 meses por producto, top 3 vendidos). Eso exige datos en coworker aunque el spec no tenga forecast:
          - Sell_Out_Mensual__c de 6 meses por SKU con historias (1 quiebre, 1 bajo, 2 sobreinventario) y ranking claro de más vendidos;
          - 6 pedidos Activated (sell-in, uno por mes, día 5) con los mismos SKU y precios del pricebook.
        Si ya hay sell-out de la cuenta (viene del forecast) no lo pisa. Idempotente por cuenta."""
        if not tacc:
            return
        has_obj = bool(t.desc('Sell_Out_Mensual__c'))   # sin el objeto (org nueva) se carga igual el sell-in y el inventario; el sell-out se completa al reintentar
        self.cw_last = {}
        today = datetime.date.today()
        months = [month_add(today.replace(day=1), -i) for i in range(5, -1, -1)]
        pb = t.q1("SELECT Id FROM Pricebook2 WHERE IsStandard=true")['Id']
        prods = {}
        for p in self.spec['products']:
            nm = p['name'].replace("'", "\\'")
            row = t.q1(f"SELECT Id FROM Product2 WHERE Name='{nm}' AND IsActive=true LIMIT 1")
            pid = row['Id'] if row else t.insert('Product2', {'Name': p['name'], 'IsActive': True, 'Family': p.get('family')})
            if not row:
                self.man['coworker'].append(pid)
            pe = t.q1(f"SELECT Id, UnitPrice FROM PricebookEntry WHERE Product2Id='{pid}' AND Pricebook2Id='{pb}' LIMIT 1")
            if not pe:
                peid = t.insert('PricebookEntry', {'Pricebook2Id': pb, 'Product2Id': pid, 'UnitPrice': float(p['price_usd']), 'IsActive': True})
                self.man['coworker'].append(peid)
                pe = {'Id': peid, 'UnitPrice': float(p['price_usd'])}
            prods[p['key']] = (pid, pe['Id'], pe['UnitPrice'])
        keys = [p['key'] for p in self.spec['products']]
        base = {k: max(40, int(900 * (1 - 0.07 * i))) for i, k in enumerate(keys)}   # el orden del spec = ranking de ventas
        story = {}
        if len(keys) >= 6:
            story = {keys[2]: 'quiebre', keys[4]: 'bajo', keys[-1]: 'sobre', keys[-2]: 'sobre'}
        has_so = t.q1(f"SELECT Id FROM Sell_Out_Mensual__c WHERE Cuenta__c='{tacc}' LIMIT 1") if has_obj else True
        sellin = {}
        so_bodies = []
        for k in keys:
            pid, _, price = prods[k]
            for mi, mes in enumerate(months):
                last = mi == len(months) - 1
                q = int(base[k] * self.rnd.uniform(0.9, 1.1))
                st = story.get(k)
                if st == 'sobre':
                    q = int(q * (1.2 - 0.17 * mi))            # sell-out en baja
                inv = int(q * self.rnd.uniform(1.8, 3.0))
                if st == 'quiebre' and last:
                    q, inv = int(q * 1.3), 0                    # sell-out supera al sell-in, góndola vacía
                if st == 'bajo' and last:
                    inv = int(q * 0.05)
                if st == 'sobre' and last:
                    inv = q * 8                                 # cobertura > 6 meses
                sellin[(k, mi)] = int(q * (0.8 if st == 'quiebre' and last else 1.1)) if st != 'sobre' else int(base[k] * 1.1)
                if last:
                    self.cw_last[pid] = {'Producto__c': pid, 'Inventario_Tienda__c': inv, 'Piezas_Vendidas__c': max(q, 1)}
                so_bodies.append({'Cuenta__c': tacc, 'Producto__c': pid, 'Mes__c': str(mes), 'Piezas_Vendidas__c': max(q, 1),
                                  'Venta_Sell_Out__c': round(price * max(q, 1), 2), 'Inventario_Tienda__c': inv,
                                  'Fuente__c': f"Reporte de sell-out {self.brand} (Pavis)"})
        if not has_so and has_obj:
            for rid, err in t.insert_many('Sell_Out_Mensual__c', so_bodies):
                if rid:
                    self.man['coworker'].append(rid)
                else:
                    self.warn.append(f'Sell_Out_Mensual__c: {err}')
        # sell-in: 6 pedidos Activated (uno por mes, día 5). Se crean en Draft y recién después se activan.
        if any((r.get('Description') or '').startswith('Pedido mensual') for r in t.q(f"SELECT Description FROM Order WHERE AccountId='{tacc}'")):
            return
        for mi, mes in enumerate(months):
            try:
                oid = t.insert('Order', {'AccountId': tacc, 'Pricebook2Id': pb, 'Status': 'Draft', 'EffectiveDate': str(mes.replace(day=5)),
                                         'Description': f'Pedido mensual {self.brand} {mes.strftime("%Y-%m")} (sell-in)'})
                self.man['coworker'].append(oid)
                items = [{'OrderId': oid, 'PricebookEntryId': prods[k][1], 'Product2Id': prods[k][0], 'Quantity': max(sellin[(k, mi)], 1),
                          'UnitPrice': prods[k][2]} for k in keys]
                for rid, err in t.insert_many('OrderItem', items):
                    if rid:
                        self.man['coworker'].append(rid)
                    else:
                        self.warn.append(f'OrderItem sell-in: {err}')
                t.update('Order', oid, {'Status': 'Activated'})
            except SfError as e:
                self.warn.append(f'sell-in {mes}: {str(e)[:150]}')

    def replicate_cowork_extras(self, t, tacc):
        """Lo que Cowork necesita para responder 'crédito / ¿libero el pedido?' y 'qué se queda sin stock / qué sobra':
        crédito en la cuenta, inventario de tienda (Product_Inventory__c), pedido del mes siguiente Draft retenido por
        crédito y 2 tareas. Aprendido con Tucapel (2026-10-15): sin esto Cowork contesta 'no hay registros'. Todo opcional:
        cada pieza se omite si el objeto/campo no existe en la org destino."""
        if not tacc:
            return
        acc_f = t.desc('Account') or {}
        # crédito: del spec si lo trae, si no 60.000 / saldo 91 %
        ex = self.spec.get('cowork', {}) or {}
        limit, bal = ex.get('credito_usd', 60000), ex.get('saldo_usd')
        bal = bal if bal is not None else int(limit * 0.91)
        body = {k: v for k, v in (('CreditLimit__c', limit), ('Credit_Balance__c', bal)) if k in acc_f}
        if body:
            t.update('Account', tacc, body)
        # inventario de tienda: último Inventario_Tienda__c de cada producto
        loc = 'Tienda ' + self.store_meta[self.spec['anchor']]['name']
        if t.desc('Product_Inventory__c') and not t.q1(f"SELECT Id FROM Product_Inventory__c WHERE Location__c='{loc}' LIMIT 1"):
            last = {}
            for r_ in t.q(f"SELECT Producto__c, Mes__c, Inventario_Tienda__c, Piezas_Vendidas__c FROM Sell_Out_Mensual__c WHERE Cuenta__c='{tacc}' ORDER BY Mes__c") if t.desc('Sell_Out_Mensual__c') else []:
                last[r_['Producto__c']] = r_
            if not last:
                last = dict(getattr(self, 'cw_last', {}) or {})   # sin objeto de sell-out: inventario desde las historias calculadas
            bodies = []
            for pid, r_ in last.items():
                inv, sold = r_['Inventario_Tienda__c'] or 0, r_['Piezas_Vendidas__c'] or 0
                cover = inv / sold if sold else 99
                st = 'No Stock' if inv == 0 else ('Low Stock' if cover < 1.5 else 'In Stock')
                msg = ('Gondola vacia: sell-out supera al sell-in. Reposicion urgente.' if st == 'No Stock' else
                       'Cobertura de pocos dias, vigilar reposicion.' if st == 'Low Stock' else
                       'Sobreinventario: cobertura > 6 meses.' if cover > 6 else None)
                b = {'Product__c': pid, 'Location__c': 'Tienda ' + self.store_meta[self.spec['anchor']]['name'], 'Qty_Available__c': inv, 'Status__c': st}
                if msg:
                    b['Message__c'] = msg
                bodies.append(b)
            for rid, err in t.insert_many('Product_Inventory__c', bodies):
                if rid:
                    self.man['coworker'].append(rid)
                else:
                    self.warn.append(f'Product_Inventory__c: {err}')
        # pedido del mes siguiente retenido por crédito (Draft, excede el disponible) + tareas
        if any('RETENIDO' in (r.get('Description') or '') for r in t.q(f"SELECT Description FROM Order WHERE AccountId='{tacc}'")):
            return
        try:
            pb = t.q1("SELECT Id FROM Pricebook2 WHERE IsStandard=true")['Id']
            ids_ = list((getattr(self, 'cw_last', {}) or {}).keys()) or [r_['Producto__c'] for r_ in (t.q(f"SELECT Producto__c FROM Sell_Out_Mensual__c WHERE Cuenta__c='{tacc}'") if t.desc('Sell_Out_Mensual__c') else [])]
            pid_list = "'" + "','".join(ids_ or ['000000000000000']) + "'"
            pbes = t.q(f"SELECT Id, UnitPrice FROM PricebookEntry WHERE Pricebook2Id='{pb}' AND IsActive=true AND Product2Id IN ({pid_list}) LIMIT 8")
            if pbes:
                want = (limit - bal) * 3
                q = max(1, int(want / (sum(p['UnitPrice'] for p in pbes) or 1)))
                nxt = month_add(datetime.date.today().replace(day=3), 1)
                oid = t.insert('Order', {'AccountId': tacc, 'Pricebook2Id': pb, 'Status': 'Draft', 'EffectiveDate': str(nxt),
                                         'Description': 'Pedido del mes siguiente. RETENIDO por credito: excede el credito disponible hasta que se pague la factura vencida.'})
                self.man['coworker'].append(oid)
                for p in pbes:
                    self.man['coworker'].append(t.insert('OrderItem', {'OrderId': oid, 'PricebookEntryId': p['Id'], 'Quantity': q, 'UnitPrice': p['UnitPrice']}))
            today = datetime.date.today()
            for subj, days, prio, desc, st in (
                    ('Cobranza: factura vencida', 1, 'High', 'Factura del ultimo pedido vencida. Hasta que se pague, el pedido del mes siguiente queda retenido por credito.', 'Not Started'),
                    ('Solicitud de ampliacion de linea de credito', 5, 'Normal', 'Compras pidio subir el limite para cubrir la campana. Pendiente de aprobacion de Finanzas.', 'In Progress')):
                self.man['coworker'].append(t.insert('Task', {'WhatId': tacc, 'Subject': subj, 'ActivityDate': str(today + datetime.timedelta(days=days)),
                                                              'Priority': prio, 'Description': desc, 'Status': st}))
        except Exception as e:
            self.warn.append(f'cowork extras (pedido/tareas): {str(e)[:150]}')

    def team_summary(self):
        rows = getattr(self, 'visit_rows', [])
        agg = {}
        for r in rows:
            a = agg.setdefault((r['person'], r['role']), {'Completed': 0, 'Abandoned': 0, 'Planned': 0})
            a[r['status']] = a.get(r['status'], 0) + 1
        print('\n| Persona | Rol | Realizadas | No realizadas | Planificadas | Cumplimiento |\n|---|---|---|---|---|---|')
        for (p, role), a in sorted(agg.items()):
            due = a['Completed'] + a['Abandoned']
            print(f"| {p} | {role} | {a['Completed']} | {a['Abandoned']} | {a['Planned']} | {round(100 * a['Completed'] / due) if due else '-'}% |")

    def links(self):
        L, ids = self.o.light, self.man['ids']
        r = lambda o_, i: f'{L}/lightning/r/{o_}/{i}/view'
        out = {'Cuenta ancla': r('Account', self.anchor), 'Promociones de la cuenta': f'{L}/lightning/r/Account/{self.anchor}/related/cgcloud__Promotions__r/view',
               'Visitas': f'{L}/lightning/o/Visit/home', 'Maps': f'{L}/lightning/n/maps__Maps'}
        for k, o_ in (('lead', 'Lead'), ('opp', 'Opportunity'), ('agreement', 'SalesAgreement'), ('quote', 'Quote'), ('order', 'Order')):
            if (getattr(self, 'sales_ids', {}) or {}).get(k):
                out[o_] = r(o_, self.sales_ids[k])
        for p in getattr(self, 'promos', []):
            if p:
                out[f"Promo {p['template']} — {p['slogan']}"] = r('cgcloud__Promotion__c', p['id'])
        if getattr(self, 'folder', None):
            out['Sales Folder'] = r('cgcloud__Sales_Folder__c', self.folder)
        done = [v for v in getattr(self, 'visit_rows', []) if v['status'] == 'Completed']
        nxt = sorted([v for v in getattr(self, 'visit_rows', []) if v['status'] == 'Planned'], key=lambda v: v['date'])
        if done:
            out['Visita completada'] = r('Visit', done[-1]['id'])
        if nxt:
            out['Próxima visita'] = r('Visit', nxt[0]['id'])
        for n, a in (getattr(self, 'wh', {}) or {}).items():
            out[f'Mayorista {n}'] = r('Account', a)
        if ids.get('forecast_set'):
            out['Forecast set'] = r('AdvAccountForecastSet', ids['forecast_set'])
        for k, v in (ids.get('forecast_partners') or {}).items():
            out[f'Forecast {k}'] = r('AdvAcctForecastSetPartner', v)
        if ids.get('forecast_dashboard'):
            out['Forecast por zonas (dashboard)'] = r('Dashboard', ids['forecast_dashboard'])
        ex = ids.get('extras') or {}
        if ex:
            rels = {x['childSObject'] + '.' + x['field']: x['relationshipName'] for x in self.o.desc_full('Account').get('childRelationships', []) if x.get('relationshipName')}
            for k, lab, key in (('cases', 'Casos', 'Case.AccountId'), ('assets', 'Activos', 'Asset.AccountId'), ('pos', 'PDV', 'cgcloud__POS__c.cgcloud__Account__c'),
                                ('orders', 'Pedidos (Cliente)', 'cgcloud__Order__c.cgcloud__Order_Account__c')):
                if ex.get(k) and rels.get(key):
                    out[lab] = f'{L}/lightning/r/Account/{self.anchor}/related/{rels[key]}/view'
            for n, i in enumerate(ex.get('invitations', []), 1):
                out[f'Invitación de encuesta {n}'] = r('SurveyInvitation', i)
        self.man['links'] = out
        json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('\nLINKS ' + json.dumps(out, ensure_ascii=False, indent=1))

    def visit_data(self):
        """Deja las visitas completadas con datos de verdad, como la de Líder Híper Vespucio (Tucapel): todos los campos de la ficha llenos
        (duración efectiva, semana, geolocalización, índices de distribución/OoS/PSQ, nota, inspección de góndola), 6 tareas de evaluación,
        un pedido estándar activado ligado a la tarea "Place Order" (alimenta lastVisitStorePerformance: ingresos, cantidad, productos),
        un pedido CG con líneas, 8 respuestas de visita (precio y frentes) y 3 archivos del producto (alimentan visitRelatedRecordsPanel).
        Funciona sobre una corrida nueva y sobre una demo ya creada (--visit-data-only)."""
        o, c = self.o, self.c
        ids = self.man['ids']
        vids = ids.get('visits') or []
        if not vids:
            return
        vq = "'" + "','".join(vids) + "'"
        rows = o.q(f"SELECT Id, AccountId, Account.Name, PlaceId, PlannedVisitStartTime, ActualVisitStartTime, ActualVisitEndTime FROM Visit WHERE Id IN ({vq}) AND Status='Completed' ORDER BY PlannedVisitStartTime")
        if not rows:
            return
        brand = self.brand
        keys = [p['key'] for p in self.spec['products']]
        pname = {p['key']: p['name'] for p in self.spec['products']}
        pack = {p['key']: int(p.get('pack', 6)) for p in self.spec['products']}
        meta_by_acc = {self.store[k]: m for k, m in self.store_meta.items()}
        rnd = random.Random(11)
        tax = TAX.get(self.spec['brand'].get('country', 'MX'), 1.16)
        pb = c['std_pb']
        pbe = {r['Product2Id']: r['Id'] for r in o.q(f"SELECT Id, Product2Id FROM PricebookEntry WHERE Pricebook2Id='{pb}' AND IsActive=true AND Product2Id IN ('" + "','".join(self.prod.values()) + "')")}
        me = (c.get('viewers') or [c['me']])[0]
        tpl = self.by_name('cgcloud__Order_Template__c', 'Direct')
        sch = self.by_name('cgcloud__CP_Calculation_Schema__c', '1003')
        oit = self.by_name('cgcloud__Order_Item_Template__c', 'Standard')
        jt = {j['cgcloud__Description_Language_1__c']: j['Id'] for j in o.q("SELECT Id, cgcloud__Description_Language_1__c FROM cgcloud__Job_Definition_Template__c WHERE cgcloud__Description_Language_1__c IN ('Precio', 'Frentes (de producto)')")}
        promo = next((p for p in self.spec.get('promotions', []) if p.get('from_days', 0) <= 0 <= p.get('thru_days', 0)), None)
        task_defs = [('Facing Check', 'PlanogramCheck', True), ('Share of Shelf Check', 'PlanogramCheck', True), ('Out of Stock Check', 'InventoryCheck', True),
                     ('Promotion Check', 'PromotionCheck', False), ('Inventory Check', 'InventoryCheck', False), ('Place Order', 'PlaceOrder', True)]
        done_ids = ids.setdefault('visit_data', [])
        for n, v in enumerate(rows, 1):
            if v['Id'] in done_ids:
                continue
            m = meta_by_acc.get(v['AccountId'], {})
            st = datetime.datetime.strptime(v['ActualVisitStartTime'][:19], '%Y-%m-%dT%H:%M:%S')
            en = datetime.datetime.strptime(v['ActualVisitEndTime'][:19], '%Y-%m-%dT%H:%M:%S')
            pl = datetime.datetime.strptime(v['PlannedVisitStartTime'][:19], '%Y-%m-%dT%H:%M:%S')
            day = st.date()
            ks = rnd.sample(keys, 4)
            lat, lng = m.get('lat'), m.get('lng')
            store = (v.get('Account') or {}).get('Name') or m.get('name', '')
            promo_txt = promo['slogan'] if promo else f'la campaña de {brand}'
            oos = rnd.choice([0, 1, 1])
            b = {'cgcloud__Completed_Date__c': day.isoformat(), 'cgcloud__Creation_Date_and_Time__c': (pl - datetime.timedelta(hours=19)).isoformat() + 'Z',
                 'cgcloud__Week__c': day.isocalendar()[1], 'cgcloud__Duration_Effective__c': round((en - st).total_seconds() / 60),
                 'cgcloud__Distribution_Rate_All__c': round(rnd.uniform(82, 96), 1), 'cgcloud__Distribution_Rate_Focus__c': 100.0,
                 'cgcloud__OOS_Rate_All__c': round(rnd.uniform(4, 12), 1), 'cgcloud__OOS_Rate_Focus__c': 0.0, 'cgcloud__PSQ_Rate__c': round(rnd.uniform(80, 92)),
                 'cgcloud__OOS_Issue__c': float(oos), 'cgcloud__OOS_Issues__c': bool(oos), 'cgcloud__Location_Status__c': 'Ok',
                 'cgcloud__Note__c': f"Se acordó con el encargado de {store} reponer {pname[ks[0]]} esta semana y reservar la cabecera para {promo_txt}.",
                 'Shelf_Inspection__c': (f"Góndola {brand} con frentes completos de {pname[ks[1]]} y {pname[ks[2]]} (4 frentes cada uno) a la altura de los ojos. "
                                         f"Material de {promo_txt} instalado en la cabecera. Quiebre puntual de {pname[ks[3]]} (hay cajas en bodega). Precios de etiqueta correctos.")}
            if lat is not None:
                b.update({'cgcloud__Geolocation__Latitude__s': round(lat + rnd.uniform(-0.0003, 0.0003), 5), 'cgcloud__Geolocation__Longitude__s': round(lng + rnd.uniform(-0.0003, 0.0003), 5),
                          'cgcloud__Start_Geolocation__Latitude__s': round(lat + rnd.uniform(-0.0006, 0.0006), 5), 'cgcloud__Start_Geolocation__Longitude__s': round(lng + rnd.uniform(-0.0006, 0.0006), 5)})
            try:
                o.update('Visit', v['Id'], b)
            except SfError as e:
                self.warn.append(f'Visit {v["Id"]}: {str(e)[:200]}')
            # tareas de evaluación
            tids = {}
            for nm, tt, req in task_defs:
                tids[nm] = self.ins('AssessmentTask', {'Name': nm, 'ParentId': v['Id'], 'TaskType': tt, 'Status': 'Completed', 'IsRequired': req}, f'{nm} visita {n}')
            # pedido estándar activado -> tarea Place Order
            lines = [(k, rnd.choice([6, 8, 12, 18, 24])) for k in ks[:3]]
            try:
                oid = self.ins('Order', {'AccountId': v['AccountId'], 'Pricebook2Id': pb, 'Status': 'Draft', 'EffectiveDate': day.isoformat(),
                                         'Description': f'Pedido tomado en la visita del {day.isoformat()} ({brand})'}, f'pedido visita {n}')
                self.ins_many('OrderItem', [{'OrderId': oid, 'PricebookEntryId': pbe[self.prod[k]], 'Product2Id': self.prod[k], 'Quantity': q,
                                             'UnitPrice': self.price[k]} for k, q in lines if self.prod[k] in pbe], [f'item {k}' for k, _ in lines])
                o.update('Order', oid, {'Status': 'Activated'})
                self.ins('AssessmentTaskOrder', {'OrderId': oid, 'AssessmentTaskId': tids['Place Order']}, f'ATO visita {n}')
            except SfError as e:
                self.warn.append(f'pedido de la visita {n}: {str(e)[:200]}')
            # pedido CG (Pedidos del cliente) ligado a la visita
            try:
                clines = [(k, q, round(self.price[k] * pack[k], 2)) for k, q in lines]
                net = round(sum(q * pr for _, q, pr in clines), 2)
                gross = round(net * tax, 2)
                dd = day.isoformat()
                cb = {'cgcloud__Order_Account__c': v['AccountId'], 'cgcloud__Payer__c': v['AccountId'], 'cgcloud__Delivery_Recipient__c': v['AccountId'],
                      'cgcloud__Bill_Recipient_Account__c': v['AccountId'], 'cgcloud__Order_Template__c': tpl, 'cgcloud__Calculation_Schema__c': sch,
                      'cgcloud__Document_Type__c': 'OrderEntry', 'cgcloud__Phase__c': 'Released', 'cgcloud__Calculation_Status__c': '4', 'cgcloud__Currency__c': 'USD',
                      'cgcloud__Payment__c': 'Debit', 'cgcloud__Order_Date__c': dd, 'cgcloud__Initiation_Date__c': dd, 'cgcloud__Pricing_Date__c': dd,
                      'cgcloud__Delivery_Date__c': (day + datetime.timedelta(days=4)).isoformat(), 'cgcloud__Accountable__c': me, 'cgcloud__Responsible__c': me,
                      'cgcloud__Distribution_Relevant__c': True, 'cgcloud__Print_Status__c': 'NotPrinted', 'cgcloud__Warehouse__c': 'NA',
                      'cgcloud__Order_Id__c': f"OV{self.slug.replace('-', '')[:6]}{n:04d}", 'cgcloud__Merchandise_Value_Receipt__c': net, 'cgcloud__Total_Value__c': net,
                      'cgcloud__Value__c': net, 'cgcloud__Gross_Total_Value__c': gross, 'cgcloud__Gross_Total_Value_Receipt__c': gross, 'cgcloud__Visit__c': v['Id']}
                coid = self.ins('cgcloud__Order__c', {k: x for k, x in cb.items() if x is not None}, f'pedido CG visita {n}')
                self.ins_many('cgcloud__Order_Item__c', [{'cgcloud__Order__c': coid, 'cgcloud__Product__c': self.prod[k], 'cgcloud__Quantity__c': q, 'cgcloud__UoM__c': 'SalesUnit',
                                                          'cgcloud__Base_Price__c': pr, 'cgcloud__Base_Price_Receipt__c': pr, 'cgcloud__Value__c': round(q * pr, 2),
                                                          'cgcloud__Value_Receipt__c': round(q * pr, 2), 'cgcloud__Gross_Value_Receipt__c': round(q * pr * tax, 2),
                                                          'cgcloud__Listed__c': True, 'cgcloud__Erp_Id__c': str(10 * (i + 1)), 'cgcloud__Order_Item_Template__c': oit}
                                                         for i, (k, q, pr) in enumerate(clines)], [f'pedido CG {k}' for k, _, _ in clines])
            except SfError as e:
                self.warn.append(f'pedido CG de la visita {n}: {str(e)[:200]}')
            # respuestas de visita: precio y frentes de 4 productos (completa hasta 8)
            have = o.q(f"SELECT COUNT(Id) c FROM cgcloud__Visit_Job__c WHERE cgcloud__Visit__c='{v['Id']}'")[0]['c']
            fx = float(self.spec['brand'].get('fx') or 1)
            jobs, labs = [], []
            for k in ks:
                for jn, lab in (('Precio', 'Precio'), ('Frentes (de producto)', 'Frentes')):
                    if have + len(jobs) >= 2 or jn not in jt:
                        continue
                    val = str(round(self.price[k] * fx * rnd.uniform(0.95, 1.08))) if lab == 'Precio' else str(rnd.choice([2, 3, 4, 6]))
                    jobs.append({'cgcloud__Visit__c': v['Id'], 'cgcloud__Job_Definition_Template__c': jt[jn], 'cgcloud__Product__c': self.prod[k], 'cgcloud__Value__c': val, 'cgcloud__Done__c': True})
                    labs.append(f'{lab} {k}')
            if jobs:
                self.ins_many('cgcloud__Visit_Job__c', jobs, labs)
            done_ids.append(v['Id'])
        # archivos: 3 imágenes de producto de la marca, ligadas a todas las visitas completadas (1 solo archivo, N vínculos)
        if not ids.get('visit_files'):
            imgs = self.images()
            titles = {}
            for p in self.spec['products']:
                titles.setdefault(p['family'], p['key'])
            picks = [k for k in titles.values() if k in imgs][:3]
            vlist = [v['Id'] for v in rows]
            ids['visit_files'] = []
            for k in picks:
                data, fn = imgs[k]
                doc = self.o.upload(data, f"Exhibición {brand} - {pname[k]}", fn, vlist)
                self.track('ContentDocument', doc, f'foto visita {k}')
                ids['visit_files'].append(doc)
        json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'   {len(rows)} visitas completadas con datos')

    # (nombre, tipo de dato, valor de respuesta, foto) de las preguntas de góndola; el texto sale de la marca y la promoción vigente
    def question_defs(self):
        brand = self.brand
        qs = self.spec.get('questions')
        if qs:
            return [(q['text'], q['type'], str(q['value']), bool(q.get('picture'))) for q in qs]
        flag = next((p for p in self.spec['products'] if p.get('family')), self.spec['products'][0])
        line = flag.get('family') or brand
        live = [p for p in self.spec.get('promotions', []) if p.get('from_days', 0) <= 0 <= p.get('thru_days', 0)]
        promo = next((p for p in live if p['template'] == 'Consumer Promotion'), None) or next((p for p in live if p['template'] != 'Selectable Promotion'), None) \
            or (live[0] if live else None)
        promo_txt = promo['slogan'] if promo else f'de {brand}'
        return [(f'¿Se armó el exhibidor de {brand}?', 'DomBool', '1', False),
                (f'Frentes de góndola {brand}', 'DomSmallInteger', '6', False),
                ('% de participación en la góndola vs. competencia', 'DomPercentScore', '7', False),
                (f'Precio vs. competencia ({brand} {line})', 'DomUpMiddleDown', 'Middle', False),
                (f'¿Hay quiebre de stock de {brand}?', 'DomBool', '0', False),
                ('¿Hay material POP presente?', 'DomBool', '1', False),
                (f'¿Se cumple la promoción vigente {promo_txt}?', 'DomBool', '1', False),
                ('¿Se tomó la foto de la góndola?', 'DomBool', '1', True)]

    def visit_questions(self):
        """Preguntas de góndola por PDV, como las de Líder Híper Vespucio (Tucapel): plantilla de PDV propia + un PDV por tienda + 8 preguntas
        (Job_Definition_Template tipo Question, medición PDV) + lista de trabajo `Ejecución en góndola <Marca>` en la plantilla de visita propia
        + una respuesta (Visit_Job con PDV) por pregunta en cada visita completada. Alimenta "Ver preguntas" y visitRelatedRecordsPanel.
        Idempotente: reusa lo que ya existe por nombre."""
        o, c = self.o, self.c
        brand = self.brand
        vtr = o.q1("SELECT Id FROM cgcloud__Visit_Template__c WHERE Name='" + brand.replace("'", "'") + " / Ventas'")
        if not vtr:
            self.warn.append('preguntas de visita: no existe la plantilla de visita propia "<Marca> / Ventas"; se omiten')
            return
        vt = vtr['Id']
        qdefs = self.question_defs()
        dt = {r['Name']: r['Id'] for r in o.q("SELECT Id, Name FROM cgcloud__Data_Type__c WHERE Name IN ('DomBool','DomSmallInteger','DomPercentScore','DomUpMiddleDown')")}
        jtpl = o.q1("SELECT Id FROM cgcloud__Job_Template__c WHERE Name='Question'")
        if not jtpl or len(dt) < 4:
            self.warn.append('preguntas de visita: faltan Job_Template "Question" o los tipos de dato; se omiten')
            return
        # plantilla de PDV propia (clon de la de Tucapel si existe)
        pname = f'Gondola {brand}'
        pt = o.q1(f"SELECT Id FROM cgcloud__POS_Template__c WHERE Name='{pname}'")
        if pt:
            ptid = pt['Id']
        else:
            body = {'Name': pname, 'cgcloud__Description_Language_1__c': f'Góndola de {brand}'}
            src = o.q1("SELECT Id FROM cgcloud__POS_Template__c WHERE Name='Gondola Arroz Tucapel'")
            if src:
                dpt = o.desc('cgcloud__POS_Template__c')
                fpt = [f for f, v in dpt.items() if v['createable'] and f.startswith('cgcloud__') and f not in ('cgcloud__Description_Language_1__c',) and v['type'] not in ('address', 'location')]
                if fpt:
                    s_ = o.q1(f"SELECT {','.join(fpt)} FROM cgcloud__POS_Template__c WHERE Id='{src['Id']}'")
                    body.update({k: v for k, v in s_.items() if k in fpt and v is not None})
            ptid = self.ins('cgcloud__POS_Template__c', body, pname)
        # un PDV por tienda
        pos = {}
        for key, aid in self.store.items():
            ex = o.q1(f"SELECT Id FROM cgcloud__POS__c WHERE cgcloud__Account__c='{aid}' AND cgcloud__POS_Template__c='{ptid}'")
            pos[aid] = ex['Id'] if ex else self.ins('cgcloud__POS__c', {'cgcloud__Account__c': aid, 'cgcloud__POS_Template__c': ptid,
                                                                       'cgcloud__Valid_From__c': d(-180), 'cgcloud__Valid_Thru__c': FAR}, f'PDV {key}')
        # preguntas (Sort único por Job_Template: rango alto por demo)
        base = 9200 + (zlib.crc32(brand.encode('utf-8')) % 40) * 10
        mx = (o.q1("SELECT MAX(cgcloud__Sort__c) m FROM cgcloud__Job_Definition_Template__c WHERE cgcloud__Job_Template__c='" + jtpl['Id'] + "'") or {}).get('m')
        if mx and mx >= base:
            base = int(mx) + 10   # evita chocar con el Sort de las preguntas de otras demos
        jdt = []
        for i, (txt, dtype, val, pic) in enumerate(qdefs):
            ex = o.q1("SELECT Id FROM cgcloud__Job_Definition_Template__c WHERE cgcloud__Description_Language_1__c='" + txt.replace("'", "\\'") + "' AND cgcloud__Job_Template__c='" + jtpl['Id'] + "'")
            if ex:
                jdt.append(ex['Id'])
                continue
            b = {'cgcloud__Active__c': True, 'cgcloud__Data_Type__c': dt[dtype], 'cgcloud__Description_Language_1__c': txt, 'cgcloud__Job_Template__c': jtpl['Id'],
                 'cgcloud__Measure_Type__c': 'POS', 'cgcloud__Presetting__c': 'None', 'cgcloud__Sales_Org__c': c['so'], 'cgcloud__Sort__c': base + i, 'cgcloud__Target_Value_Column__c': '0'}
            if pic:
                b['cgcloud__Picture_Taking__c'] = True
            jdt.append(self.ins('cgcloud__Job_Definition_Template__c', b, txt))
        # lista de trabajo en la plantilla de visita propia
        lname = f'Ejecución en góndola {brand}'
        lst = o.q1(f"SELECT Id FROM cgcloud__Job_Definition_List__c WHERE cgcloud__Visit_Template__c='{vt}' AND cgcloud__Description_Language_1__c='{lname}'")
        if lst:
            lid = lst['Id']
        else:
            ref = o.q1("SELECT Job_Definition_List_Template__c t FROM cgcloud__Job_Definition_List__c WHERE cgcloud__Description_Language_1__c LIKE 'Ejecución en góndola%' LIMIT 1") if False else \
                o.q1("SELECT cgcloud__Job_Definition_List_Template__c FROM cgcloud__Job_Definition_List__c WHERE cgcloud__Description_Language_1__c LIKE 'Ejecución en góndola%' AND cgcloud__Job_Definition_List_Template__c != null LIMIT 1")
            jlt = (ref or {}).get('cgcloud__Job_Definition_List_Template__c') or (o.q1("SELECT Id FROM cgcloud__Job_Definition_List_Template__c WHERE Name LIKE '*Standard (No Customer, No Products)%'") or {}).get('Id')
            lid = self.ins('cgcloud__Job_Definition_List__c', {'cgcloud__Active__c': True, 'cgcloud__Approval_State__c': 'Not Relevant', 'cgcloud__Consider_Score__c': 'No',
                                                               'cgcloud__Default_Management_Type__c': 'Sales', 'cgcloud__Description_Language_1__c': lname,
                                                               'cgcloud__Job_Definition_List_Template__c': jlt, 'cgcloud__Sales_Org__c': c['so'], 'cgcloud__User_Policy__c': 'All',
                                                               'cgcloud__Valid_From__c': d(-60), 'cgcloud__Valid_Thru__c': FAR, 'cgcloud__Visit_Template__c': vt}, lname)
        have = {r['cgcloud__Job_Definition_Template__c'] for r in o.q(f"SELECT cgcloud__Job_Definition_Template__c FROM cgcloud__Job_DL_Job_Definition_Template__c WHERE cgcloud__Job_Definition_List__c='{lid}'")}
        for i, jid in enumerate(jdt):
            if jid in have:
                continue
            self.ins('cgcloud__Job_DL_Job_Definition_Template__c', {'cgcloud__Job_Definition_List__c': lid, 'cgcloud__Job_Definition_Template__c': jid, 'cgcloud__POS_Template__c': ptid,
                                                                    'cgcloud__Sales_Org__c': c['so'], 'cgcloud__Sort__c': 10 * (i + 1), 'cgcloud__Consider_Score__c': 'No'}, f'{lname}: pregunta {i + 1}')
        extra = [r['Id'] for r in o.q(f"SELECT Id, cgcloud__Job_Definition_Template__c FROM cgcloud__Job_DL_Job_Definition_Template__c WHERE cgcloud__Job_Definition_List__c='{lid}'")
                 if r['cgcloud__Job_Definition_Template__c'] not in set(jdt)]
        if extra:   # al insertar la lista se agregan solas ~14 preguntas en inglés de la plantilla de lista
            o.delete_many(extra)
        # respuestas en cada visita completada
        vids = self.man['ids'].get('visits') or []
        if not vids:
            return
        vq = "'" + "','".join(vids) + "'"
        n_ok = 0
        for v in o.q(f"SELECT Id, AccountId FROM Visit WHERE Id IN ({vq}) AND Status='Completed'"):
            if v['AccountId'] not in pos:
                continue
            if o.q1(f"SELECT Id FROM cgcloud__Visit_Job__c WHERE cgcloud__Visit__c='{v['Id']}' AND cgcloud__POS__c='{pos[v['AccountId']]}' LIMIT 1"):
                continue
            rows = [{'cgcloud__Visit__c': v['Id'], 'cgcloud__Job_Definition_Template__c': jid, 'cgcloud__POS__c': pos[v['AccountId']], 'cgcloud__Value__c': val, 'cgcloud__Done__c': True}
                    for jid, (_, _, val, _) in zip(jdt, qdefs)]
            self.ins_many('cgcloud__Visit_Job__c', rows, [f'pregunta {i + 1}' for i in range(len(rows))])
            n_ok += 1
        self.man['ids']['questions'] = {'pos_template': ptid, 'pos': list(pos.values()), 'list': lid}
        print(f'   preguntas de góndola: {len(qdefs)} preguntas, {len(pos)} PDV, respondidas en {n_ok} visitas')

    PHONE_PREFIX = {'PE': '+51 1 6', 'MX': '+52 55 5', 'AR': '+54 11 4', 'CL': '+56 2 2', 'CO': '+57 1 7', 'PA': '+507 2'}
    REGION = {'PE': 'West', 'CL': 'West', 'MX': 'Central', 'CO': 'Central', 'AR': 'East', 'PA': 'Central'}

    def account_fields(self):
        """Deja llenos los campos visibles de la ficha de cada tienda (teléfono, estado del cliente, prioridad, Perfect Store Score, última visita,
        empleados, ID externo, región) y crea la cuenta principal de la cadena (raíz de la jerarquía: Tottus Perú, Plaza Vea...) con su extensión,
        su fila de jerarquía comercial y las filas aplanadas, para que "Cuenta principal" y "Parent Account Name" no salgan vacíos.
        Idempotente: reusa la cuenta de la cadena por nombre. Funciona sobre una corrida nueva y sobre una demo ya creada (--account-fields-only)."""
        o, c = self.o, self.c
        country = self.spec['brand'].get('country', 'MX')
        af = o.desc('Account')
        rnd = random.Random(5)
        pre = self.PHONE_PREFIX.get(country, '+1 555 ')

        def phone():
            return f"{pre}{rnd.randint(10, 99)} {rnd.randint(1000, 9999)}"

        def put(acc_id, body):
            body = {k: v for k, v in body.items() if v is not None and k in af and af[k]['updateable']}
            if body:
                o.update('Account', acc_id, body)

        by_chain = {}
        for ch in self.spec['chains']:
            by_chain[ch['name']] = [st for st in ch['stores']]
        parent_of = {}
        for ch in self.spec['chains']:
            nm = ch['name']
            q = nm.replace("'", "\\'")
            ex = o.q1(f"SELECT Id FROM Account WHERE Name='{q}'")
            first = ch['stores'][0]
            if ex:
                pid = ex['Id']
            else:
                pre_ = re.sub(r'[^A-Z]', '', nm.upper())[:4] or 'CAD'
                b = {'Name': nm, 'RecordTypeId': c['rt']['acc'], 'cgcloud__Account_Template__c': c['acc_tpl'][ch.get('template', 'Customer')], 'Type': 'Enterprise', 'Industry': 'Retail',
                     'AccountNumber': f'{pre_}-0000', 'Website': ch.get('domain') and f"https://www.{ch['domain']}",
                     'Description': f"Cadena {nm} en {self.spec['brand'].get('country', '')}. Cliente de {self.brand} ({self.spec['brand'].get('rubro', '')}).",
                     'BillingCity': first.get('city'), 'BillingState': first.get('state'),
                     'BillingCountry': {'MX': 'Mexico', 'AR': 'Argentina', 'CL': 'Chile', 'CO': 'Colombia', 'PE': 'Peru', 'PA': 'Panama'}.get(country, 'Mexico')}
                pid = self.ins('Account', {k: v for k, v in b.items() if v is not None}, f'cadena {nm}')
                self.extension(pid, 'Retailer')
                self.ins('cgcloud__Flatten_Account_Hierarchy__c', {'cgcloud__Account__c': pid, 'cgcloud__Account_Level_01__c': pid, 'cgcloud__Node_Level__c': 1,
                                                                   'cgcloud__Result_Level__c': 'Store;Trade Org', 'cgcloud__UpsertID__c': pid}, f'flatten {nm}')
            put(pid, {'Phone': phone(), 'Customer_Status__c': 'Gold', 'Priority__c': 'High', 'NumberOfEmployees': rnd.choice([9500, 12000, 15500]),
                      'External_ID__c': f"{country}-{re.sub(r'[^A-Z]', '', nm.upper())[:4]}{zlib.crc32(nm.encode()) % 100:02d}-0000", 'Region__c': self.REGION.get(country)})
            parent_of[nm] = pid
        for ch in self.spec['chains']:
            for st in ch['stores']:
                aid = self.store.get(st['key'])
                if not aid:
                    continue
                vis = o.q(f"SELECT ActualVisitStartTime, cgcloud__PSQ_Rate__c FROM Visit WHERE AccountId='{aid}' AND Status='Completed' ORDER BY ActualVisitStartTime DESC")
                last = vis[0]['ActualVisitStartTime'][:10] if vis else None
                psq = [v['cgcloud__PSQ_Rate__c'] for v in vis if v.get('cgcloud__PSQ_Rate__c') is not None]
                anchor = st['key'] == self.spec['anchor']
                accnum = (o.q1(f"SELECT AccountNumber FROM Account WHERE Id='{aid}'") or {}).get('AccountNumber') or aid
                put(aid, {'Phone': st.get('phone') or phone(), 'Customer_Status__c': 'Gold' if anchor else 'Silver', 'Priority__c': 'High' if anchor else 'Medium',
                          'RCG_Maps_Perfect_Store_Score__c': round(sum(psq) / len(psq)) if psq else None, 'RCG_Last_Visit__c': last,
                          'NumberOfEmployees': rnd.choice([120, 160, 210, 260]), 'Region__c': self.REGION.get(country),
                          'External_ID__c': f"{country}-{accnum}", 'ParentId': parent_of[ch['name']]})
                # jerarquía comercial: fila padre-hijo y fila aplanada de nivel 2
                if not o.q1(f"SELECT Id FROM cgcloud__Account_Trade_Org_Hierarchy__c WHERE cgcloud__Child_Account__c='{aid}'"):
                    self.ins('cgcloud__Account_Trade_Org_Hierarchy__c', {'cgcloud__Parent_Account__c': parent_of[ch['name']], 'cgcloud__Child_Account__c': aid,
                                                                         'cgcloud__Valid_From__c': '2000-01-01', 'cgcloud__Valid_Thru__c': FAR}, f"jerarquía {st['name']}")
                for fl in o.q(f"SELECT Id FROM cgcloud__Flatten_Account_Hierarchy__c WHERE cgcloud__Account__c='{aid}'"):
                    o.update('cgcloud__Flatten_Account_Hierarchy__c', fl['Id'], {'cgcloud__Account_Level_01__c': parent_of[ch['name']], 'cgcloud__Account_Level_02__c': aid, 'cgcloud__Node_Level__c': 2})
        self.man['ids']['chain_accounts'] = list(parent_of.values())
        json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'   campos de {len(self.store)} tiendas llenos; {len(parent_of)} cuentas de cadena como cuenta principal')

    def load_forecast_state(self):
        """Modo --forecast-only: reconstruye de la org lo que el forecast necesita de una corrida normal (promociones con sus tiendas y
        productos de táctica, líneas nivel Product y el stream de aleatorios) para generar facts con uplift en los meses de promoción."""
        o, ids = self.o, self.man['ids']
        self.lines = ids.get('lines') or []
        self.rnd = random.Random((self.spec.get('visits') or {}).get('seed', 7))
        self.promos = []
        for pid in ids.get('promotions') or []:
            if not pid:
                self.promos.append(None)
                continue
            pr = o.q1(f"SELECT Id, cgcloud__Slogan_Language_1__c, cgcloud__Date_From__c, cgcloud__Date_Thru__c, cgcloud__Promotion_Template__r.Name FROM cgcloud__Promotion__c WHERE Id='{pid}'")
            if not pr:
                self.promos.append(None)
                continue
            stores = {r['cgcloud__Store__c'] for r in o.q(f"SELECT cgcloud__Store__c FROM cgcloud__Promotion_Store__c WHERE cgcloud__Promotion__c='{pid}'")}
            prods = {r['cgcloud__Product__c'] for r in o.q(f"SELECT cgcloud__Product__c FROM cgcloud__Tactic_Product__c WHERE cgcloud__Tactic__r.cgcloud__Promotion__c='{pid}'")}
            self.promos.append({'id': pid, 'slogan': pr['cgcloud__Slogan_Language_1__c'], 'template': pr['cgcloud__Promotion_Template__r']['Name'],
                                'from': pr['cgcloud__Date_From__c'], 'thru': pr['cgcloud__Date_Thru__c'], 'stores': stores, 'products': prods})

    def retrofit_order_ready(self):
        """Modo --order-ready-only: deja una demo creada con una versión vieja lista para "Crear pedido" en la app.
        Aplica a productos, unidades de medida, extensión de las cuentas y surtido de tienda lo que hoy hace el build."""
        o, ids = self.o, self.man['ids']
        pids = list(self.prod.values())
        quoted = "'" + "','".join(pids) + "'"
        for pid in pids:
            o.update('Product2', pid, {'cgcloud__Product_Type__c': 'Commodity', 'cgcloud__Delivery_Valid_From__c': '2000-01-01', 'cgcloud__Delivery_Valid_Thru__c': FAR})
        pack = {self.prod[p['key']]: int(p.get('pack', 6)) for p in self.spec['products'] if p['key'] in self.prod}
        par = {'ConsumerUnit': None, 'SalesUnit': 24, 'Layer': 1}
        for u in o.q(f"SELECT Id, cgcloud__Product__c, cgcloud__Unit_Type__c FROM cgcloud__Unit_of_Measure__c WHERE cgcloud__Product__c IN ({quoted})"):
            ut = u['cgcloud__Unit_Type__c']
            body = {'cgcloud__Pieces_per_parent_unit__c': pack[u['cgcloud__Product__c']] if ut == 'ConsumerUnit' else par[ut]}
            if ut == 'ConsumerUnit':
                body['cgcloud__Is_Price_Unit__c'] = True
            o.update('cgcloud__Unit_of_Measure__c', u['Id'], body)
        stores = "'" + "','".join(self.store.values()) + "'"
        for e in o.q(f"SELECT Id FROM cgcloud__Account_Extension__c WHERE cgcloud__Account__c IN ({stores})"):
            o.update('cgcloud__Account_Extension__c', e['Id'], dict(self.ORDER_READY_EXT, cgcloud__State__c='010'))
        for sa in o.q(f"SELECT Id FROM StoreAssortment WHERE AccountId IN ({stores}) AND EndDate = null"):
            o.update('StoreAssortment', sa['Id'], {'EndDate': FAR})
        print(f'listo para pedidos: {len(pids)} productos, unidades, {len(self.store)} cuentas, surtido de tienda')

    def retrofit_visit_template(self):
        """Modo --visit-template-only: a una demo ya creada con `Grocery / Sales` (o cualquier plantilla compartida) le crea la plantilla
        propia `<Marca> / Ventas` con sus listas de trabajo y la aplica a las visitas y a la frecuencia de visita de la cuenta.
        Así "Capturar encuesta" y "Crear pedido" muestran solo los productos de la marca."""
        o, ids = self.o, self.man['ids']
        proms = ids.get('promotions') or []
        self.promos = [{'id': pid, 'slogan': pr['slogan'], 'template': pr['template']} if pid else None
                       for pid, pr in zip(proms, self.spec.get('promotions', []))]
        self.visit_template()
        self.visit_lists()
        vt = self.c['visit_tpl']
        for vid in ids.get('visits', []):
            try:
                o.update('Visit', vid, {'cgcloud__Visit_Template__c': vt})
            except SfError as e:
                self.errors.append(f'Visit {vid}: {e}')
        stores = "'" + "','".join(self.store.values()) + "'"
        for r in o.q(f"SELECT Id FROM cgcloud__Account_Visit_Setting__c WHERE cgcloud__Account__c IN ({stores})"):
            try:
                o.update('cgcloud__Account_Visit_Setting__c', r['Id'], {'cgcloud__Visit_Template__c': vt})
            except SfError as e:
                self.errors.append(f'Visit setting {r["Id"]}: {e}')
        print(f'plantilla de visita propia aplicada: {vt}')

    def run(self):
        self.resolve()
        if self.a.forecast_only:
            self.load_existing()
            self.load_forecast_state()
            print('== forecast avanzado + dashboard por zona (retrofit)', flush=True)
            for name, fn in (('forecast', self.forecast), ('dashboard forecast', self.forecast_dashboard)):
                try:
                    fn()
                except SfError as e:
                    self.errors.append(f'{name}: {e}')
            json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            for w in self.warn:
                print('AVISO:', w)
            self.links()
            if self.errors:
                print(chr(10) + 'PROBLEMAS:' + chr(10) + '- ' + (chr(10) + '- ').join(self.errors))
                sys.exit(1)
            return
        if self.a.account_fields_only:
            self.load_existing()
            print('== campos de la cuenta (retrofit)', flush=True)
            self.account_fields()
            for w in self.warn:
                print('AVISO:', w)
            if self.errors:
                print(chr(10) + 'PROBLEMAS:' + chr(10) + '- ' + (chr(10) + '- ').join(self.errors))
                sys.exit(1)
            return
        if self.a.visit_questions_only:
            self.load_existing()
            print('== preguntas de góndola (retrofit)', flush=True)
            self.visit_questions()
            for w in self.warn:
                print('AVISO:', w)
            if self.errors:
                print(chr(10) + 'PROBLEMAS:' + chr(10) + '- ' + (chr(10) + '- ').join(self.errors))
                sys.exit(1)
            return
        if self.a.visit_data_only:
            self.load_existing()
            print('== datos de visitas completadas (retrofit)', flush=True)
            self.visit_data()
            for w in self.warn:
                print('AVISO:', w)
            if self.errors:
                print(chr(10) + 'PROBLEMAS:' + chr(10) + '- ' + (chr(10) + '- ').join(self.errors))
                sys.exit(1)
            return
        if self.a.order_ready_only:
            self.load_existing()
            print('== listo para pedidos (retrofit)', flush=True)
            self.retrofit_order_ready()
            for w in self.warn:
                print('AVISO:', w)
            return
        if self.a.wholesale_only:   # retrofit: mayoristas del canal tradicional sobre una demo ya creada
            self.load_existing()
            self.rstore = {}
            print('== mayoreo (retrofit)', flush=True)
            self.wholesale()
            json.dump(self.man, open(self.manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            for w in self.warn:
                print('AVISO:', w)
            return
        if self.a.replicate_only:   # demo ya creada: copiar a Cowork (cuenta + historia + crédito + inventario)
            self.load_existing()
            self.sales_ids = dict(self.man['ids'].get('sales') or {})
            self.rnd = random.Random(7)
            print(f'== copia a {self.a.replicate_only}', flush=True)
            self.replicate(self.a.replicate_only)
            for w in self.warn:
                print('AVISO:', w)
            self.links()
            return
        if self.a.visit_template_only:
            self.load_existing()
            print('== plantilla de visita propia (retrofit)', flush=True)
            self.retrofit_visit_template()
            for w in self.warn:
                print('AVISO:', w)
            if self.errors:
                print('\nPROBLEMAS:\n- ' + '\n- '.join(self.errors))
                sys.exit(1)
            return
        if self.a.extras_only:   # sobre una demo ya creada: solo casos / PDV / pedidos / activos / encuestas
            self.load_existing()
            print('== extras de la cuenta', flush=True)
            self.extras()
            self.links()
            for w in self.warn:
                print('AVISO:', w)
            if self.errors:
                print('\nPROBLEMAS:\n- ' + '\n- '.join(self.errors))
                sys.exit(1)
            return
        self.prevalidate()
        self.plan()
        if self.errors:
            print('\nERRORES (no se escribió nada):\n- ' + '\n- '.join(self.errors))
            sys.exit(2)
        for w in self.warn:
            print('AVISO:', w)
        if self.a.validate_only:
            print('\nOK: spec válido. Manifiesto destino:', self.manifest_path)
            return
        steps = [('catálogo', self.catalog), ('jerarquía (criterios 1-6)', self.hierarchy), ('plantilla de visita propia', self.visit_template), ('cadenas', self.chains), ('surtido', self.assortment), ('sales', self.sales),
                 ('mayoreo', self.wholesale), ('tpm', self.tpm), ('sales folder', self.sales_folder), ('cuentas para Maps', self.maps_accounts), ('listas de visita', self.visit_lists), ('visitas', self.visits), ('datos de visitas completadas', self.visit_data), ('preguntas de góndola (PDV)', self.visit_questions), ('campos de la cuenta y cuenta principal', self.account_fields),
                 ('forecast', self.forecast), ('dashboard forecast', self.forecast_dashboard), ('extras de la cuenta', self.extras)]
        for name, fn in steps:
            print(f'== {name}', flush=True)
            try:
                fn()
            except SfError as e:
                self.errors.append(f'{name}: {e}')
                print(f'   ERROR en {name}: {e}')
                if name in ('catálogo', 'cadenas'):
                    break
        if self.a.replicate and not self.errors:
            print(f'== copia a {self.a.replicate}', flush=True)
            self.replicate(self.a.replicate)
        import cg_audit
        problems = cg_audit.audit(self.o, self.man)
        self.team_summary()
        self.links()
        print(f"\nMANIFIESTO {self.manifest_path} ({len(self.man['created'])} registros)")
        for w in self.warn:
            print('AVISO:', w)
        if self.errors or problems:
            print('\nPROBLEMAS:\n- ' + '\n- '.join(self.errors + problems))
            sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', default='cg2')
    ap.add_argument('--spec', required=True)
    ap.add_argument('--manifest')
    ap.add_argument('--validate-only', action='store_true')
    ap.add_argument('--extras-only', action='store_true', help='solo el bloque spec.extras sobre una demo ya creada (usa --manifest)')
    ap.add_argument('--visit-template-only', action='store_true', help='retrofit: plantilla de visita propia + listas sobre una demo ya creada (usa --manifest)')
    ap.add_argument('--forecast-only', action='store_true', help='retrofit: forecast avanzado (set, partners, facts, historias) y dashboard por zona sobre una demo ya creada (usa --manifest)')
    ap.add_argument('--account-fields-only', action='store_true', help='retrofit: llena los campos visibles de las cuentas y crea la cuenta principal de cada cadena (usa --manifest)')
    ap.add_argument('--visit-questions-only', action='store_true', help='retrofit: preguntas de góndola por PDV y sus respuestas en las visitas completadas (usa --manifest)')
    ap.add_argument('--visit-data-only', action='store_true', help='retrofit: llena campos, tareas, pedidos, respuestas y archivos de las visitas completadas (usa --manifest)')
    ap.add_argument('--order-ready-only', action='store_true', help='retrofit: deja una demo vieja lista para Crear pedido en la app (usa --manifest)')
    ap.add_argument('--wholesale-only', action='store_true', help='retrofit: mayoristas del canal tradicional (usa --manifest)')
    ap.add_argument('--replicate-only', help='alias de coworker: copia una demo YA creada a Cowork (usa --manifest)')
    ap.add_argument('--replicate', nargs='?', const=COWORK_ORG, help='alias de la org de Cowork (p. ej. coworker)')
    Build(ap.parse_args()).run()


if __name__ == '__main__':
    main()
