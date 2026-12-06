"""Auditoría de mezclas: detecta datos de otras demos o de otro rubro colgando de las cuentas de la demo.

Uso:
  python cg_audit.py --org cg2 --manifest cg_manifest_<slug>.json        # chequeo completo (productos permitidos = los del manifiesto)
  python cg_audit.py --org cg2 --account 001... [--account 001...]         # solo búsqueda de términos de otras demos
  [--extra-terms "Snacks,Galletas"]

Revisa: productos de tácticas, tiendas de promociones, promociones ajenas ancladas a la cuenta, líneas de
oportunidad/cotización/orden, surtido, tareas de visita, asunto de visitas, pedidos CG ligados a las visitas,
títulos de archivos y asuntos/nombres de oportunidades, eventos, tareas y emails de contactos.
Sale con código 1 si encuentra algo.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from cg_org import Org, ids_in

# Términos de otras demos ya vistas en cg2 (agregar acá cada vez que aparezca una nueva mezcla).
BLACKLIST = ['Diana', 'YPF', 'Cabrales', 'Kroger', 'Empower', 'Upples', 'Lopples', 'Flash Drinks', 'Flashy', 'Dash ',
             'Toztecas', 'Popuseria', 'Popusería', 'Olímpica', 'Súper Selectos', 'Limella', 'Crazy Drinks', 'Pure Choc',
             'PLOP', 'Cola', 'Galletas', 'Botanas', 'Café', 'Lácteos', 'Alimentos', 'Superbowl', 'Tienda la norteña', 'Martha']


def terms_for(man, extra):
    own = ' '.join(x.get('label', '') for x in man.get('created', [])).lower() if man else ''
    return [t for t in BLACKLIST + extra if t.strip() and t.strip().lower() not in own]


def hits(text, terms):
    t = (text or '').lower()
    return [x.strip() for x in terms if x.strip().lower() in t]


def audit(o, man=None, accounts=None, extra=()):
    ids = (man or {}).get('ids', {})
    A = list(accounts or []) or list((ids.get('stores') or {}).values()) + list((ids.get('wholesale') or {}).values())
    if not A:
        return ['auditoría: sin cuentas para revisar']
    P = set((ids.get('products') or {}).values()) | set(ids.get('lines') or [])
    terms = terms_for(man, list(extra))
    probs = []
    accname = {a['Id']: a['Name'] for a in o.q(f'SELECT Id, Name FROM Account WHERE Id IN {ids_in(A)}')}

    def chk_prod(where, rows, fid='ProductId', fname=None):
        for r in rows:
            pid = r.get(fid)
            nm = (r.get(fname.split('.')[0]) or {}).get('Name') if fname else pid
            if P and pid and pid not in P:
                probs.append(f'{where}: producto ajeno "{nm}"')
            elif not P and hits(nm, terms):
                probs.append(f'{where}: producto "{nm}" ({", ".join(hits(nm, terms))})')

    promos = o.q(f'SELECT Id, Name, cgcloud__Slogan_Language_1__c FROM cgcloud__Promotion__c WHERE cgcloud__Anchor_Account__c IN {ids_in(A)}')
    mine = set(p for p in (ids.get('promotions') or []) if p)
    for p in promos:
        if man and p['Id'] not in mine:
            probs.append(f"Promoción ajena anclada a la cuenta: {p['Name']} \"{p['cgcloud__Slogan_Language_1__c']}\"")
        elif hits(p['cgcloud__Slogan_Language_1__c'], terms):
            probs.append(f"Promoción {p['Name']}: lema con {hits(p['cgcloud__Slogan_Language_1__c'], terms)}")
    pids = [p['Id'] for p in promos]
    chk_prod('Táctica', o.q(f'SELECT cgcloud__Product__c, cgcloud__Product__r.Name FROM cgcloud__Tactic_Product__c WHERE cgcloud__Tactic__r.cgcloud__Promotion__c IN {ids_in(pids)}'),
             'cgcloud__Product__c', 'cgcloud__Product__r.Name')
    for s in o.q(f'SELECT cgcloud__Store__c, cgcloud__Store__r.Name, cgcloud__Promotion__r.Name FROM cgcloud__Promotion_Store__c WHERE cgcloud__Promotion__c IN {ids_in(pids)}'):
        if s['cgcloud__Store__c'] not in A:
            probs.append(f"{s['cgcloud__Promotion__r']['Name']}: tienda ajena \"{(s.get('cgcloud__Store__r') or {}).get('Name')}\"")
    chk_prod('Oportunidad', o.q(f'SELECT Product2Id, Product2.Name FROM OpportunityLineItem WHERE Opportunity.AccountId IN {ids_in(A)}'), 'Product2Id', 'Product2.Name')
    chk_prod('Cotización', o.q(f'SELECT Product2Id, Product2.Name FROM QuoteLineItem WHERE Quote.AccountId IN {ids_in(A)}'), 'Product2Id', 'Product2.Name')
    chk_prod('Orden', o.q(f'SELECT Product2Id, Product2.Name FROM OrderItem WHERE Order.AccountId IN {ids_in(A)}'), 'Product2Id', 'Product2.Name')
    if o.desc('StoreProduct'):
        chk_prod('Surtido de tienda', o.q(f'SELECT ProductId, Product.Name FROM StoreProduct WHERE AccountId IN {ids_in(A)}'), 'ProductId', 'Product.Name')
    visits = o.q(f'SELECT Id, Name, AccountId, cgcloud__Subject__c FROM Visit WHERE AccountId IN {ids_in(A)}')
    for v in visits:
        an = accname.get(v['AccountId'], '')
        subj = v.get('cgcloud__Subject__c') or ''
        if subj and an.split(' ')[0].lower() not in subj.lower():
            probs.append(f"Visita {v['Name']}: el asunto no corresponde a la cuenta (\"{subj[:70]}\")")
        elif hits(subj, terms):
            probs.append(f"Visita {v['Name']}: asunto con {hits(subj, terms)}")
    vids = [v['Id'] for v in visits]
    chk_prod('Tarea de visita', o.q(f'SELECT cgcloud__Product__c, cgcloud__Product__r.Name FROM cgcloud__Visit_Job__c WHERE cgcloud__Visit__c IN {ids_in(vids)} AND cgcloud__Product__c != null'),
             'cgcloud__Product__c', 'cgcloud__Product__r.Name')
    for od in o.q(f'SELECT Name, cgcloud__Order_Account__c, cgcloud__Order_Account__r.Name FROM cgcloud__Order__c WHERE cgcloud__Visit__c IN {ids_in(vids)}'):
        if od['cgcloud__Order_Account__c'] not in A:
            probs.append(f"Pedido {od['Name']} de \"{(od.get('cgcloud__Order_Account__r') or {}).get('Name')}\" ligado a una visita de la demo")
    # archivos
    ents = A + pids + vids + list(P)
    ss = o.q(f'SELECT cgcloud__Sell_Sheet__c FROM cgcloud__Sales_Folder_Sell_Sheet__c WHERE cgcloud__Sales_Folder__r.cgcloud__Account__c IN {ids_in(A)}')
    ents += [x['cgcloud__Sell_Sheet__c'] for x in ss]
    for i in range(0, len(ents), 150):
        for f in o.q(f'SELECT LinkedEntityId, ContentDocument.Title FROM ContentDocumentLink WHERE LinkedEntityId IN {ids_in(ents[i:i + 150])}'):
            t = f['ContentDocument']['Title']
            if hits(t, terms):
                probs.append(f'Archivo "{t}" ({", ".join(hits(t, terms))})')
    # textos
    for sobj, fld, cond in (('Opportunity', 'Name', 'AccountId'), ('Event', 'Subject', 'WhatId'), ('Task', 'Subject', 'WhatId'),
                            ('Contact', 'Email', 'AccountId'), ('Case', 'Subject', 'AccountId'), ('cgcloud__Sales_Folder__c', 'Name', 'cgcloud__Account__c')):
        for r in o.q(f'SELECT {fld} FROM {sobj} WHERE {cond} IN {ids_in(A)}'):
            if hits(r.get(fld), terms):
                probs.append(f'{sobj} "{r.get(fld)}" ({", ".join(hits(r.get(fld), terms))})')
    return probs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', default='cg2')
    ap.add_argument('--manifest')
    ap.add_argument('--account', action='append')
    ap.add_argument('--extra-terms', default='')
    a = ap.parse_args()
    man = json.load(open(a.manifest, encoding='utf-8')) if a.manifest else None
    probs = audit(Org(a.org), man, a.account, [x for x in a.extra_terms.split(',') if x])
    if probs:
        print('MEZCLAS ENCONTRADAS:\n- ' + '\n- '.join(probs))
        sys.exit(1)
    print('OK: no hay datos de otras demos ni de otro rubro.')


if __name__ == '__main__':
    main()
