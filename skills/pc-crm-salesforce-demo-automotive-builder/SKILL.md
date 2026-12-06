---
name: pc-crm-salesforce-demo-automotive-builder
metadata:
  version: 1.5.0
  last_modified: 2026-10-23
description: >
  Crea un escenario de demo de Salesforce Automotive Cloud para una concesionaria:
  Lead, Person Account + Contacto, 3 Opportunities, Asset + Vehicle nuevo y usado,
  WorkOrder + ServiceAppointment por Field Service, y la ficha 360 de la cuenta
  (contactos relacionados, pedidos, contratos, casos, contratos de servicio y
  reclamaciones de garantia), mas lo que muestran las demos oficiales: tasacion del
  trade-in (Appraisal), prestamo/leasing de la financiera (FinancialAccount), hogar
  (Household), terminos de garantia y codigos de falla, recall de la marca
  (ProductServiceCampaign), alertas del auto conectado en la consola (RecordAlert) y,
  opcional, la flota de una empresa (Fleet). El usuario dice la marca del
  auto y el skill arma todo alrededor de esa marca, resolviendo record types,
  picklists, catalogo de vehiculos, dealer, territorio y tecnicos contra el schema
  real del org. Activar cuando el usuario diga "arma una demo de Automotive", "demo
  de Automotive Cloud", "escenario de concesionaria para la marca X", "demo de
  venta y postventa de autos", "arma un Vehicle con su Work Order y Service
  Appointment", "demo de FSL para automotriz", "pobla la org de automotive con data
  de ejemplo", o pida un recorrido Lead -> Opportunity -> Vehicle -> Field Service
  para una automotriz o dealer. Funciona en espanol e ingles.
---

