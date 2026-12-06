# Patrones de CLI (Salesforce CLI en Windows)

Mismo patron que `pc-crm-salesforce-demo-sales`. En Windows `sf` vive en una ruta con
espacios, lo que rompe la invocacion directa desde **bash** con SOQL complejo.

## Bash vs. PowerShell

- **Tool PowerShell disponible** → invocar `sf` **directo**, sin workaround. Parsear con
  `ConvertFrom-Json`. Es lo mas simple:

  ```powershell
  $d = sf sobject describe -s Vehicle -o <alias> --json 2>$null | ConvertFrom-Json
  $d.result.fields | Where-Object { $_.createable -and -not $_.nillable -and -not $_.defaultedOnCreate } |
    ForEach-Object { "{0} | {1} | {2}" -f $_.name, $_.type, ($_.referenceTo -join ',') }
  ```

- **Solo tool Bash** → escribir un `.bat` temporal y ejecutarlo con `cmd //c`, output a
  `python` para extraer lo justo:

  ```bash
  cat > /tmp/q.bat << 'EOF'
  @echo off
  sf data query -q "SELECT Id FROM ServiceTerritory WHERE IsActive=true LIMIT 5" -o <alias> --json
  EOF
  cmd //c /tmp/q.bat 2>/dev/null | python -c "import sys,json; [print(r['Id']) for r in json.load(sys.stdin)['result']['records']]"
  ```

  Excepcion: `sf org list --json` no necesita `.bat`.

**Nota de encoding (PowerShell)**: forzar `[Console]::OutputEncoding =
[System.Text.Encoding]::UTF8` al inicio del script si se comparan Labels con tildes/ñ.
Si se redirige `sf` a archivo, el warning de "CLI update available" puede quedar antes
del JSON — ubicar el inicio real buscando la linea que es exactamente `{`.

---

## 1. Org

```
sf org list --json        # mostrar solo connectedStatus == "Connected"
sf org display -o <alias> --json   # capturar instanceUrl para los links del reporte
```

`instanceUrl` (`https://<mydomain>.my.salesforce.com`) → dominio Lightning
`https://<mydomain>.lightning.force.com`. La consola de Field Service es
`<dominio-lightning>/lightning/n/FSL__FieldService`.

---

## 2. Describe de objeto (schema real, nunca hardcodear)

Para cada objeto que el skill escribe: `Lead`, `Opportunity`, `Account`, `Contact`,
`Asset`, `Vehicle`, `VehicleDefinition`, `Product2`, `WorkOrder`, `WorkOrderLineItem`,
`ServiceAppointment`, `AssignedResource`, `AssetWarranty`, `WorkPlan`, `WorkPlanTemplate`,
`WorkPlanTemplateEntry`, `WorkStep`, `WorkStepTemplate`, `CampaignMember`,
`AssetMilestone`, `ProductRelatedMaterial`, `PricebookEntry`, `OpportunityLineItem`,
`Quote`, `QuoteLineItem`, `Task`, `Event`, `ContentVersion`.

### 2d. Related lists de un Lightning page (para saber que objeto/campo las alimenta)

```powershell
sf api request rest "/services/data/v62.0/sobjects/Vehicle/describe/layouts/" -o <alias> |
  ConvertFrom-Json | ForEach-Object { $_.layouts.relatedLists } |
  Select-Object name, sobject, field, label
```

Asi se descubrio que en `Vehicle`: "Installed Parts & Accessories" = `ProductRelatedMaterial`,
"Compatible Parts & Accessories" = `ProductRelatedComponent`, "Test Drive Appointments" =
`ServiceAppointment` (que se cuelga del **Asset** del vehiculo).

```powershell
$d = sf sobject describe -s <ObjectApiName> -o <alias> --json 2>$null | ConvertFrom-Json
# obligatorios tecnicos:
$d.result.fields | Where-Object { $_.createable -and -not $_.nillable -and -not $_.defaultedOnCreate }
# record types disponibles:
$d.result.recordTypeInfos | Where-Object { $_.available } | Select-Object name, developerName
# valores de un picklist:
($d.result.fields | Where-Object { $_.name -eq '<Field>' }).picklistValues | Where-Object { $_.active } | Select-Object value
```

