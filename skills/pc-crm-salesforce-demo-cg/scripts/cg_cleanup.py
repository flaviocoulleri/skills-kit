"""Borra EXACTAMENTE lo que creó una corrida de cg_build.py, en orden inverso, usando su manifiesto.

Uso:
  python cg_cleanup.py --manifest cg_manifest_<slug>.json            # muestra qué borraría (no borra)
  python cg_cleanup.py --manifest cg_manifest_<slug>.json --yes      # borra (org principal + copia en coworker si la hubo)

Nunca borra nada que no esté en el manifiesto. Los ContentDocument se borran completos (eran archivos
subidos por la corrida). Los registros hijos que Salesforce borra en cascada se reportan como "ya no existe".
Antes de borrar, Claude tiene que tener el OK explícito del usuario.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from cg_org import Org

# Objetos que conviene borrar antes que su padre aunque el orden inverso ya lo cubra.
FIRST = ['AdvAccountForecastFact', 'AdvAcctForecastSetPartner', 'cgcloud__Visit_Job__c', 'cgcloud__Tactic_Product__c',
         'cgcloud__Promotion_Store__c', 'cgcloud__Promotion_Sales_Folder__c', 'cgcloud__Sales_Folder_Sell_Sheet__c',
         'SurveySubject', 'SurveyInvitation', 'cgcloud__Order_Item__c', 'cgcloud__Product_Hierarchy__c', 'StoreProduct', 'StoreAssortment', 'AssortmentProduct', 'QuoteLineItem', 'OrderItem', 'OpportunityLineItem',
         'SalesAgreementProduct', 'PricebookEntry', 'cgcloud__Unit_of_Measure__c']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--yes', action='store_true')
    a = ap.parse_args()
    man = json.load(open(a.manifest, encoding='utf-8'))
    created = man['created']
    order = [x for f in FIRST for x in reversed(created) if x['o'] == f] + [x for x in reversed(created) if x['o'] not in FIRST]
    by, manual = {}, []
    for x in order:
        if not (len(x['id']) in (15, 18) and x['id'].isalnum()):   # p. ej. ReportType (se identifica por nombre): no se borra por API de datos
            manual.append(f"{x['o']} {x['id']}")
            continue
        by.setdefault(x['o'], []).append(x['id'])
    print(f"Org {man['org']}: {len(created)} registros de la corrida '{man['slug']}'")
    for k, v in by.items():
        print(f'  {k}: {len(v)}')
    cw = man.get('coworker') or []
    if cw:
        print(f"Org {man.get('coworker_org')}: {len(cw)} registros copiados")
    if manual:
        print('Sin borrado por API (borrar a mano en Setup): ' + ', '.join(manual))
    if not a.yes:
        print('\n(simulación) Para borrar de verdad: --yes')
        return
    o = Org(man['org'])
    # Las Orders activadas no se pueden borrar: volver a Draft primero.
    for oid in by.get('Order', []):
        o.call('PATCH', f'/sobjects/Order/{oid}', {'Status': 'Draft'})
    # Dos pasadas (hijos primero). Los errores no se interpretan por texto (vienen traducidos):
    # al final se consulta qué Ids siguen existiendo. Lo borrado en cascada (p. ej. PricebookEntry
    # al borrar su Product2) no cuenta como falla.
    for _ in range(2):
        for obj, ids in by.items():
            o.delete_many(ids)
    left = remaining(o, by)
    if cw:
        t = Org(man['coworker_org'])
        for oid in [i for i in cw if i.startswith('801')]:   # pedidos activados: volver a Draft para poder borrarlos
            t.call('PATCH', f'/sobjects/Order/{oid}', {'Status': 'Draft'})
        t.delete_many(list(reversed(cw)))
        t.delete_many(list(reversed(cw)))
        cwl = remaining(t, group(cw))
        left += [f"{man['coworker_org']} {x}" for x in cwl]
    if left:
        print('SIGUEN EXISTIENDO (revisar a mano):\n- ' + '\n- '.join(left))
        sys.exit(1)
    print('OK: todo lo de la corrida fue borrado (verificado por Id).')
    if manual:
        print('BORRAR A MANO (Setup): ' + ', '.join(manual))


def group(ids):
    """Agrupa Ids sueltos por prefijo para poder consultarlos (coworker no guarda el tipo)."""
    g = {}
    for i in ids:
        g.setdefault(i[:3], []).append(i)
    return g


def remaining(o, by):
    pref_obj = {}
    left = []
    for key, ids in by.items():
        obj = key
        if len(key) == 3:  # prefijo -> nombre de objeto
            gd = pref_obj or {s['keyPrefix']: s['name'] for s in o.call('GET', '/sobjects').get('sobjects', []) if s.get('keyPrefix')}
            pref_obj.update(gd)
            obj = gd.get(key)
            if not obj:
                continue
        for i in range(0, len(ids), 200):
            chunk = ids[i:i + 200]
            try:
                rows = o.q(f"SELECT Id FROM {obj} WHERE Id IN ('" + "','".join(chunk) + "')")
            except Exception:
                continue  # objetos no consultables por Id (p. ej. ContentDocument en algunas orgs)
            left += [f"{obj} {r['Id']}" for r in rows]
    return left


if __name__ == '__main__':
    main()