<!-- Changelog
1.5.0 (2026-10-23): Escenario alineado a lo que muestran las demos oficiales de Automotive
Cloud (Driver/Vehicle Console, Sales Concierge Winter '27, Warranty Claims y Lease Extension
Summer '26). `examples/lepic-renault.json` pasa de 136 a 196 registros y suma: (1) tasacion
del usado (`Appraisal` + `AppraisalItem` + `AppraisalItemAddOn` + `AppraisalAdjustment`, que
cierran en el valor de trade-in de la Opp); (2) prestamo de la financiera de la marca
(`FinancialAccount` + `FinancialAccountParty` + `FinancialAccountBalance` +
`FinancialAccountTransaction` + `FinancialAccountMilestone`); (3) recall de la marca
(`ProductServiceCampaign` + `ProductServiceCampaignItem`, cerrado en el WO de reparacion con un
`WorkOrderLineItem` de campana; Vehicle con `IsRecallOpen`); (4) alertas de la consola
(`RecordAlert` sobre Vehicle, cuenta y prestamo: la telemetria del auto conectado es el
origen del caso de garantia); (5) hogar (Account `Auto_IDO_Household` + ACR +
`PartyRelationshipGroup`); (6) terminos de garantia (`WarrantyTerm` + `ProductWarrantyTerm` +
`WarrantyTermCoverage` con `CodeSet` de codigos de falla + `ProductFaultCode`; el
`AssetWarranty` apunta a su termino); (7) fase `flota` opcional (empresa del comprador con
`Fleet` + `FleetAsset` + `FleetParticipant`, 2 vehiculos y una Opp de ampliacion); (8) guion
de demo de 10 minutos y prompts de Cowork nuevos en el reporte. Motor: un campo opcional
(`?Campo`) con `@referencia` a un registro que fallo ahora se omite (`INFO_SKIP_OPTIONAL`) en
vez de tumbar el registro y todo lo que depende de el (en la primera corrida un
`?WarrantyTermId` fallido arrastro el WO de reparacion, su SA y los Claims). Gotchas nuevos:
`WarrantyTerm` con `ExpensesCovered` sin duracion/unidad da `UNKNOWN_EXCEPTION`;
`ProductServiceCampaignItem` acepta un solo destino (`VehicleId`). Validado con una corrida
completa en `automotive2026` (`Documents/demos/_test-automotive-150`).
1.4.0 (2026-10-06): Motor de escenarios para gastar menos tokens y no repetir errores. El
escenario completo se describe en un JSON y lo carga `scripts/demo.py` + `scripts/loader.apex`
(cargador Apex generico): ya no se escriben ~600 lineas de Apex por corrida. (1) `preflight`
valida campos, picklists (con `$oneOf`), record types, constantes y obligatorios contra el
describe (cacheado por org) antes de escribir; salida compacta. (2) Estado por org
(`<escenario>.<org>.state.json`): re-ejecutar completa lo que fallo sin duplicar; `teardown`
borra en bloque (hijos primero) y restaura registros preexistentes modificados. (3) Fechas
relativas a un ancla (`$d:-78`, `$dt:+6@09:00`) en la zona horaria del dealer; `refresh
--anchor` corre todas las fechas. (4) Adaptacion automatica a otras orgs (CountryCode → Country,
objetos/campos opcionales, `$oneOf` de record types y picklists): el mismo JSON corre en
`coworker`. (5) Marca/modelo/ano/version del Vehicle resueltos: se setean en el Product2 del
modelo (`MakeName`, `ModelName`, `ModelYear`, `VehicleTrimLevel`) y el Vehicle los lee en
vivo. (6) SKILL.md recortado: el detalle por objeto paso a `references/build-steps.md`.
(7) Fase 1 pregunta por tecnicos locales (renombre temporal con restore); Fase 7 guarda la
memoria del proyecto. Validado de punta a punta con `examples/lepic-renault.json` (136
registros, ~5 min) en automotive2026 y con `examples/smoke-test.json` en automotive2026 y
coworker. Gotchas nuevos: reglas de duplicados en Contact (el loader usa AllowSave),
`ClaimItem.FaultDate` exigido por la org, Supplier Recovery Claim sin item queda Rejected,
`ContentVersion` no se actualiza al re-ejecutar, `ContentDocumentId`/`BusinessHoursId` son
falsos obligatorios.
1.3.0 (2026-10-05): Ficha 360 de la cuenta + gotchas de una corrida real (Renault / Lepic,
CABA, org automotive2026). El usuario completo a mano, despues del escenario base, todas
las related lists del Person Account; ahora son parte estandar del skill (Fase 5 paso 18):
**Contactos relacionados** (`AccountContactRelation` con roles de Auto: Occasional Driver,
Sales Rep, Service Manager, F&I Manager — conyuge como Person Account + staff del dealer
como Contact), **Pedidos** (`Order` + `OrderItem`, Draft → Activated → Delivered en updates
separados), **Contratos** (`Contract` — no tiene `Name` en este org; insertar en Draft y
recien despues pasar a Activated/Negotiating, insertar en Negotiating da `INVALID_STATUS`),
**Casos** (ligados a los WO via `WorkOrder.CaseId`), **Contratos de servicio**
(`ServiceContract` + `ContractLineItem` + `Entitlement`; `Entitlement.Type` solo acepta
Phone Support / Web Support) y **Reclamaciones** (`Claim` de garantia automotriz +
`ClaimItem` + `ClaimParticipant`: Warranty Claim / Pre Warranty Authorization / Supplier
Recovery Claim). Gotchas corregidos: (a) `Opportunity.StageName` del org ahora viene en
espanol (Calificacion/Descubrimiento/Propuesta/Cotizacion/Negociacion) — resolver siempre
por describe; (b) "Compatible Parts & Accessories" SI se puede poblar: con
`ProductRelationshipType` "Bundle to Bundle Component Relationship" + `IsDefaultComponent=true`
(el "Accessories Bundle" AddOn falla); (c) el `WorkOrderLineItem` auto-creado trae
`PricebookEntryId` (la del vehiculo) pero `Quantity=null` — la limpieza filtra por
`Quantity=null`, no por `PricebookEntryId=null`; (d) Opp y Lead tienen campos de trade-in
(`Marca_trade_in__c`, `Modelo_trade_in__c`, `A_o_trade_in__c`/`Anio_trade_in__c`,
`Valor_aproximado_del_trade_in__c`, `Comentarios_del_trade_in__c`); (e) parsear la salida de
`sf apex run --json` con Python (el `ConvertFrom-Json` de PowerShell 5.1 fallo en silencio y
casi provoca una doble corrida). Nueva Fase 9 con las extensiones que se pidieron sobre la
misma corrida (marketing, PDF de cotizacion, copia en la org de Cowork) y sus gotchas.
1.2.0 (2026-09-01): Acoplado el tratamiento completo del Work Order de
`pc-crm-salesforce-demos-field-service` — "crear la work order y completarla toda". Los 2
WorkOrder del escenario ahora llevan: TODOS los campos completos (incluye
`Pricebook2Id` **antes** de los line items), **`WorkOrderLineItem`** (repuestos + mano de
obra del Pricebook), un **Work Plan** de checklist tecnico (`WorkPlanTemplate` +
`WorkStepTemplate` + `WorkPlanTemplateEntry` + `WorkPlan` + `WorkStep`, reusando template
si hay uno compatible), >=4 actividades cada uno, y evidencia de servicio. Gotchas FSL
importados: setear `WorkOrder.Pricebook2Id` o el insert de `WorkOrderLineItem` falla;
`WorkOrderLineItem` solo con `PricebookEntryId` (no `Product2Id`); limpiar la
ServiceAppointment "fantasma" (`Status='None'`), los `WorkOrderLineItem` vacios
auto-creados, el `WorkPlan` que el org auto-genera si el `WorkType` tiene template
asociado (chequear `WHERE WorkOrderId=:woId` antes de crear — no duplicar), y los
`AssignedResource` auto-asignados de mas. `WorkPlan` no tiene `Status`/`IsActive` (el
estado vive en `WorkStep`); `WorkStep` no tiene `WorkStepTemplateId`; la related list
"Work Plans" del WorkOrder filtra por `WorkOrderId`. **Regla de estado coherente**: el
`Status` del WorkOrder manda el de sus `WorkStep`/`ServiceAppointment` (incl. `Actual*`)/
`WorkOrderLineItem` — al cambiar el estado del WO despues de creado, propagarlo a todos
los hijos (ver tabla en `write-map.md`).
1.1.0 (2026-09-01): Escenario ampliado a partir de feedback de corrida real (BYD / Guatemala).
Nuevo estandar: (a) Campaign History en el Lead via `CampaignMember` sobre una campana
"Website" existente; (b) build profundo del Vehicle nuevo — TODOS los campos escribibles +
`AssetMilestone` (timeline/milestones) + `ProductRelatedMaterial` (Installed Parts &
Accessories) + Test Drive Appointments (`ServiceAppointment` sobre el Asset del vehiculo) +
Task/Event con `WhatId`=Vehicle (Activity/Timeline); (c) en la Opp ganada: el vehiculo como
`OpportunityLineItem` + `Quote` sincronizada. Gotchas nuevos documentados en
references/ (state/country picklists → `CountryCode`; campos Vehicle read-only
Make/Model/Year/Trim; `VehicleDefinition.ProductId` obligatorio y `Product2.Type` inmutable
→ "Compatible Parts & Accessories" bloqueado salvo producto tipo Bundle desde el origen).
1.0.0 (2026-09-01): Primera version. Derivado de pc-crm-salesforce-demo-sales, adaptado al
data model de Automotive Cloud (Auto IDO) + Field Service. Objetos obligatorios: Lead,
Opportunity, Account (Person Account), Contact (PersonContact), Vehicle, WorkOrder,
ServiceAppointment. Schema y anclajes descubiertos contra el org de referencia
`automotive2026` (pr1785518587286, marca ficticia "Electra Motors") — ver
references/automotive-schema.md.
-->

# SF Automotive Demo Builder

Arma un escenario de demo interrelacionado en **Salesforce Automotive Cloud** (modelo
"Auto IDO") para una **concesionaria**: un prospecto entra interesado en un vehiculo, se lo
trabaja como oportunidad, cierra la compra (con un usado de trade-in), y el vehiculo pasa a
**postventa via Field Service** (mantenimiento + reparacion en garantia), con la **ficha 360**
de la cuenta (contactos relacionados, pedidos, contratos, casos, contratos de servicio y
reclamaciones). **El usuario elige la marca**; el skill tematiza todo alrededor de ella.

**Como trabaja (desde 1.4.0):** el escenario completo se describe en un **JSON** y lo carga
`scripts/demo.py` con un cargador Apex generico ya probado. No se escribe Apex a mano por
corrida. Eso hace la corrida mas rapida y barata en tokens, y evita repetir errores: la
revision previa (`preflight`) valida cada campo, picklist, record type y obligatorio contra la
org **antes** de escribir; la carga es re-ejecutable (completa lo que falto sin duplicar) y
reversible (`teardown`).

- Formato del escenario y comandos: `references/scenario-format.md`.
- Escenario de referencia completo (196 registros en 7 fases, validado en `automotive2026`;
  la version de 136 registros tambien en `coworker`):
  `examples/lepic-renault.json`. **Siempre partir de una copia de este archivo.**
- Que cargar por objeto y por que: `references/build-steps.md` y `references/write-map.md`.
- Picklists, anclajes y gotchas de la org: `references/automotive-schema.md`.

Este skill **escribe en Salesforce**: el preflight y el resumen de la Fase 3 son el gate
pre-write; nada se escribe sin confirmacion explicita.

---

## Fase 1 — Marca y contexto

Pide, en un solo mensaje agrupado:

1. **Marca del auto** (obligatorio).
2. **Modelos** (opcional): el nuevo que compra y el usado que entrega. Si no los da, propone
   dos coherentes con la marca.
3. **Ciudad / dealer** (opcional): concesionaria real si la hay (buscar su sitio para direccion
   y telefono de postventa); si no, un dealer existente del org.
4. **Notas del analista** (opcional).
5. **Tecnicos** (solo si la demo es fuera de EE.UU.): los territorios de FSL del org son de
   EE.UU. con tecnicos de nombre en ingles. Preguntar si se usan tal cual (default) o si se
   **renombran temporalmente** 2 tecnicos con nombres locales (registro `update` +
   `restore: true` sobre `ServiceResource.Name`; `teardown` los restaura). Avisar que el
   renombre se ve en todas las demos del org hasta el teardown.
6. **Financiacion y flota** (opcional): si el comprador financia con la financiera de la marca
   (default: prestamo prendario por la mitad del saldo) o con leasing (`Type` = Automotive
   Lease, para mostrar la extension de leasing), y si conviene la **fase `flota`** (el
   comprador tiene una empresa con vehiculos de la marca; sirve para dealers con venta
   corporativa). Sin respuesta: prestamo y sin flota (borrar la fase `flota` del JSON).

Montos: pensar el precio en moneda local y convertirlo a **USD reales** (el org es solo USD).
Al saber el cliente, retitular la sesion "Demo <Cliente>". Cerrar la fase con una linea:
"Voy a armar el escenario para **[marca]**: [comprador] compra un **[modelo nuevo]**, entrega
un **[usado]**, service en **[dealer]**. ¿Confirmas?" — no avanzar sin ese OK.

---

## Fase 2 — Escenario JSON

1. Org: `automotive2026` por default (ver memoria). `sf org display -o <alias> --json` para el
   `instanceUrl` de los links.
2. Copiar `examples/lepic-renault.json` a `Documents/demos/<cliente>/<cliente>.json` y adaptar:
   `scenario`, `anchor` (hoy), `timezone`/`utc_offset` del pais, catalogo (Product2 del modelo
   con `MakeName`/`ModelName`/`ModelYear`/`VehicleTrimLevel` para que el Vehicle los muestre,
   accesorios y repuestos de la marca), VehicleDefinitions, dealer, comprador y familia, staff
   del dealer, textos, montos, VINs (unicos, formato del fabricante), patentes del pais, y la
   historia de postventa. Mantener las `key`, la estructura de fases y los registros de
   estado (`then` / `update`): ahi estan resueltos los gotchas de la org.
   Las piezas de 1.5.0 tambien se adaptan a la marca, con montos coherentes entre si: la
   tasacion (valor inicial + ajustes = valor de trade-in de la Opp), el prestamo (principal =
   lo que figura en el contrato de credito, cuotas y saldo cuadrados), el recall (una campana
   creible del modelo, resuelta en el WO de reparacion), las alertas (mismo hilo que el caso de
   garantia), los terminos de garantia y codigos de falla (los de la marca) y el hogar. Los
   `Code` de `CodeSet`/`WarrantyTerm` llevan prefijo de la marca y no se repiten entre demos.
3. Reusar infraestructura por `constants` con SOQL (pricebook, campana Website, territorio,
   WorkTypes, tecnicos, UoM km, tipo de relacion Bundle). **Nunca crear** territorios,
   recursos ni WorkTypes.
4. Correr el preflight y corregir el JSON hasta **0 errores**:
   ```bash
   python <skill>/scripts/demo.py preflight <cliente>.json --org <alias>
   ```
   La salida es compacta: totales, adaptaciones a la org, opcionales omitidos y solo
   ERROR/AVISO. Usar `--verbose` solo si hace falta el detalle.

---

## Fase 3 — Gate pre-write (bloqueante)

Mostrar al usuario un resumen corto: por fase, que objetos y cuantos (lo da
`preflight --verbose`), la historia en 3-4 lineas, los datos de ejemplo vs reales, y lo que
la org no soporta (p. ej. sin Claims en `coworker`). **Esperar confirmacion explicita.**

---

## Fase 4 — Carga

```bash
python <skill>/scripts/demo.py run <cliente>.json --org <alias>
```

- Si aparece un `FAIL`, corregir el JSON (o la constante) y **volver a correr `run`**: solo se
  crea lo que falto y lo existente se actualiza. No borrar a mano ni escribir Apex suelto.
- Si un caso nuevo no lo cubre el motor, extender `scripts/demo.py`/`loader.apex` (y sumar el
  gotcha a `references/scenario-format.md`) en vez de resolverlo con un script ad hoc.
- Correrlo con timeout largo y en segundo plano: 196 registros tardan ~8 min.

---

## Fase 5 — Verificacion post-write (bloqueante)

`demo.py status` (registros vivos por objeto) + spot-check por SOQL de lo que importa para
la demo: Opp ganada con `SyncedQuoteId`; Vehicle con `MakeName`/`ModelName` visibles; WOs con
1 SA y 1 tecnico por SA, sin SA `Status='None'` ni lineas con `Quantity = null`, 1 WorkPlan
por WO; Orders 3 `Delivered` + 1 `Draft`; Contracts en su estado; Claims con items;
Appraisal con 1 item y ajustes que suman el valor de trade-in; FinancialAccount con 2 partes,
3 transacciones y saldo; recall con su item en el Vehicle y la linea de campana en el WO;
RecordAlerts activas (fecha `ValidUntilDate` futura); AssetWarranty con `WarrantyTermId`;
hogar con 2 miembros. Detalle de
chequeos por objeto en `references/build-steps.md` (seccion Fase 6). Si algo obligatorio quedo
vacio, no darlo por bueno: corregir y re-ejecutar.

---

## Fase 6 — Reporte final

Abri con un **resumen narrativo corto** (3-5 oraciones, prosa, sin header) que cuente
la historia con los datos reales de la corrida: quien es el comprador, que modelo
compro y por que, que entrego de usado, y en que estado quedo el service (que WO/SA
hay abiertos). Nunca una plantilla con placeholders.

Despues, responde con este formato — **markdown real (`##`/`###`), directo en la
respuesta, nunca dentro de un bloque de codigo con triple backtick**, sin texto extra
salvo errores para reportar:

```
## Automotive Cloud

### Lead
<link de la corrida>

### Cuenta (Person Account)
<link de la corrida>

### Contacto
<link del PersonContact>

### Oportunidad
<link de la Opp ganada>

### Cotizacion
<link del Quote sincronizado>

### Vehiculo
<link del Vehicle nuevo>

### Work Order
<link del WorkOrder de mantenimiento>

### Work Plan
<link del WorkPlan del WorkOrder de mantenimiento>

### Service Appointment
<link del ServiceAppointment>

### Caso
<link del caso de garantia>

### Reclamacion
<link del Claim de garantia>

### Contrato de servicio
<link del ServiceContract activo>

### Hogar
<link del Account Household>

### Tasacion del usado
<link del Appraisal>

### Prestamo
<link del FinancialAccount>

### Recall
<link del ProductServiceCampaign>

### Termino de garantia
<link del WarrantyTerm de fabrica>

### Flota
<link del Fleet — solo si se cargo la fase flota>

### Field Service
<instanceUrl-lightning>/lightning/n/FSL__FieldService

## Guion de la demo (10 min)

1. <paso 1>
2. <paso 2>
...

## Cowork

<prompt 1>

<prompt 2>

<prompt 3>

<prompt 4>

<prompt 5>

<prompt 6>
```

(El fence de arriba es solo para mostrar la plantilla dentro de este documento — la
respuesta real va como markdown renderizado, sin fence.)

- Links de registro: `https://<mydomain>.lightning.force.com/lightning/r/<Object>/<Id>/view`
  (el `<mydomain>` sale del `instanceUrl` resuelto en la Fase 2 — reemplazar
  `.my.salesforce.com` por `.lightning.force.com`).
- **Field Service** es un link **fijo** (la consola/tab de FSL): `.../lightning/n/FSL__FieldService`.
  Siempre presente en el reporte.
- **Guion de la demo**: 6-8 pasos numerados, una linea cada uno, con los datos reales de la
  corrida y en el orden de la demo oficial (lead → compra → postventa → fidelizacion):
  1. Lead web con historial de campana y test drive agendado.
  2. Oportunidad ganada: cotizacion sincronizada + **tasacion del usado** (valor inicial,
     ajustes y valor final = trade-in).
  3. **Prestamo de la financiera**: cuotas pagas, saldo, proxima cuota (alerta en la consola).
  4. **Vehicle console**: alertas del auto conectado (telemetria + recall abierto), garantia
     con su termino, milestones, partes instaladas.
  5. Caso de garantia nacido de la alerta → Claim aprobado → WO con la linea de la campana de
     recall y el SA agendado (consola de Field Service).
  6. **Ficha 360 / hogar**: quien mas maneja, contratos, pedidos, coberturas.
  7. Oportunidades abiertas (garantia extendida, accesorios) y, si se cargo, la **flota** de su
     empresa con la alerta de service vencido y la Opp de ampliacion.
  8. Cierre con Cowork (los prompts de abajo).
- **Cowork**: 6 prompts en texto plano, adaptados a la corrida real (nombre del
  comprador, modelo, dealer, si hay un SA futuro agendado, etc.). Ideas:
  1. Estado de postventa — "Como viene el service del [modelo] de [comprador]? hay
     algun Work Order abierto?".
  2. Agenda del tecnico — si hay un SA `Scheduled` a futuro: "Tenemos el turno de
     [tecnico] el [fecha] para la reparacion de bateria — esta todo listo?".
  3. Pipeline del cliente — "Que otras oportunidades tengo abiertas con [comprador]?".
  4. Field Service — "Abri la consola de Field Service y mostrame los appointments de
     hoy en el territorio [territorio]".
  5. Garantia — "Como esta la reclamacion de garantia de la [pieza] del [modelo] de
     [comprador]? cuanto aprobo la marca y que falta para cerrarla?".
  6. Ficha 360 — "Dame la ficha completa de [comprador]: quien mas maneja el auto, que
     contratos y coberturas tiene vigentes y que pedidos tiene pendientes".
  7. Recall — "Que vehiculos de mis clientes tienen el recall [campana] abierto y cual ya
     tiene turno para resolverlo?".
  8. Financiacion — "Como viene el prestamo de [comprador] con [financiera]? cuantas cuotas
     pago, cuanto debe y cuando vence la proxima? que le puedo ofrecer (cancelacion
     anticipada, extension)?".
  9. Trade-in — "Por que tasamos el [usado] de [comprador] en USD [valor]? mostrame los
     ajustes de la tasacion".
  10. Alertas — "Que alertas activas tiene el [modelo] de [comprador] y que accion
      recomendas para cada una?".
  11. Flota (si aplica) — "Que vehiculos de la flota de [empresa] necesitan service y que
      oportunidad tengo abierta con ellos?".
  Elegir los 6 que mejor cuenten la historia de la corrida; siempre incluir uno de recall o
  alertas y uno de financiacion o trade-in.

Si algun registro fallo o quedo incompleto tras la Fase 5, reportalo antes del bloque —
incluida la limitacion conocida de "Compatible Parts & Accessories" si no se hizo el
camino bundle.

---

## Fase 7 — Contexto reutilizable y memoria

Despues del reporte, agrega **siempre** un bloque para copiar y pasar de contexto a
otra skill (p. ej. `pc-crm-salesforce-demos-field-service`,
`pc-crm-salesforce-demo-agentes-builder`):

```
--- Contexto de la demo Automotive (para reusar en otra skill) ---
Org: <alias> (<instanceUrl>)
Marca / modelos: <marca> — nuevo <modelo nuevo>, usado <modelo usado>
Dealer: <Nombre> (<Id>)
Person Account: <Nombre> (<Id>) — PersonContact <Id>
Lead: <Nombre> (<Id>)
Opportunity ganada: <Nombre> (<Id>) — Closed Won, USD <Amount>, Quote <Id> (synced)
Otras Opportunities: <Nombre> (<Id>), <Nombre> (<Id>)
Lead Campaign: <Campaign Name> (<Id>) — CampaignMember <Id>
Vehicle nuevo: <Name> (<Id>) — VIN <...>, VehicleDefinition <Id>, Product2 modelo <Id>
  Milestones: <n> (AssetMilestone) · Installed parts: <n> (ProductRelatedMaterial) · Test drives: <n>
Vehicle usado: <Name> (<Id>)
WorkOrders: mantenimiento <Id> (Completed, <n> line items, WorkPlan <Id>), reparacion <Id> (Scheduled, <n> line items, WorkPlan <Id>)
ServiceAppointments: <Id> (Completed, <tecnico>), <Id> (Scheduled, <tecnico>)
Field Service: ServiceTerritory <Nombre> (<Id>) · WorkTypes <Id> (mantenimiento) / <Id> (reparacion)
Ficha 360: contactos relacionados <n> (<nombres y roles>) · Orders <numeros> · Contracts <numeros>
  Cases <numeros> · ServiceContracts <Id activo>, <Id draft> · Claims <Id garantia>, <Id pre-aut.>, <Id recupero>
Hogar: <Nombre> (<Id>) — PartyRelationshipGroup <Id>, miembros <nombres>
Tasacion: Appraisal <Id> — inicial USD <n>, ajustes <+/-n>, final USD <trade-in>
Prestamo: FinancialAccount <Nombre> (<Id>) — <Type>, principal USD <n>, <pagadas>/<term> cuotas, saldo USD <n>, proxima <fecha>
Recall: ProductServiceCampaign <Nombre> (<Id>) — item <Id> sobre el Vehicle nuevo, resuelto en WO <Id>
Garantia: WarrantyTerm <Id> (fabrica), <Id> (bateria), <Id> (extendida) · codigos de falla <Code>, <Code>
Alertas: <n> RecordAlert (<asuntos>)
Flota: Fleet <Nombre> (<Id>) — empresa <Id>, <n> vehiculos, Opp ampliacion <Id>
```

Completar con valores reales; omitir lineas que no apliquen en vez de dejar placeholders.

Despues, **guardar la memoria del proyecto** (sin preguntar): un archivo
`project_<cliente>_demo.md` en la memoria del usuario con el prospecto, la historia en 2-3
lineas, los Ids clave por org, la ruta del JSON del escenario y su archivo de estado, y la
fecha ancla; mas su linea en `MEMORY.md`. Si ya existe, actualizarlo.

---

## Fase 8 — Mantenimiento y extensiones (ofrecerlas, no ejecutarlas solas)

**Mantenimiento del escenario** (mencionarlo en una linea al cerrar):
- La demo envejece (turnos futuros, tareas vencidas): `demo.py refresh <json> --org <alias>
  --anchor <fecha de la demo>` corre todas las fechas.
- `demo.py teardown <json> --org <alias>` borra el escenario completo (y restaura lo
  modificado, p. ej. tecnicos renombrados). `--dry-run` muestra que borraria.

En la corrida Renault/Lepic, despues del escenario el usuario encadeno estas piezas.
Ofrecelas al cerrar el reporte (una linea cada una) y aplica sus gotchas si las piden:

- **Campana de marketing** (`pc-crm-salesforce-demos-marketing`): el org Automotive de
  referencia **no tiene Marketing Cloud Next** (sin workspace "Content Workspace for
  Marketing Cloud", sin acciones de Flow `sendEmailMessage`/`sendWhatsAppMessage`) **ni
  Data Cloud** (0 `DataLakeObjectInstance`). Avisarlo y proponer armar la campana en
  `demos2026`, con el comprador como persona de la demo. Tema natural: recordatorio del
  turno de service de la reparacion en garantia.
- **Boton de PDF de cotizacion** (`pc-crm-salesforce-quote-pdf-builder`, proyecto base
  `sf-demo-build/quote-pdf-alfa`): el org Automotive no tiene la base del patron (las
  `QuoteDAO` que aparecen son del paquete CPQ). Desplegar en el mismo deploy
  `QuotePdfResultDTO` + una `QuotePdfDAO` **recortada** (solo `getQuotesWithLineItems`;
  el metodo de costeo usa campos custom que no existen ahi), armando un proyecto temporal
  de deploy en el scratchpad para no pisar la DAO completa del proyecto. Foto del modelo:
  buscar en la ficha del modelo del sitio del dealer un PNG/WebP recortado (convertir a
  PNG con PIL; VF `renderAs=pdf` no lee WebP).
- **Copia para Cowork** (org `coworker`): **correr el mismo JSON con `--org coworker`** — el
  motor ya adapta las diferencias que siguen (validado 2026-10-06). Tiene Vehicle/VehicleDefinition/WorkOrder/SA/
  Asset/AssetWarranty pero **no** AssetMilestone ni State/Country picklists (direcciones
  en texto), etapas en ingles. Ahi una SA no se puede crear en Scheduled/Completed ni
  asignarle tecnico asi: crearla sin `Status`, insertar el `AssignedResource` y avanzar
  Scheduled → Dispatched → In Progress → Completed en updates separados. El WO auto-crea
  SA fantasma, una linea sin `Quantity` y 2 WorkPlans genericos: borrarlos. Cerrar con
  8-10 prompts de Cowork que usen las tareas abiertas/vencidas y el turno futuro.
  Las piezas de 1.5.0 (Appraisal, FinancialAccount, recall, RecordAlert, hogar, garantias,
  flota) estan marcadas `optional`: si `coworker` no tiene el objeto, el preflight las omite
  (y lo que depende de ellas) sin frenar la corrida — revisar la linea OMITIDO.

---

## Referencias

- `references/scenario-format.md` — formato del JSON, valores especiales, comandos y gotchas
  que el motor ya resuelve. **Leer antes de la Fase 2.**
- `examples/lepic-renault.json` — escenario de referencia completo (copiar y adaptar).
- `examples/smoke-test.json` — prueba minima del motor (correr + teardown) si se toca el motor.
- `scripts/demo.py`, `scripts/loader.apex`, `scripts/teardown.apex` — el motor.
- `references/build-steps.md` — recetas por objeto (que cargar, por que, como verificar).
- `references/write-map.md` — mapa de escritura por objeto (campos y obligatoriedad).
- `references/automotive-schema.md` — record types, picklists, anclajes y gotchas del org.
- `references/sf-cli-patterns.md` — patrones de SF CLI en Windows (para diagnosticos puntuales).
