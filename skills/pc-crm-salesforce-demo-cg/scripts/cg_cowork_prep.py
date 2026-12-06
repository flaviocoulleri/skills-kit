"""Prepara una org nueva para los datos de Cowork de la demo CG:

  python cg_cowork_prep.py <alias>

  1. Si falta, crea Sell_Out_Mensual__c (objeto + 7 campos) con createMetadata (síncrono). Si responde "admin operation already in progress"
     hay un despliegue de metadata en curso o trabado en la org: esperar y reintentar (en una org recién creada la cola puede tardar ~20 min).
     No cancelar despliegues ajenos.
  2. Da permisos de objeto y de campo a todos los perfiles internos. Sin esto los campos existen pero no se ven (el describe no los lista).

Después: python cg_build.py --org cg2 --spec spec.json --manifest <manifiesto> --replicate-only <alias>
"""
import os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cg_org import Org

o = Org(sys.argv[1] if len(sys.argv) > 1 else 'coworker')
URL = f'{o.inst}/services/Soap/m/62.0'
FIELDS = ['Cuenta__c', 'Producto__c', 'Mes__c', 'Piezas_Vendidas__c', 'Venta_Sell_Out__c', 'Inventario_Tienda__c', 'Fuente__c']


def soap(items):
    env = ('<?xml version="1.0" encoding="UTF-8"?><soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" '
           'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:m="http://soap.sforce.com/2006/04/metadata">'
           f'<soapenv:Header><m:SessionHeader><m:sessionId>{o.tok}</m:sessionId></m:SessionHeader></soapenv:Header>'
           f'<soapenv:Body><m:createMetadata>{"".join(items)}</m:createMetadata></soapenv:Body></soapenv:Envelope>')
    req = urllib.request.Request(URL, data=env.encode('utf-8'), headers={'Content-Type': 'text/xml; charset=UTF-8', 'SOAPAction': '""'})
    try:
        return urllib.request.urlopen(req, timeout=300).read().decode('utf-8')
    except urllib.error.HTTPError as e:
        return e.read().decode('utf-8')


def meta(inner, t):
    return f'<m:metadata xsi:type="m:{t}">{inner}</m:metadata>'


def fld(name, label, typ, extra=''):
    return meta(f'<m:fullName>Sell_Out_Mensual__c.{name}</m:fullName><m:label>{label}</m:label><m:type>{typ}</m:type>{extra}', 'CustomField')


def report(tag, r):
    ok, msg = re.findall(r'<success>(.*?)</success>', r), re.findall(r'<message>(.*?)</message>', r)
    print(tag, 'ok' if ok and all(x == 'true' for x in ok) else f'FALLÓ {msg[:2]}')
    return bool(ok) and all(x == 'true' for x in ok)


if not o.desc('Sell_Out_Mensual__c'):
    obj = meta('<m:fullName>Sell_Out_Mensual__c</m:fullName><m:label>Sell-out mensual</m:label><m:pluralLabel>Sell-out mensual</m:pluralLabel>'
               '<m:deploymentStatus>Deployed</m:deploymentStatus><m:sharingModel>ReadWrite</m:sharingModel>'
               '<m:description>Sell-out mensual por cliente y producto, con inventario en tienda al cierre del mes.</m:description>'
               '<m:enableReports>true</m:enableReports><m:enableSearch>true</m:enableSearch><m:enableBulkApi>true</m:enableBulkApi>'
               '<m:enableStreamingApi>true</m:enableStreamingApi>'
               '<m:nameField><m:label>Folio</m:label><m:type>AutoNumber</m:type><m:displayFormat>SO-{0000}</m:displayFormat></m:nameField>', 'CustomObject')
    if not report('objeto', soap([obj])):
        raise SystemExit('No se pudo crear el objeto (ver mensaje); reintentar más tarde.')
    lk = '<m:relationshipLabel>Sell-out mensual</m:relationshipLabel><m:relationshipName>Sell_Out_Mensual</m:relationshipName><m:deleteConstraint>SetNull</m:deleteConstraint>'
    report('campos', soap([
        fld('Cuenta__c', 'Cuenta', 'Lookup', '<m:referenceTo>Account</m:referenceTo>' + lk),
        fld('Producto__c', 'Producto', 'Lookup', '<m:referenceTo>Product2</m:referenceTo>' + lk),
        fld('Mes__c', 'Mes', 'Date'),
        fld('Piezas_Vendidas__c', 'Piezas vendidas (sell-out)', 'Number', '<m:precision>18</m:precision><m:scale>0</m:scale>'),
        fld('Venta_Sell_Out__c', 'Venta sell-out', 'Currency', '<m:precision>18</m:precision><m:scale>2</m:scale>'),
        fld('Inventario_Tienda__c', 'Inventario en tienda al cierre', 'Number', '<m:precision>18</m:precision><m:scale>0</m:scale>'),
        fld('Fuente__c', 'Fuente', 'Text', '<m:length>60</m:length>')]))
else:
    print('el objeto ya existe')

# permisos en perfiles internos (el de administrador con Modify All Data ya tiene acceso: se ignora)
ps = o.q("SELECT Id, Profile.Name FROM PermissionSet WHERE IsOwnedByProfile=true AND Profile.UserLicense.Name='Salesforce'")
n_o = n_f = 0
for p in ps:
    r = o.call('POST', '/sobjects/ObjectPermissions', {'ParentId': p['Id'], 'SobjectType': 'Sell_Out_Mensual__c', 'PermissionsCreate': True, 'PermissionsRead': True,
                                                      'PermissionsEdit': True, 'PermissionsDelete': True, 'PermissionsViewAllRecords': True, 'PermissionsModifyAllRecords': True})
    n_o += bool(isinstance(r, dict) and r.get('success'))
    for f in FIELDS:
        r = o.call('POST', '/sobjects/FieldPermissions', {'ParentId': p['Id'], 'SobjectType': 'Sell_Out_Mensual__c', 'Field': f'Sell_Out_Mensual__c.{f}',
                                                         'PermissionsRead': True, 'PermissionsEdit': True})
        n_f += bool(isinstance(r, dict) and r.get('success'))
o._desc.pop('Sell_Out_Mensual__c', None)
print(f'permisos de objeto {n_o}, de campo {n_f}; campos visibles:', [f for f in (o.desc('Sell_Out_Mensual__c') or {}) if f.endswith('__c')])
