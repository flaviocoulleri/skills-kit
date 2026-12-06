# Patrones de SF CLI para CG Cloud (Windows)

Todo se corre desde el tool **PowerShell**, cargando los helpers de la skill:

```powershell
. "$env:USERPROFILE\.claude\skills\pc-crm-salesforce-demo-cg\scripts\cg_helpers.ps1"
$global:CgOrg = 'cg2'
```

## 1. Confirmar org y namespace CG
```powershell
sf org list --skip-connection-status     # nunca sin el flag: el ping tarda 2+ minutos
CgQuery "SELECT COUNT() FROM cgcloud__Promotion_Template__c"   # si falla con INVALID_TYPE, la org no tiene CG Cloud: avisar y frenar
```
El mydomain para los links sale de `sf org display -o <alias> --json` (`instanceUrl`). En cg2 es `https://pr1773313732746.lightning.force.com`.

## 2. Resolver configuración por nombre (nunca copiar Ids entre orgs)
```powershell
$so   = (CgQuery "SELECT Id FROM cgcloud__Sales_Organization__c WHERE Name='0001'")[0].Id
$rtP  = (CgQuery "SELECT Id FROM RecordType WHERE SobjectType='cgcloud__Promotion__c' AND DeveloperName='SellablePromotion'")[0].Id
$tpl  = CgQuery "SELECT Id, Name, cgcloud__Selectable_Promotion__c, cgcloud__Anchor_Type__c FROM cgcloud__Promotion_Template__c WHERE cgcloud__Active__c=true AND cgcloud__Sales_Org__c='0001'"
$jobs = CgQuery "SELECT Id, Name, cgcloud__Description_Language_1__c FROM cgcloud__Job_Definition_Template__c"
```

## 3. Validation rules antes de escribir
```powershell
CgQuery -Tooling "SELECT ValidationName, ErrorMessage FROM ValidationRule WHERE EntityDefinition.QualifiedApiName='cgcloud__Tactic_Product__c' AND Active=true"
# fórmula de una regla puntual:
(CgQuery -Tooling "SELECT Metadata FROM ValidationRule WHERE Id='<Id>'")[0].Metadata.errorConditionFormula
```
Repetir para `cgcloud__Promotion__c`, `Product2` y `Visit` si un insert falla con `FIELD_CUSTOM_VALIDATION_EXCEPTION`.

## 4. Escritura
- **Un registro**: `$id = CgInsert 'cgcloud__Promotion__c' @{ ... }` (lanza excepción con el mensaje si falla).
- **Varios** (hasta 200): `CgComposite 'POST' @( (CgRec 'Product2' @{...}), ... )` y revisar `success` de cada resultado. Para actualizar, `'PATCH'` con `Id` en cada registro.
- Los textos con tildes van tal cual en los hashtables: `CgEscape` los convierte a `\uXXXX` en runtime. **No** escribir un JSON a mano con el tool Write con `ó`: el tool lo convierte en `ó` real y el acento se corrompe ("RevoluciÃ³n").
- **Borrar**: `CgDelete 'Visit' '<Id>'` de a uno. El DELETE composite con `?ids=...&allOrNone=true` falla porque el `&` se interpreta en cmd.
- Si una llamada tarda más de 2 minutos (subida de imágenes, loops grandes), correrla con `run_in_background` y leer el output al terminar.

## 5. SOQL: gotchas
- No se puede agrupar por `Relacion__r.Name`: agrupar por el Id (`GROUP BY cgcloud__Promotion__c`) y mapear el nombre aparte.
- Los alias solo valen en agregados (`COUNT(Id) n`), no en campos sueltos.
- `ConvertFrom-Json` de PowerShell 5.1 a veces muestra tildes como "Ã³" en consola aunque estén bien guardadas. Para saber si se corrompieron, comparar el **largo** del texto guardado con el esperado (`CgCheckText`).

## 6. Verificación post-write
```powershell
# Promociones de la cuenta con su táctica y cantidad de productos
CgQuery "SELECT Name, cgcloud__Slogan_Language_1__c, cgcloud__Promotion_Template__r.Name, cgcloud__Date_From__c, cgcloud__Date_Thru__c FROM cgcloud__Promotion__c WHERE cgcloud__Anchor_Account__c='<AccId>'"
CgQuery "SELECT cgcloud__Tactic__r.cgcloud__Promotion__c p, COUNT(Id) n FROM cgcloud__Tactic_Product__c WHERE cgcloud__Tactic__r.cgcloud__Promotion__r.cgcloud__Anchor_Account__c='<AccId>' GROUP BY cgcloud__Tactic__r.cgcloud__Promotion__c"
# Nada de otras demos colgando de la cuenta
CgQuery "SELECT cgcloud__Product__r.Name FROM cgcloud__Tactic_Product__c WHERE cgcloud__Tactic__r.cgcloud__Promotion__r.cgcloud__Anchor_Account__c='<AccId>'"
CgQuery "SELECT Name, cgcloud__Subject__c, Status FROM Visit WHERE AccountId='<AccId>'"
```

## 7. Links
| Qué | URL |
|---|---|
| Registro | `<mydomain>/lightning/r/<Objeto>/<Id>/view` |
| Promociones de la cuenta | `<mydomain>/lightning/r/Account/<AccId>/related/cgcloud__Promotions__r/view` |
| Visitas | `<mydomain>/lightning/o/Visit/home` |
| Promotion Templates | `<mydomain>/lightning/o/cgcloud__Promotion_Template__c/list` |
| Tactic Templates | `<mydomain>/lightning/o/cgcloud__Tactic_Template__c/list` |
| Maps | `<mydomain>/lightning/n/maps__Maps` |