Cachear por objeto en `orgMeta` — no describir dos veces.

### 2e. Validar los campos ANTES de correr un script Apex

Un campo inexistente en Apex anonimo es **error de compilacion**: no corre ninguna linea
(paso con `Contract.Name` en 2026-10-01). Antes de cada script, comparar los campos que usa
contra el describe:

```powershell
$used = @{ 'Contract'='AccountId,StartDate,ContractTerm,Status,Description'; 'Claim'='Name,ClaimType,ClaimTypeCode,UsageType' }
foreach($s in $used.Keys){ $names = (sf sobject describe -s $s -o <alias> --json 2>$null | ConvertFrom-Json).result.fields | % name
  "$s missing: " + (($used[$s].Split(',') | ? { $_ -notin $names }) -join ',') }
```

### 2a. Confirmar que Auto IDO + Field Service estan en el org

```powershell
# person account RT:
sf data query -q "SELECT Id, IsPersonAccount FROM Account WHERE RecordType.DeveloperName='Auto_IDO_Consumer' LIMIT 1" -o <alias> --json
# Field Service:
sf sobject describe -s ServiceAppointment -o <alias> --json   # si falla INVALID_TYPE -> FSL no habilitado, avisar
sf data query -q "SELECT COUNT(Id) c FROM ServiceTerritory WHERE IsActive=true" -o <alias> --json
```

Si algo de esto falla → **avisar al usuario antes de escribir nada**, no inventar la infra.

### 2b. Match de VehicleDefinition por marca

```powershell
sf data query -q "SELECT Id, Name FROM VehicleDefinition WHERE Name LIKE '%<marca>%' ORDER BY Name DESC" -o <alias> --json
```

Sin match para la marca pedida → crear las `VehicleDefinition` que falten (ver
`write-map.md`).

### 2c. Tecnicos de un territorio

```powershell
sf data query -q "SELECT ServiceResourceId, ServiceResource.Name FROM ServiceTerritoryMember WHERE ServiceTerritory.Name='<territorio>' AND ServiceResource.ResourceType='T'" -o <alias> --json
```

---

## 3. Insercion (Apex anonimo, un script encadenado por lote de dependencias)

`Database.insert(records, false)` para exito parcial + reporte registro por registro.
Reusar Ids ya insertados en el mismo script para resolver dependencias sin round-trips.

**Gotcha**: en Apex anonimo un metodo helper **no puede ser `static`** (`static can
only be used on methods of a top level type`). Instanciar el helper una vez.

**Gotcha (transaccion)**: todo el script anonimo corre como **una** transaccion — una
excepcion no capturada (p. ej. un `insert` directo que choca con `DUPLICATE_VALUE`) hace
**rollback de todo** lo insertado antes. Para objetos que pueden preexistir
(`PricebookEntry`, `CampaignMember`, `ProductRelationshipType`, `UnitOfMeasure`), hacer
`SELECT` de pre-check y reusar el Id; el resto en `Database.insert(list, false)`.

**Gotcha (direcciones)**: si el org tiene State/Country picklists activados, setear
`*CountryCode` con el ISO (`GT`, `MX`, ...) y NO los campos de texto `*State`/`*Country`
(tiran `FIELD_INTEGRITY_EXCEPTION`). Omitir el State si el pais no tiene subdivisiones.

```apex
public class DemoUtil {
    public void report(String label, List<Database.SaveResult> rs) {
        Integer ok = 0, fail = 0;
        for (Database.SaveResult r : rs) {
            if (r.isSuccess()) ok++;
            else { fail++; for (Database.Error e : r.getErrors()) System.debug('FAIL ' + label + ': ' + e.getStatusCode() + ' ' + e.getMessage()); }
        }
        System.debug('SUMMARY ' + label + ': ok=' + ok + ' fail=' + fail);
    }
}
DemoUtil du = new DemoUtil();
```

