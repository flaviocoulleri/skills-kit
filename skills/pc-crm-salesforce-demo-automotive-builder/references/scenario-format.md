# Formato del escenario (scripts/demo.py)

El escenario es un JSON con todos los registros de la demo. `scripts/demo.py` lo valida contra
la org (preflight), lo carga por lotes con un cargador Apex generico (`scripts/loader.apex`),
guarda el estado por org para poder re-ejecutar o borrar, y corre las fechas cuando la demo
envejece. **No se escribe Apex a mano por corrida**: se completa el JSON.

Punto de partida: copiar `examples/lepic-renault.json` (escenario real completo, 196 registros
en 7 fases, validado en `automotive2026`; la version 1.4.0 de 136 registros tambien en `coworker`) y reemplazar marca, modelos, comprador y dealer.
`examples/smoke-test.json` es la prueba minima del motor.

Guardar el escenario de cada demo en `Documents/demos/<cliente>/<cliente>.json`; ahi quedan
tambien el estado (`<cliente>.<org>.state.json`), la cache de describes (`.sfcache/`) y los
Apex generados (`.apex/`).

## Comandos

```bash
python <skill>/scripts/demo.py preflight <escenario.json> --org <alias>            # valida, no escribe
python <skill>/scripts/demo.py run       <escenario.json> --org <alias>            # carga (o completa / actualiza)
python <skill>/scripts/demo.py refresh   <escenario.json> --org <alias> --anchor YYYY-MM-DD
python <skill>/scripts/demo.py status    <escenario.json> --org <alias>
python <skill>/scripts/demo.py teardown  <escenario.json> --org <alias> [--dry-run]
```

Opciones: `--phase <nombre>` (solo una fase), `--dry-run` (genera los .apex sin ejecutar),
`--verbose` (detalle de la revision). La salida por default es compacta para gastar pocos
tokens: totales, omisiones resumidas y solo FAIL/ERROR.

- `run` corre `preflight` primero y **no escribe nada si hay errores**.
- Re-ejecutar `run` es seguro: lo que ya existe (segun el estado) se **actualiza** con los campos
  editables; lo que fallo o falta se **crea**. Nunca duplica.
- `refresh --anchor <fecha de la demo>` recalcula todas las fechas `$d`/`$dt` y las actualiza.
  No reenvia estados ni campos que cambia un paso posterior (ver `then` / `update`).
- `teardown` borra lo creado (hijos primero), deja lo que solo se "matcheo" o modifico, y
  restaura los registros preexistentes marcados con `restore`.

## Estructura

```json
{
  "scenario": "lepic-renault",
  "anchor": "2026-10-01",                       // fecha base de $d/$dt (default: hoy)
  "timezone": "America/Argentina/Buenos_Aires", // horas de $dt en la zona del dealer
  "utc_offset": "-03:00",                       // respaldo si Python no tiene tzdata
  "constants": { "pricebook": { "soql": "SELECT Id FROM Pricebook2 WHERE IsStandard = true LIMIT 1" },
                 "algo_fijo": "001..." },
  "orgs": { "coworker": { "constants": { ... }, "skip": ["AssetMilestone"] } },
  "phases": [ { "name": "catalogo", "records": [ ... ], "cleanup": [ "SELECT Id FROM ..." ] } ]
}
```

### Registro

| Clave | Uso |
|---|---|
| `key` | Nombre unico del registro dentro del escenario (se usa en `@key`) |
| `sobject` | API name del objeto |
| `fields` | Campos y valores. Prefijo `?` = **opcional**: si el campo no existe en la org (o su valor no se resuelve) se omite con aviso en vez de error. Si es una `@referencia` a un registro que fallo, el cargador omite solo ese campo (`INFO_SKIP_OPTIONAL`) y crea el registro igual: usarlo para enganchar piezas nuevas a registros del nucleo sin arrastrarlos en cascada |
| `then` | Lista de updates en orden, solo al crear: `[{"Status": "Activated"}, {"Status": "Delivered"}]`. Para estados que no se pueden insertar directo |
| `update` | En vez de crear, modifica un registro existente: `"@key"` (uno del escenario) o `"$c:const"` (uno de la org). Se aplica una sola vez |
| `restore` | Con `update` a un registro preexistente: guarda los valores originales y `teardown` los restaura |
| `match` | SOQL de pre-chequeo: si devuelve fila, se reusa ese Id (no se crea ni se borra). Para `PricebookEntry`, `CampaignMember`, etc. |
| `optional` | `true` = si el objeto no existe en la org, se omite (y tambien lo que dependa de el) |
| `insertOnly` | Campos que no se reenvian al re-ejecutar |
| `skipOrgs` | Lista de orgs donde no se crea |

