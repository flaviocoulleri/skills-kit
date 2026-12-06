"""Compara una cuenta de demo CG contra una cuenta de referencia que SÍ funciona en la app (por defecto "Lider Hiper Vespucio" de Tucapel).

Sirve cuando algo sale en blanco en la app offline (por ejemplo "Crear pedido" sin productos): muestra lo que la cuenta de referencia
tiene y la nueva no, sin adivinar. Con Kativa (2026-10-20) mostró que faltaban en la extensión de cuenta el rol de pedido Direct, el tipo de
precio y los roles de entrega/pagador, en los productos el tipo Commodity y en las unidades de medida la unidad de precio.

  python cg_compare.py --org cg2 --account "Tottus Mall del Sur" [--ref "Lider Hiper Vespucio"] [--product "Kativa Keratina Shampoo 355 mL"]
Opcional: --ref-product para elegir el producto de la cuenta de referencia (por defecto un Package de la plantilla Product de su surtido).
Los campos que se comparan se ignoran si son de dirección, nombres, links o fechas de auditoría.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from cg_org import Org

SKIP = {'Id', 'Name', 'OwnerId', 'CreatedDate', 'CreatedById', 'LastModifiedDate', 'LastModifiedById', 'SystemModstamp', 'LastViewedDate',
        'LastReferencedDate', 'LastActivityDate', 'cgcloud__Record_Link__c', 'cgcloud__ExternalId__c', 'cgcloud__Account__c', 'cgcloud__Last_Visit_Date__c',
        'ProductCode', 'cgcloud__Consumer_Goods_Product_Code__c', 'cgcloud__GTIN__c', 'cgcloud__Product__c'}


def fields(o, obj, extra_skip=()):
    d = o.desc(obj)
    return [f for f, v in d.items() if v['type'] not in ('address', 'location') and f not in SKIP and f not in extra_skip
            and not f.startswith(('SDO_', 'RCG_')) and 'Description' not in f and 'Criterion' not in f and 'Short' not in f]


def diff(o, obj, where_ref, where_new, skip=()):
    fs = fields(o, obj, skip)
    a = o.q1(f"SELECT {','.join(fs)} FROM {obj} WHERE {where_ref}")
    b = o.q1(f"SELECT {','.join(fs)} FROM {obj} WHERE {where_new}")
    if not a or not b:
        return f'(sin fila: ref={bool(a)} nueva={bool(b)})'
    return {f: (a[f], b[f]) for f in fs if a[f] != b[f]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', default='cg2')
    ap.add_argument('--account', required=True, help='nombre de la cuenta de la demo nueva')
    ap.add_argument('--ref', default='Lider Hiper Vespucio')
    ap.add_argument('--product', help='nombre de un SKU de la demo nueva')
    ap.add_argument('--ref-product')
    a = ap.parse_args()
    o = Org(a.org)
    ref = o.q1(f"SELECT Id FROM Account WHERE Name='{a.ref}'")
    new = o.q1(f"SELECT Id FROM Account WHERE Name='{a.account.replace(chr(39), chr(92) + chr(39))}'")
    if not ref or not new:
        raise SystemExit(f'No se encontró la cuenta (ref={bool(ref)}, nueva={bool(new)})')
    R, N = ref['Id'], new['Id']
    print(f'Referencia: {a.ref} ({R})\nNueva: {a.account} ({N})\n')
    print('== Registros hijos de la cuenta (** = la referencia tiene y la nueva no, o al revés)')
    for r in o.desc_full('Account')['childRelationships']:
        obj, f = r['childSObject'], r['field']
        if not (obj.startswith('cgcloud__') or obj in ('StoreAssortment', 'StoreProduct', 'RetailStore', 'AccountTeamMember', 'Visit', 'Order')):
            continue
        try:
            x = o.q(f"SELECT COUNT(Id) c FROM {obj} WHERE {f}='{R}'")[0]['c']
            y = o.q(f"SELECT COUNT(Id) c FROM {obj} WHERE {f}='{N}'")[0]['c']
        except Exception:
            continue
        if x or y:
            print(('** ' if (x > 0) != (y > 0) else '   ') + f'{obj}.{f}: ref={x} nueva={y}')
    print('\n== Extensión de cuenta (ref, nueva) — lo que difiere')
    print(diff(o, 'cgcloud__Account_Extension__c', f"cgcloud__Account__c='{R}'", f"cgcloud__Account__c='{N}'"))
    print('\n== Frecuencia de visita (Account_Visit_Setting)')
    print(diff(o, 'cgcloud__Account_Visit_Setting__c', f"cgcloud__Account__c='{R}'", f"cgcloud__Account__c='{N}'"))
    print('\n== Surtido de tienda (nombre, inicio, fin)')
    for lab, i in (('ref', R), ('nueva', N)):
        print(f'  {lab}:', [(x['Assortment']['Name'], x['StartDate'], x['EndDate']) for x in o.q(f"SELECT Assortment.Name, StartDate, EndDate FROM StoreAssortment WHERE AccountId='{i}'")])
    pn = a.product
    if pn:
        rp = a.ref_product or (o.q1(f"SELECT Product.Name FROM StoreProduct WHERE AccountId='{R}' LIMIT 1") or {}).get('Product', {}).get('Name')
        if rp:
            print(f'\n== Producto ({rp} vs {pn})')
            print(diff(o, 'Product2', f"Name='{rp}'", f"Name='{pn}'"))
            for lab, nm in (('ref', rp), ('nueva', pn)):
                print(f'  UoM {lab}:', [(u['cgcloud__Unit_Type__c'], u['cgcloud__Is_Price_Unit__c'], u['cgcloud__Pieces_per_parent_unit__c'], u['cgcloud__Order_Ability__c'])
                                         for u in o.q(f"SELECT cgcloud__Unit_Type__c, cgcloud__Is_Price_Unit__c, cgcloud__Pieces_per_parent_unit__c, cgcloud__Order_Ability__c FROM cgcloud__Unit_of_Measure__c WHERE cgcloud__Product__r.Name='{nm}' ORDER BY cgcloud__Sort__c")])


if __name__ == '__main__':
    main()