Imprimir los Ids clave con prefijo grepeable: `System.debug('RESULT_PERSONACCT_ID:' + pa.Id);`
Filtrar el log por el patron exacto `|USER_DEBUG|` **y** el prefijo propio (`RESULT_`/
`SUMMARY`/`FAIL`) — el log de `sf apex run` trae ruido de otros procesos del org.

### 3a. Person Account

```apex
Id consumerRt = [SELECT Id FROM RecordType WHERE SobjectType='Account' AND DeveloperName='Auto_IDO_Consumer' LIMIT 1].Id;
Account pa = new Account(
    RecordTypeId = consumerRt,
    FirstName = '...', LastName = '...',
    PersonEmail = '...', PersonMobilePhone = '...',
    PersonMailingCity = '...', PersonMailingState = '...'
    /* Auto_IDO_Customer_Status__c y demas: usar el API name real del describe */
);
insert pa;
Id personContactId = [SELECT PersonContactId FROM Account WHERE Id = :pa.Id].PersonContactId;
System.debug('RESULT_PERSONACCT_ID:' + pa.Id);
System.debug('RESULT_PERSONCONTACT_ID:' + personContactId);
```

### 3b. Cadena Asset -> Vehicle

```apex
Asset a = new Asset(Name='2026 <Marca> <Modelo> - VIN ...4471', AccountId=pa.Id, ContactId=personContactId, Status='Registered');
insert a;
Vehicle v = new Vehicle(
    Name = a.Name,
    AssetId = a.Id,
    VehicleDefinitionId = vdNewId,          // reuso del catalogo o VehicleDefinition creada
    VehicleIdentificationNumber = '5XXGT4L37MG000001',   // 17 chars, plausible
    CurrentOwnerId = pa.Id,
    Status = 'Registered',
    ConditionType = 'New'
);
insert v;
```

### 3c. WorkOrder -> ServiceAppointment -> AssignedResource

```apex
WorkOrder wo = new WorkOrder(
    Subject='First Scheduled Maintenance - <Modelo>',
    AccountId=pa.Id, ContactId=personContactId, AssetId=a.Id,
    ServiceTerritoryId=stId, WorkTypeId=wtMaintId, Pricebook2Id=pbId,
    Status='Completed', Priority='Medium',
    Opportunity__c = oppWonId          // API name real del describe (puede variar)
);
insert wo;

ServiceAppointment sa = new ServiceAppointment(
    ParentRecordId = wo.Id,
    EarliestStartTime = System.now().addDays(-21),
    DueDate = System.now().addDays(-19),
    SchedStartTime = System.now().addDays(-20),
    SchedEndTime = System.now().addDays(-20).addHours(1),
    ActualStartTime = System.now().addDays(-20),
    ActualEndTime = System.now().addDays(-20).addHours(1),
    ServiceTerritoryId = stId, ContactId = personContactId, WorkTypeId = wtMaintId,
    Status = 'Completed'
);
insert sa;

insert new AssignedResource(ServiceAppointmentId = sa.Id, ServiceResourceId = techId);
```

`EarliestStartTime` y `DueDate` son **obligatorios** en `ServiceAppointment`. Para el
appointment futuro: `Status='Scheduled'`, tiempos `System.now().addDays(+N)`, sin
campos `Actual*`.

### 3c-bis. WorkOrder completo (Line Items + Work Plan) — acoplado de FSL

```apex
// El WO ya lleva Pricebook2Id (arriba) — obligatorio antes de los line items
PricebookEntry pbePart = [SELECT Id FROM PricebookEntry
    WHERE Pricebook2Id = :pbId AND Product2Id = :partProdId LIMIT 1];   // pre-check / crear si falta
insert new WorkOrderLineItem(
    WorkOrderId = wo.Id, PricebookEntryId = pbePart.Id,   // NO Product2Id directo
    Quantity = 1, UnitPrice = 180, Status = 'Completed', Subject = 'Kit de servicio'
);

// Work Plan (si Dynamic Work Plans esta habilitado)
WorkPlanTemplate wpt = new WorkPlanTemplate(Name='Inspeccion de mantenimiento programado - <Modelo>', IsActive=true);
insert wpt;
WorkStepTemplate st1 = new WorkStepTemplate(Name='Revision de frenos', IsActive=true);
insert st1;
insert new WorkPlanTemplateEntry(WorkPlanTemplateId=wpt.Id, WorkStepTemplateId=st1.Id, ExecutionOrder=1);
WorkPlan wp = new WorkPlan(Name=wpt.Name, ParentRecordId=wo.Id, WorkOrderId=wo.Id);
insert wp;
insert new WorkStep(WorkPlanId=wp.Id, Name=st1.Name, ExecutionOrder=1, Status='Completed');
```