### Valores especiales

| Valor | Resultado |
|---|---|
| `"@key"` | Id del registro `key` (de esta corrida o de una anterior, via estado) |
| `"@key.Campo"` | Un campo de ese registro, leido de la org (p. ej. `"@pa.PersonContactId"`) |
| `"$c:nombre"` | Constante (literal o SOQL, con override por org) |
| `"$rt:Objeto.DeveloperName"` | Id de record type activo |
| `"$d:-78"` | Fecha = ancla - 78 dias |
| `"$dt:+6@09:00"` | Fecha-hora = ancla + 6 dias a las 09:00 **hora del dealer** (`timezone`), enviada en UTC |
| `"$me"` | Usuario que corre el script (`UserInfo.getUserId()`) |
| `{"$oneOf": ["Negociación", "Negotiation"]}` | El primer valor valido en la org (picklists, record types, constantes) |

Texto con tildes: escribir normal; el motor lo escapa. `VersionData` de `ContentVersion`: texto
plano, el motor lo pasa a base64.

### Adaptaciones automaticas entre orgs

- `XCountryCode` → `XCountry` con el nombre del pais si la org no tiene picklists de pais.
  `XStateCode` → `XState`.
- Picklists: un valor que no existe es **error** si el picklist es restringido y aviso si no.
- Obligatorios: se chequean `createable && !nillable && !defaultedOnCreate`. Excepciones que
  completa la plataforma: `ContentVersion.ContentDocumentId`, `Case/Entitlement/WorkOrder.BusinessHoursId`.
- El insert usa `DuplicateRuleHeader.AllowSave = true` (las reglas de duplicados no frenan la demo).

## Gotchas que el formato ya resuelve

- **Service Appointments**: crear sin `Status`, insertar el `AssignedResource`, y avanzar con un
  registro `update: "@sa"` con `then` Scheduled → Dispatched → In Progress → Completed (vale en
  `automotive2026` y en `coworker`).
- **Estados que no se insertan directo** (Order Activated/Delivered, Contract Activated/Negotiating):
  insertar en Draft y usar `then` (Contract) o un registro `update` despues de los items (Order).
- **Limpieza de lo auto-creado por el WorkOrder**: `cleanup` de la fase con SOQL (SA `Status='None'`,
  `WorkOrderLineItem` con `Quantity = null`, WorkPlans genericos).
- **Archivos**: `ContentVersion` no se actualiza al re-ejecutar; `teardown` borra su `ContentDocument`.
- **ClaimItem** exige `FaultDate` (validacion de la org, no aparece como obligatorio en el describe).
- **Supplier Recovery Claim** sin `ClaimItem` termina `Rejected` por automatizacion: darle un item.
- **Marca/modelo/ano/version del Vehicle**: se ven si el `Product2` del modelo tiene `MakeName`,
  `ModelName`, `ModelYear`, `VehicleTrimLevel` (el Vehicle los lee en vivo).
- **WarrantyTerm**: cada `XCovered` (Parts/Labor/Expenses) exige su `XCoveredDuration` y
  `XCoveredUnitOfTime`; un `ExpensesCovered: 0` suelto da `UNKNOWN_EXCEPTION`. Omitirlo.
- **ProductServiceCampaignItem**: un solo destino (`VehicleId` **o** `AssetId` **o**
  `SerializedProductId` **o** `Product2Id`); con dos da `FIELD_INTEGRITY_EXCEPTION`. Usar `VehicleId`.
- **RecordAlert**: `RecordAlertCategory` no es createable; la categoria sale de alertas
  existentes por constante con `"field": "RecordAlertCategoryId"`. La alerta solo se ve
  mientras `ValidUntilDate` sea futura (`refresh` la corre).
- **Appraisal / AppraisalItem / AppraisalAdjustment**: varios picklists vienen sin valores y no
  restringidos (`PurposeType`, `Status`, `MakeName`, `ConditionType`, `Type`...): aceptan texto
  libre y el preflight no los valida.

## Receta: tecnicos con nombre local (Fase 1, opcional)

```json
{ "key": "tech_rename1", "sobject": "ServiceResource", "update": "$c:tech_maint", "restore": true,
  "fields": { "Name": "Martín Gómez" } },
{ "key": "tech_rename2", "sobject": "ServiceResource", "update": "$c:tech_batt", "restore": true,
  "fields": { "Name": "Javier Ruiz" } }
```

Va en la primera fase. `teardown` restaura los nombres originales. El cambio se ve en todas
las demos del org mientras dure: avisarlo y hacer teardown (o restaurar) al terminar la demo.