Despues de insertar el/los `WorkOrder`, **limpiar** lo que el org auto-genera:

```apex
delete [SELECT Id FROM ServiceAppointment WHERE ParentRecordId IN :woIds AND Status = 'None'];
// y por cada SA real, dejar solo el AssignedResource del tecnico elegido:
for (ServiceAppointment s : [SELECT Id, (SELECT Id, ServiceResourceId FROM ServiceResources) FROM ServiceAppointment WHERE ParentRecordId IN :woIds]) {
    List<AssignedResource> extra = new List<AssignedResource>();
    for (AssignedResource ar : s.ServiceResources) if (ar.ServiceResourceId != chosenTechBySa.get(s.Id)) extra.add(ar);
    delete extra;
}
```

### 3d. Ejecutar (forma robusta, confirmada 2026-09-30)

1. Escribir el `.apex` fuente con tildes normales usando la herramienta Write (un heredoc
   de bash con texto largo en espanol fallo con "unexpected EOF").
2. Convertir todo caracter no-ASCII a `\uXXXX` (Apex lo acepta en literales de string; si
   no, los acentos se guardan corruptos):
   ```python
   src = open(src_path, encoding='utf-8').read()
   out = ''.join(c if ord(c) < 128 else '\\u%04x' % ord(c) for c in src)
   open(out_path, 'w', encoding='ascii').write(out)
   ```
3. Correr redirigiendo a archivo y **parsear con Python**, no con `ConvertFrom-Json` de
   PowerShell 5.1 (devolvio `$null` en silencio sobre un log grande y parecio un error de
   compilacion):
   ```powershell
   cmd /c "sf apex run -f `"<ruta>\s1.apex`" -o <alias> --json > `"<ruta>\s1.out.json`" 2>nul"
   python parse.py "<ruta>\s1.out.json"
   ```
   `parse.py`: cortar todo lo anterior al primer `{`, `json.loads`, y si existe `result`
   imprimir `compileProblem`/`exceptionMessage` + las lineas de `logs` que contengan
   `|USER_DEBUG|` y `RESULT_`/`SUMMARY`/`FAIL`. Si no hay `result`, el error de compilacion
   viene en `data.compileProblem`.
4. **Si el parseo falla, no re-ejecutes el script**: primero consulta si los registros ya
   existen. En la corrida Renault el primer intento corrio bien, el parser fallo, y
   re-ejecutar habria duplicado todo.

### 3d-bis. Ejecutar (forma original)

```powershell
sf apex run -f "C:\ruta\absoluta\script.apex" -o <alias> --json
```

El path del `.apex` debe ser **ruta absoluta de Windows**.

---

## 4. Verificacion post-write

```powershell
sf data query -q "SELECT Id, AssetId, VehicleDefinitionId, VehicleIdentificationNumber, CurrentOwnerId FROM Vehicle WHERE Id='<id>'" -o <alias> --json
sf data query -q "SELECT Id, ParentRecordId, Status, ActualStartTime FROM ServiceAppointment WHERE Id='<id>'" -o <alias> --json
sf data query -q "SELECT Id, ServiceAppointmentId, ServiceResourceId FROM AssignedResource WHERE ServiceAppointmentId='<id>'" -o <alias> --json
```

Si un obligatorio (tecnico o de negocio, segun `write-map.md`) quedo vacio por una
validation rule / FLS → no dar el registro por bueno; corregir o escalar al usuario
diciendo exactamente que campo fallo y por que.
