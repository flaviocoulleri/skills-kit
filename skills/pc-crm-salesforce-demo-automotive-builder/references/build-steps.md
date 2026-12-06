# Recetas por objeto (detalle de las fases 2 a 6, version 1.3.0)

Este es el detalle "a mano" de que descubrir, que crear y que verificar por objeto. Desde la
1.4.0 la creacion la hace `scripts/demo.py` a partir de un escenario JSON
(`references/scenario-format.md`, ejemplo completo en `examples/lepic-renault.json`); usar
este archivo como referencia de **que** cargar y por que, no como instrucciones para escribir
Apex a mano.

## Fase 2 — Descubrimiento de schema (org real, nunca inventado)

Confirma primero en que org corre (`sf org list` / `sf org display`) y captura el
`instanceUrl` para armar los links del reporte. El org de referencia es
`automotive2026` — si se corre en otro, avisa que los anclajes de
`references/automotive-schema.md` (Ids de territorio, tecnicos, WorkTypes) hay que
re-resolverlos.

Describe y cachea en `orgMeta` (no describir dos veces el mismo objeto):

1. **Objetos**: `Lead`, `Opportunity`, `Account` (incluye campos `Person*`), `Contact`,
   `Asset`, `Vehicle`, `VehicleDefinition`, `Product2`, `WorkOrder`, `WorkOrderLineItem`,
   `ServiceAppointment`, `AssignedResource`, `AssetWarranty`, `WorkPlan`,
   `WorkPlanTemplate`, `WorkPlanTemplateEntry`, `WorkStep`, `WorkStepTemplate`,
   `Campaign`, `CampaignMember`, `AssetMilestone`, `ProductRelatedMaterial`,
   `PricebookEntry`, `OpportunityLineItem`, `Quote`, `QuoteLineItem`, `Task`, `Event`,
   `ContentVersion`.
   - **State/Country picklists**: si el org los tiene activados (el de referencia SI), los
     campos de direccion de texto (`BillingState`, `PersonMailingCountry`, `Lead.Country`,
     `WorkOrder.Country`, ...) fallan con `FIELD_INTEGRITY_EXCEPTION`. Usar `*CountryCode`
     con el ISO (`GT`, `MX`, ...) y **omitir el State** si el pais no tiene subdivisiones
     configuradas.
   - **Campos `Vehicle` read-only**: `MakeName`, `ModelName`, `ModelYear`, `TrimLevel` NO
     son escribibles por API (`INVALID_FIELD_FOR_INSERT_UPDATE`) — los llena el proceso de
     ingesta de datos de Automotive. `RegistrationRegionCode` / `OdometerState` suelen ser
     picklists sin valores activos → omitir. Ver la lista de campos escribibles en
     `write-map.md`.
2. **Record types** (por Label/DeveloperName, no asumir):
   - Lead → `AutoIDO - Lead` (`AutoIDO_Automotive_Lead`).
   - Opportunity → `Automotive Opportunity` (`AutoIDO_Automotive_Opportunity`).
   - Account → `Auto IDO - Consumer` (`Auto_IDO_Consumer`) — **es un record type de
     Person Account** (`IsPersonAccount = true`); confirmarlo consultando un Account
     existente de ese RT. El dealer usa `Auto IDO - Dealer` (`Auto_IDO_Dealer`).
3. **Picklists reales**: `Lead.Status` (valor equivalente a "Qualified"),
   `Lead.LeadSource`, `Opportunity.StageName` (`Closed Won`, `Proposal/Quote`,
   `Negotiation`, ...), `Opportunity.Type`, `Quote.Status`, `Asset.Status`,
   `Vehicle.Status` (`Registered`, `Sold`, `Operated/Maintained`, ...),
   `Vehicle.ConditionType` (`New`/`Old`), `WorkOrder.Status` (`New`, `Scheduled`,
   `Completed`, ...), `WorkOrder.Priority`, `WorkOrderLineItem.Status`,
   `ServiceAppointment.Status` (`Scheduled`, `Completed`, `Dispatched`, ...),
   `WorkStep.Status` (`New`, `In Progress`, `Completed`, ...),
   `AssetMilestone.MilestoneType`/`Stage`, `Task.Type`.
4. **Catalogo de vehiculos**: buscar en `VehicleDefinition` filas que matcheen la marca
   y modelos pedidos (`SELECT Id, Name FROM VehicleDefinition WHERE Name LIKE '%<marca>%'`).
   - Si hay match para el modelo nuevo y el usado → reusar esos Ids.
   - Si **no hay** VehicleDefinition para la marca pedida → crear la(s) que falten (es
     data del escenario, no metadata compartida). **`VehicleDefinition.ProductId` es
     obligatorio** (lookup a `Product2`), asi que hay que crear un `Product2` de vehiculo
     por cada VehicleDefinition nueva. Ver `write-map.md` seccion VehicleDefinition.
   - **Nota bundle**: si se quiere poblar despues la related list "Compatible Parts &
     Accessories" del Vehicle (`ProductRelatedComponent`), ese `Product2` del modelo debe
     crearse con `Type='Bundle'` — el campo es **inmutable** post-creacion y
     `VehicleDefinition.ProductId` tambien. Si no se decide de entrada, esa related list
     queda vacia (limitacion de plataforma, no error del skill).
5. **Dealer**: si el usuario dio ciudad/nombre, resolver el Account
   `Auto_IDO_Dealer` que matchee; si no, elegir uno activo con territorio de Field
   Service. Si no existe ninguno razonable, crear un Account `Auto_IDO_Dealer`
   branded (data del escenario).
6. **Infra de Field Service (reusar, nunca crear)**: elegir un `ServiceTerritory`
   activo del dealer/ciudad, sus `ServiceResource` tipo Tecnico (`ResourceType='T'`)
   via `ServiceTerritoryMember`, y los `WorkType` a usar (p. ej. "Maintenance",
   "Battery Replacement", o los equivalentes del org). Traer el `Pricebook2` estandar.
   Si el org **no** tiene Field Service habilitado (falla el describe de `WorkOrder` o
   `ServiceAppointment`, o no hay territorios activos) → avisar al usuario antes de
   escribir nada, no inventar la infra.
   - **Productos para `WorkOrderLineItem`**: traer del Pricebook estandar productos
     coherentes como repuestos / mano de obra (modulo de bateria, filtro, kit de
     servicio, hora de taller). Si no hay ninguno razonable, crear `Product2` +
     `PricebookEntry` de repuesto (data del escenario, igual que los accesorios).
   - **Dynamic Work Plans**: describir `WorkPlan`, `WorkPlanTemplate`,
     `WorkPlanTemplateEntry`, `WorkStep`, `WorkStepTemplate`. Si alguno falla
     (`INVALID_TYPE`) → seguir **sin** Work Plan (no bloquea la corrida) y aclararlo en el
     reporte. Si esta disponible, buscar un `WorkPlanTemplate` reusable
     (`SELECT Id, Name, IsActive FROM WorkPlanTemplate`) cuyo checklist encaje; si ninguno
     encaja, crear uno nuevo es aceptable sin gate adicional (es catalogo de checklist,
     no config de despacho).
   - **Gotchas FSL a tener presentes** (ver `write-map.md` / `automotive-schema.md`):
     (a) setear `WorkOrder.Pricebook2Id` **en la creacion del WO**, si no el insert de
     `WorkOrderLineItem` tira `FIELD_INTEGRITY_EXCEPTION`; (b) `WorkOrderLineItem` se
     inserta solo con `PricebookEntryId` (no `Product2Id`); (c) al insertar el `WorkOrder`
     el org puede auto-crear una `ServiceAppointment` "fantasma" (`Status='None'`, sin
     horario) y auto-asignar `ServiceResource` de mas a cada SA — la Fase 6 los detecta y
     los borra.
7. **Campaign para el Lead** (Campaign History): elegir una `Campaign` existente coherente
   con `LeadSource='Website'` (p. ej. una de `Type` "Web Marketing" / "Web-to-Lead"). NO
   crear campana salvo que no haya ninguna razonable. Traer sus `CampaignMemberStatus`
   (`SELECT Id,Label,IsDefault,HasResponded FROM CampaignMemberStatus WHERE CampaignId=...`)
   para elegir el status (usar el que tiene `HasResponded=true`, normalmente "Responded").
8. **Objetos del build profundo del Vehicle** (describe + picklists):
   - `AssetMilestone` — `MilestoneType` (picklist: `Order Received`, `Manufactured`,
     `Delivered`, `Sold`, `Customer Delivery`, `Extended Warranty`, `3 Months Service`,
     `1 Year Service`, ...), `Stage` (`Active`/`Tentative`/`Expired`), `UsageType`
     (`Automotive`). `Description` **max 80 chars**.
   - `ProductRelatedMaterial` — Installed Parts & Accessories; se linkea por
     `ProductId` = el `Product2` del modelo del vehiculo.
   - Test Drive: `WorkType` equivalente a "Dealer Visit and Test Drive"; el
     `ServiceAppointment` de test drive se cuelga del **Asset del vehiculo**
     (`ParentRecordId` = AssetId — `ServiceAppointment` no tiene lookup a `Vehicle`).
   - `ProductRelationshipType` (para `ProductRelatedComponent`, si se hace el camino
     bundle): reusar uno existente con rol `AddOn`/`AddOnComponent`; crear uno nuevo con
     esos roles tira `DUPLICATE_VALUE`.
   - `UnitOfMeasure` para `Vehicle.OdometerReadingUomId` (p. ej. "Kilometers"); si no
     existe, crearlo (`Type='Custom'`, `UnitCode='km'`).
9. **Pricebook para la Opp**: `PricebookEntry` estandar del `Product2` del modelo (se crea
   si falta) para poder cargar el `OpportunityLineItem` y el `QuoteLineItem`.
10. **Objetos de la ficha 360 de la cuenta** (describe + picklists; ver
   `automotive-schema.md` seccion "Ficha 360"): `AccountContactRelation` (`Roles` con los
   valores de Auto: Primary/Occasional Driver, Sales Rep, Service Manager, F&I Manager...),
   `Order`/`OrderItem` (`Status`), `Contract` (`Status`; **chequear si tiene `Name`** — en
   el org de referencia no), `Case` (record type de servicio, `Status`/`Origin`/`Type`/
   `Reason`), `ServiceContract`/`ContractLineItem`/`Entitlement` (`Entitlement.Type`),
   `Claim`/`ClaimItem`/`ClaimParticipant` (`ClaimType`, `ClaimTypeCode`, `UsageType`,
   `Status`, `StatusCode`, `ClaimParticipant.Roles`, lookup `AutoIDO_Dealer_or_IRC__c`).
   Confirmar con el describe de layouts del RT Consumer que esas related lists estan en la
   pagina (`/sobjects/Account/describe/layouts/<rtId>` → `relatedLists`). **Antes de
   correr cualquier script Apex, validar que cada campo usado exista** (un campo
   inexistente es error de compilacion y no corre nada) — ver `sf-cli-patterns.md` 2e.
   Tambien: `Opportunity.StageName` puede venir traducido (en el org de referencia hoy es
   Calificacion / Descubrimiento / Propuesta/Cotizacion / Negociacion / Closed Won) — usar el
   valor real, nunca el label en ingles de memoria.
11. **Running user**: `SELECT Id, Name FROM User WHERE Username LIKE '<...>'` para
   `OwnerId` donde convenga.

---

## Fase 3 — Plan de escritura (gate pre-write, bloqueante)

Presenta un resumen de **todo** lo que se va a crear antes de un solo DML:

| Objeto | Cant | Detalle |
|---|---|---|
| Lead | 1 | RT Automotive Lead; persona fisica interesada en el modelo nuevo; `Status` ~ "Qualified", `LeadSource` real |
| CampaignMember | 1 | Liga el Lead a una `Campaign` "Website" existente; `Status` con `HasResponded=true` (~"Responded") → Campaign History del Lead |
| Account (Person Account) | 1 | RT `Auto IDO - Consumer`; el comprador; **todos los campos** incluidos los del grupo Cust360 (loyalty tier, segmento, scores, LTV, avatar); su **PersonContact** cubre el objeto "Contact" |
| Opportunity | 3 | RT Automotive Opportunity, ligadas al Person Account + PersonContact. 1 `Closed Won` (la profunda: compra del vehiculo nuevo) + 2 en pipeline (accesorios / garantia extendida) |
| Product2 | 1-2 + accesorios | 1 por VehicleDefinition nueva (obligatorio para `ProductId`) + 4-8 productos de accesorios para las related lists de partes |
| VehicleDefinition | 0-2 | Solo si no existen en el catalogo para la marca/modelos pedidos |
| Asset + Vehicle | 2 + 2 | Nuevo (modelo nuevo, VIN, `Condition=New`, `CurrentOwner`=Person Account) + Usado (modelo trade-in, `Condition=Old`) |
| AssetWarranty | 1 | Sobre el Asset nuevo (contexto de garantia para el WO de reparacion) |
| **Vehicle nuevo — build profundo** | — | TODOS los campos escribibles completos (ver `write-map.md`); read-only Make/Model/Year/Trim quedan vacios (limitacion). |
| AssetMilestone | 6-8 | Timeline/Milestones del Vehicle nuevo: Order Received → Manufactured → Sold → Delivered → Customer Delivery → Extended Warranty (`Active`) + 3 Months / 1 Year Service (`Tentative`). `VehicleId` + `AssetId` seteados |
| ProductRelatedMaterial | 3-4 | Installed Parts & Accessories: `ProductId` = `Product2` del modelo, `ProductComponentId` = accesorio |
| Test Drive ServiceAppointment | 1-2 | `ParentRecordId` = Asset del vehiculo nuevo; WorkType "Dealer Visit and Test Drive"; `Completed`; + AssignedResource |
| OpportunityLineItem | 1 (+accesorios opc.) | El vehiculo nuevo como linea de la Opp ganada (via `PricebookEntry` estandar del `Product2` del modelo). `Amount` de la Opp = suma de lineas |
| Quote + QuoteLineItem | 1 + 1 | Sobre la Opp ganada, `Status` ~ "Accepted", 1 linea = el vehiculo; setear `Opportunity.SyncedQuoteId` |
| WorkOrder | 2 | **Completos**: Account/PersonContact/Asset nuevo + territorio + WorkType + `Pricebook2Id` + `Subject`/`Description`/`Priority`/`StartDate`/`EndDate`/direccion. 1 `Completed` (mantenimiento, ligado a la Opp ganada via `Opportunity__c`) + 1 `Scheduled` (reparacion en garantia, con `AssetWarrantyId`) |
| WorkOrderLineItem | >=4 | >=2 por WorkOrder — repuestos + mano de obra del Pricebook (mantenimiento: kit de servicio, filtro, hora de taller; reparacion: modulo de bateria, hora de taller). Solo `PricebookEntryId` (no `Product2Id`) |
| WorkPlanTemplate + WorkStepTemplate + WorkPlanTemplateEntry | 1-2 + N + N | Solo si no habia template reusable — checklist tecnico ("Inspeccion de mantenimiento programado — [modelo]", "Reemplazo de modulo de bateria — [modelo]"), 4-6 pasos, sin sufijo de sitio |
| WorkPlan + WorkStep | 1-2 + N | 1 por WorkOrder (`WorkOrderId`), mismo nombre que el template; el del WO completado con `WorkStep.Status='Completed'`, el del agendado con `'New'` |
| ServiceAppointment | 2 | Sobre cada WO (`ParentRecordId`). 1 `Completed` (fechas pasadas + Actual times) + 1 `Scheduled` (ventana futura). **Fase 6 borra la SA "fantasma" `Status='None'`** |
| AssignedResource | 2 (+2 test drive) | Cada SA a un `ServiceResource` tecnico real del territorio. **Fase 6 borra los auto-asignados de mas** |
| Task / Event | ~27 | 6 en la Opp ganada, 4 en el Lead, 3 en el Account, 4 Task + 2 Event en el Vehicle nuevo, >=4 en cada WorkOrder |
| Files (ContentVersion) | 3 | "Buyer's Order — [modelo]" en la Opp ganada; "Reporte de servicio — [modelo]" en el WO de mantenimiento; "Informe de reparacion en garantia — [modelo]" en el WO de bateria |
| **Ficha 360 de la cuenta** | | |
| Contactos relacionados | 1 + 3 | `AccountContactRelation` sobre el Person Account: conyuge/familiar (Person Account nuevo, rol `Occasional Driver`) + 3 Contact del dealer (asesor comercial `Sales Rep`, asesor de servicio `Service Manager`, F&I `F&I Manager`) |
| Order + OrderItem | 4 + ~8 | 0 km (ligado a Opp + Quote + Contract de compraventa) `Delivered`; accesorios entregados `Delivered`; repuestos del service `Delivered`; pack de accesorios pendiente `Draft` (= Opp de accesorios) |
| Contract | 3 | Compraventa `Activated`, financiacion (prendario, 24 cuotas) `Activated`, garantia extendida `Negotiating` (= Opp de garantia). Firmas `CustomerSigned*`/`CompanySigned*` en los activos |
| Case | 3-4 | Garantia de la reparacion (`Working`, ligado al WO de reparacion via `WorkOrder.CaseId`), consulta de accesorios (`Waiting on Customer`), tramite de documentacion (`Closed`), incidente menor resuelto en el service (`Closed`, ligado al WO de mantenimiento) |
| ServiceContract + ContractLineItem + Entitlement | 2 + 3 + 2 | Asistencia en ruta + servicios conectados incluidos con el 0 km (`Activated`, lineas sobre el Asset nuevo) + plan prepago de services (`Draft`, propuesta); asignaciones de asistencia y de garantia de fabrica. `Vehicle.ActiveServiceContractCount` = 1 |
| Claim + ClaimItem + ClaimParticipant | 3 + 4 + 5 | Warranty Claim de la reparacion (`Approved`, `CaseId` + `SourceId` = WO de reparacion), Pre Warranty Authorization del incidente menor (`Closed`), Supplier Recovery Claim (`Submitted`, `RelatedClaimId` = la de garantia). Items con Asset/Vehicle/Product; participantes: comprador `Claimant` + asesor de servicio `Claim Representative` |

Valida campo por campo contra `references/write-map.md`: todo obligatorio (tecnico +
de negocio) tiene un valor propuesto no vacio. Si falta algo, **no escribas nada** —
pide el dato o propone un valor y muestralo para confirmacion.

**Espera la confirmacion explicita del usuario antes de cualquier DML.**

---

## Fase 4 — Elegir la Opportunity a profundizar

De las 3, la **compra del vehiculo nuevo** es la que se completa en detalle (todos los
campos `createable` coherentes, actividades, el Asset/Vehicle entregado, el WorkOrder
ligado). Las otras 2 quedan con los campos minimos de `write-map.md`.

---

## Fase 5 — Creacion (orden de dependencias)

Ejecuta en lotes con `Database.insert(records, false)` (exito parcial + reporte por
registro — ver `references/sf-cli-patterns.md`), en este orden:

1. **Product2** — 1 de vehiculo por cada VehicleDefinition nueva + los productos de
   accesorios (Installed / Compatible parts). El Product2 del **modelo nuevo** va **por
   default con `Type='Bundle'`** (inmutable despues) para poder poblar "Compatible Parts &
   Accessories" en el paso 12; funciona igual como linea de Opp/Quote/Order.
2. **VehicleDefinition** (solo las que falten para la marca/modelos) — con `ProductId`
   del paso 1.
3. **Dealer Account** (solo si no se reuso uno existente).
4. **Person Account** (RT Consumer): `LastName`/`FirstName`/`Salutation` **coherente con
   el genero del comprador**/`PersonEmail`/`PersonMobilePhone`/`Phone`/`PersonMailing*` +
   `*CountryCode` (no texto)/`Auto_IDO_Customer_Status__c` + **los campos Cust360**
   (`SDO_Cust360_Metric1__pc` = loyalty tier, `SDO_Cust360_Metric2__pc` = segmento,
   `Auto_Cust360_Purchase_Score__pc`, `Auto_Cust360_Engagement_Score__pc`,
   `Auto_Cust360_Metric3__pc` = LTV, `SDO_Cust360_Id__pc`, `blng__CustomerProfileId__c`,
   `SDO_Cust360_Contact_Picture_URL__pc` — ver `write-map.md`). Tras el insert, consultar
   su `PersonContactId` — ese es el "Contact" del escenario.
5. **Lead** (RT Automotive Lead), `Status` ~ "Qualified". No se convierte (queda como
   touch previo); la relacion con el Person Account es narrativa.
6. **CampaignMember** — `CampaignId` (campana "Website" existente) + `LeadId` +
   `Status` con `HasResponded=true`.
7. **Actividades del Lead y del Account** (necesitan sus Ids).
8. **3 Opportunities** ligadas al Person Account (`AccountId`) y PersonContact
   (`ContactId`). Con esto se conoce el Id de la Opp ganada para los pasos siguientes.
9. **2 Asset** (uno por vehiculo) ligados a la Person Account y PersonContact.
10. **2 Vehicle** — `AssetId` (del paso 9), `VehicleDefinitionId`, `VehicleIdentificationNumber`,
    `CurrentOwnerId` = Person Account, `Status`/`ConditionType` reales.
11. **1 AssetWarranty** sobre el Asset nuevo (`StartDate`, `WarrantyTermId` si hay uno
    razonable en el org).
12. **Vehicle nuevo — build profundo** (todo `update`/`insert` sobre el Vehicle/Asset del
    paso 10):
    - `update Vehicle` con **todos** los campos escribibles (ver `write-map.md` seccion
      Vehicle) — colores, fabricacion, garantia de fabrica, llantas, head unit, placa,
      odometro + `OdometerReadingUomId`, valores de mercado/residual, `Active*Count`,
      flags de telematica, sistema origen, golden record. Los Make/Model/Year/Trim NO
      se pueden setear.
    - **`AssetMilestone`** x6-8 (`VehicleId` + `AssetId` + `UsageType='Automotive'` +
      `MilestoneType` + `MilestoneDate` + `Stage`; `Description` <= 80 chars).
    - **`ProductRelatedMaterial`** x3-4 (`ProductId` = Product2 del modelo,
      `ProductComponentId` = accesorio, `ComponentRelationship`, `SourcingType`,
      `ComponentLifecycleStatus`, `EffectiveStartDate`).
    - **Test Drive `ServiceAppointment`** x1-2 — `ParentRecordId` = **Asset del vehiculo
      nuevo**, WorkType "Dealer Visit and Test Drive", `Status='Completed'`, tiempos en el
      pasado con `Actual*`; + 1 `AssignedResource` cada una.
    - **`Task` x4 + `Event` x2** con `WhatId` = Vehicle nuevo (Activity / Timeline).
    - **`ProductRelatedComponent`** x3 para "Compatible Parts & Accessories" (requiere que
      el Product2 del modelo sea `Type='Bundle'` desde el paso 1): `ParentProductId` =
      Product2 del modelo, `ChildProductId` = accesorio, `ProductRelationshipTypeId` = el de
      **"Bundle to Bundle Component Relationship"** (`MainProductRoleCat='Bundle'`,
      `AssociatedProductRoleCat='BundleComponent'`) e **`IsDefaultComponent=true`**.
      Confirmado en la corrida Renault: con "Accessories Bundle" (AddOn) falla con "Un
      registro de tipo de relacion con Bundle como funcion debe tener un componente de
      clasificacion de producto como secundario", y sin `IsDefaultComponent=true` falla con
      "Debe agregarse un componente secundario de forma predeterminada para un producto
      principal estatico".
13. Sobre la **Opp ganada**: completar los campos restantes + 6 actividades + 1 file
    ("Buyer's Order") + **`OpportunityLineItem`** del vehiculo (crear la `PricebookEntry`
    estandar del Product2 del modelo si falta) + **`Quote` + `QuoteLineItem`**
    (`Status` ~ "Accepted") y `update Opportunity.SyncedQuoteId`. **`Quote.ExpirationDate`
    posterior a hoy** (no a la `CloseDate` de la Opp): el `CreatedDate` del Quote es el dia
    de la corrida, y un PDF de cotizacion (Fase 9) que diga "emitida hoy, valida hasta hace
    2 meses" se ve roto. Cargar tambien los campos de **trade-in** de la Opp y del Lead
    (`Marca_trade_in__c`, `Modelo_trade_in__c`, ano, `Valor_aproximado_del_trade_in__c`,
    `Comentarios_del_trade_in__c`) con el usado entregado.
14. **2 WorkOrder — completos** (mismo nivel que `pc-crm-salesforce-demos-field-service`):
    a. **WorkOrder** — `AccountId`, `ContactId` (PersonContact), `AssetId` (nuevo),
       `ServiceTerritoryId`, `WorkTypeId`, **`Pricebook2Id` (obligatorio setearlo aca)**,
       `Status`/`Priority` reales, + `Subject`, `Description`, `StartDate`/`EndDate`
       (ventana que contenga las fechas de las SA), direccion (`City`/`CountryCode`). El
       de mantenimiento con `Opportunity__c` = Opp ganada y `Status` ~ "Completed"; el de
       reparacion con `AssetWarrantyId` y `Status` ~ "Scheduled".
    b. **`WorkOrderLineItem`** >=2 por WorkOrder — solo con `PricebookEntryId` (NO
       `Product2Id`), `Quantity`, `UnitPrice`, `Status`. Repuestos + mano de obra
       coherentes (mantenimiento: kit de servicio / filtro / hora de taller; reparacion:
       modulo de bateria / hora de taller).
    c. **Work Plan** (si Dynamic Work Plans esta habilitado): **primero**
       `SELECT Id FROM WorkPlan WHERE WorkOrderId = :woId` — el org auto-genera el
       WorkPlan si el `WorkType` tiene template asociado; si ya hay uno, reusarlo. Si no,
       reusar un `WorkPlanTemplate` compatible o crear `WorkPlanTemplate` + N
       `WorkStepTemplate` (4-6) + `WorkPlanTemplateEntry` (con `ExecutionOrder`); luego
       `WorkPlan` (`WorkOrderId` + `ParentRecordId` = el WO, `Name` = el del template,
       **sin sufijo de sitio**) + un `WorkStep` por paso (`ExecutionOrder`, `Status`
       segun la **regla de estado coherente** de `write-map.md` — el `Status` del WO manda
       el de sus `WorkStep`/`ServiceAppointment`/`WorkOrderLineItem`). `WorkPlan` no tiene
       `Status`; `WorkStep` no tiene `WorkStepTemplateId`.
    d. **>=4 actividades** (`Task`/`Event`, `WhatId` = el WorkOrder) por cada WorkOrder,
       variando el `Type`.
    e. **1 file** por WorkOrder (`ContentVersion` + `ContentDocumentLink`): "Reporte de
       servicio — [modelo]" en el de mantenimiento; "Informe de reparacion en garantia —
       [modelo]" en el de bateria.
15. **2 ServiceAppointment** — `ParentRecordId` = cada WO, `ServiceTerritoryId`,
    `ContactId`, `WorkTypeId`, `EarliestStartTime`/`DueDate` (obligatorios),
    `SchedStartTime`/`SchedEndTime`; el del WO completado con `Status` ~ "Completed" +
    `ActualStartTime`/`ActualEndTime` en el pasado; el otro con `Status` ~ "Scheduled"
    en ventana futura.
16. **2 AssignedResource** — `ServiceAppointmentId` + `ServiceResourceId` (un tecnico
    real por SA).
17. **Limpieza post-insert de WorkOrder** (gotchas FSL): borrar la `ServiceAppointment`
    "fantasma" que el org auto-crea (`SELECT Id FROM ServiceAppointment WHERE
    ParentRecordId IN (:woIds) AND Status='None'`), los `WorkOrderLineItem` vacios
    auto-creados (**`Quantity=null`** — vienen con la `PricebookEntryId` del vehiculo
    heredada del Asset, asi que filtrar por `PricebookEntryId=NULL` no los encuentra), los
    `WorkPlan` **duplicados** (dejar 1 por WO — el auto-generado o el creado, no ambos), y
    los `AssignedResource` que la automatizacion auto-asigna de mas (dejar solo el tecnico
    elegido por SA).
18. **Ficha 360 de la cuenta** (detalle de campos en `write-map.md` seccion "Ficha 360";
    se pidieron a mano en la corrida Renault y ahora son estandar). Un script aparte,
    despues de que existan Opp/Quote/Asset/Vehicle/WO:
    a. **Contactos relacionados** — Person Account del conyuge/familiar (RT Consumer, misma
       direccion) + 3 `Contact` en el **dealer** (asesor comercial, asesor de servicio,
       F&I); luego `AccountContactRelation` (`AccountId` = comprador, `ContactId`,
       `Roles`, `IsActive=true`, `StartDate`). Funciona tambien con el PersonContact de
       otro Person Account.
    b. **Pedidos** — `Order` en `Draft` (con `Pricebook2Id`, `OpportunityId`/`QuoteId`
       donde aplique, `BillToContactId`/`ShipToContactId`, `OrderReferenceNumber`) +
       `OrderItem` (solo `PricebookEntryId`); despues `update` a `Activated` y en otro
       `update` a `Delivered`. Dejar uno en `Draft` (el pack pendiente).
    c. **Contratos** — `Contract` en `Draft` (`StartDate` + `ContractTerm` en meses,
       `Description` como titulo porque **no hay `Name`**, `SpecialTerms`, firmas) y luego
       `update` a `Activated` / `Negotiating` (insertar directo en `Negotiating` da
       `INVALID_STATUS`). Ligar el pedido del 0 km con `Order.ContractId` = compraventa.
    d. **Casos** — RT de servicio, `AssetId` = Asset nuevo; despues
       `update WorkOrder.CaseId` (reparacion → caso de garantia; mantenimiento → caso del
       incidente resuelto en el service).
    e. **Contratos de servicio** — `ServiceContract` (`Pricebook2Id`, `Term`, fechas) +
       `ContractLineItem` (`PricebookEntryId`, `AssetId` = Asset nuevo) → `update
       ApprovalStatus='Activated'` en el incluido con el 0 km; el plan prepago queda
       `Draft`. Crear Product2 + PBE de servicio si faltan (precio 0 para lo incluido).
       `Entitlement` x2 (asistencia en ruta con `ServiceContractId`, garantia de fabrica).
       `update Vehicle.ActiveServiceContractCount`.
    f. **Reclamaciones** — `Claim` x3 (`UsageType='Automotive'`, `ClaimType` +
       `ClaimTypeCode` coherentes, `Status` + `StatusCode`, `AccountId` = comprador,
       `AutoIDO_Dealer_or_IRC__c` = dealer, `CaseId`, `SourceId` = el WorkOrder,
       `ProductId` = repuesto, montos, fechas, `RepairShop*`, `IncidentSite*` con
       `CountryCode`); la de recupero a proveedor con `RelatedClaimId` = la de garantia (se
       inserta despues). `ClaimItem` (`Category='Claim Asset'`, `AssetId`, `VehicleId`,
       `ProductId`, `AssetUsageValue` = km) y `ClaimParticipant` (`Roles` multipicklist:
       `Claimant`, `Claim Representative`).

19. **Piezas de las demos oficiales (1.5.0)** — todas con `optional: true` en el JSON salvo
    las cuentas, contactos y ACR. En `examples/lepic-renault.json` cada una va en la fase
    donde estan sus dependencias:
    a. **Terminos de garantia y codigos de falla** (fase `catalogo`) — `CodeSet`
       (`CodeSetType='Product Fault Code'`, `Code` unico con prefijo de la marca) +
       `ProductFaultCode` (codigo ↔ repuesto o modelo); `WarrantyTerm` x3 (fabrica, bateria,
       extendida: `WarrantyType`, `WarrantyDuration` + `WarrantyUnitOfTime`,
       `EffectiveStartDate` = Install/Purchase Date, `Parts/LaborCovered` + duracion,
       `UsageCovered` + `UsageCoveredUomId` = km) + `ProductWarrantyTerm` (termino ↔ modelo o
       repuesto) + `WarrantyTermCoverage` (piezas cubiertas con su `CoveredCodeId` y piezas
       excluidas con `IsExcluded=true`). El `AssetWarranty` del 0 km apunta al termino de
       fabrica con `WarrantyTermId`.
    b. **Hogar** (fase `cliente`) — `Account` con RT `Auto_IDO_Household` (respaldo
       `SDO_Account_Simple`), 2 `AccountContactRelation` (comprador: `Owner;Primary
       Driver;Decision Maker`, `IsPrimaryMember`; conyuge: `Occasional Driver`; ambos
       `IsIncludedInGroup`) y `PartyRelationshipGroup` (`AccountId` = el hogar,
       `Type='Household'`, `Subtype`, `GroupSize`, `Lifetime*` con la historia de compras).
    c. **Prestamo / leasing** (fase `venta`) — `FinancialAccount` (`Type` = Automotive Loan
       o Automotive Lease, `ProductId` = Product2 del modelo, principal = lo que dice el
       `Contract` de credito, `Term`, `RemainingDuration`, tasa, `OpeningDate`,
       `MaturityDate`, `PaymentDueDate`, `AmountDue`, saldo) + `FinancialAccountParty`
       (`Owner` = comprador, `Driver` = conyuge) + `FinancialAccountBalance` (Principal y
       Total) + `FinancialAccountTransaction` (desembolso `Debit`, cuotas pagas `Credit`
       `Booked`, proxima `Pending`) + `FinancialAccountMilestone` (`UsageType='Automotive'`,
       prenda inscripta = `Title Transferred`). El objeto no tiene lookup a Vehicle/Asset: el
       vinculo es `ProductId` + la parte titular. Los montos deben cerrar: entrega + trade-in +
       principal = precio del 0 km.
    d. **Tasacion del usado** (fase `vehiculo`, despues del Vehicle usado) — `Appraisal`
       (`ReferenceRecordId` = Opp ganada, `UsageType='Automotive'`, `PurposeType`, `Status`,
       `AppraisedById` = asesor del dealer, `InitiatedById` = comprador) + `AppraisalItem`
       (`Type='Vehicle'`, `ReferenceRecordId` = Vehicle usado, VIN, patente, marca/modelo/ano,
       `ConditionType`, `Usage` = km, `CustomerAskingValue`, `InitialValue`) +
       `AppraisalItemAddOn` + `AppraisalAdjustment` (deducciones negativas, adiciones
       positivas, `Status='Approved'`). **Valor inicial + ajustes = trade-in de la Opp.**
    e. **Recall** (fase `vehiculo`) — `ProductServiceCampaign` (`Type='Recall'`,
       `Product2Id` = modelo, `WorkTypeId`, fechas, `Status='In Progress'`) +
       `ProductServiceCampaignItem` (`VehicleId` + `AssetId` del 0 km). El Vehicle lleva
       `ActiveRecallCount=1`, `IsRecallOpen=true`. Se resuelve en el WO de reparacion:
       `WorkOrder.ProductServiceCampaignId`/`ProductServiceCampaignItemId` + un
       `WorkOrderLineItem` de mano de obra con `ProductServiceCampaignItemId`.
    f. **Alertas de la consola** (`RecordAlert`, repartidas por fase) — `WhatId` = registro
       donde se muestra (Vehicle, Person Account, FinancialAccount), `Subject`,
       `Description`, `Severity` (Error/Warning/Info), `IsActive`, `EffectiveDate` y
       `ValidUntilDate` **futura** (si vence, la consola no la muestra; `refresh` la corre).
       `RecordAlertCategoryId` no se puede crear: se toma de alertas existentes de la org por
       constante (`ra_cat_*`, campo opcional). La telemetria del auto conectado
       (`VehicleTelematicsActnblEvnt`) es un evento de plataforma: no queda como registro,
       por eso la alerta telematica va como `RecordAlert` sobre el Vehicle y es el origen del
       caso de garantia.
    g. **Flota** (fase `flota`, opcional: borrarla si la demo no es B2B) — empresa del
       comprador (`Account` RT `Auto_IDO_Commercial`), un Contact chofer, ACR del comprador,
       Product2 + VehicleDefinition del modelo de flota, 2 Asset + 2 Vehicle, `Fleet`
       (`Type='Commercial'`, `CurrentOwnerId` = empresa) + `FleetAsset` x2 (`Status`, km) +
       `FleetParticipant` (Manager = comprador, Driver = chofer), Opp de ampliacion, alerta de
       service vencido sobre uno de los vehiculos y una Task.

> **Apex anonimo**: cada script corre como **una transaccion** — una excepcion no
> capturada hace rollback de TODO lo insertado antes. Para los objetos que pueden chocar
> con `DUPLICATE_VALUE` (p. ej. `ProductRelationshipType`, `PricebookEntry`,
> `UnitOfMeasure`, `CampaignMember`) hacer **SOQL de pre-check y reusar** el Id existente
> en vez de insertar a ciegas. Mantener el resto en `Database.insert(list, false)`.

---

## Fase 6 — Verificacion post-write (bloqueante)

Para cada registro, re-consultar y confirmar que los obligatorios de `write-map.md`
(tecnicos + de negocio) persistieron. Chequeos especificos:

- `Vehicle`: `AssetId`, `VehicleDefinitionId`, `VehicleIdentificationNumber` no vacios;
  el Vehicle nuevo con los campos del build profundo persistidos (spot-check ~15 campos).
- `ServiceAppointment`: `ParentRecordId` apunta al WorkOrder correcto; `Status` es el
  esperado; el `Completed` tiene `ActualStartTime`/`ActualEndTime`. **No quedo ninguna SA
  `Status='None'`** (la fantasma) colgando de los WorkOrder.
- `AssignedResource`: existe **exactamente 1** por ServiceAppointment (test drives
  incluidos) y es el tecnico elegido — borrar los auto-asignados de mas.
- `WorkOrder` de mantenimiento: `Opportunity__c` apunta a la Opp ganada; ambos WO con
  `Pricebook2Id` seteado.
- `WorkOrderLineItem`: `SELECT count() ... WHERE WorkOrderId IN (...)` >= 4; cada uno con
  `PricebookEntryId`, `Quantity`, `UnitPrice`; **ninguno con `PricebookEntryId=NULL`**
  (los vacios auto-creados deben estar borrados).
- `WorkPlan`: **exactamente 1 por WorkOrder** (no quedo el auto-generado + el creado);
  `WorkOrderId` apunta al WO correcto; sus `WorkStep` (`ExecutionOrder`, `Status`)
  persistieron; ni `WorkPlanTemplate.Name` ni `WorkPlan.Name` llevan sufijo de sitio.
- **Estado coherente**: `WorkStep`, `ServiceAppointment` y `WorkOrderLineItem` de cada
  WorkOrder estan en el estado que corresponde al `Status` del WO (ver tabla en
  `write-map.md`) — nada quedo en `Completed` si el WO no lo esta, y viceversa.
- `CampaignMember`: existe 1 para el Lead, con `HasResponded=true`.
- `AssetMilestone`: `SELECT count() ... WHERE VehicleId=<vehiculo nuevo>` = lo planeado.
- `ProductRelatedMaterial`: `SELECT count() ... WHERE ProductId=<Product2 del modelo>`.
- Test drive: `SELECT count() FROM ServiceAppointment WHERE ParentRecordId=<Asset nuevo>`.
- Opp ganada: `HasOpportunityLineItem=true`, `SyncedQuoteId` no vacio; el `Quote` con
  su `QuoteLineItem` y `TotalPrice` = precio del vehiculo.
- `ProductRelatedComponent`: `SELECT count() ... WHERE ParentProductId=<Product2 del modelo>` = 3.
- **Ficha 360**: `AccountContactRelation` (indirectas) = 4 con sus `Roles`; `Order`
  (`Status`, `TotalAmount`) = lo planeado, 3 `Delivered` + 1 `Draft`; `Contract` con
  `ContractNumber`/`Status`/`EndDate` calculado; `Case` con `WorkOrder.CaseId` seteado en
  ambos WO; `ServiceContract` (`ApprovalStatus`, `LineItemCount`) + 2 `Entitlement`
  `Active`; `Claim` x3 con su `CaseId`, `(SELECT Id FROM ClaimItems)` y
  `(SELECT Id FROM ClaimParticipants)` no vacios.
- **Piezas 1.5.0**: `Appraisal` con 1 `AppraisalItem` y `SUM(AdjustmentValue)` +
  `InitialValue` = trade-in de la Opp; `FinancialAccount` con 2 `FinancialAccountParty`,
  >= 3 `FinancialAccountTransaction` y 2 `FinancialAccountBalance`; `ProductServiceCampaignItem`
  con `VehicleId` = Vehicle nuevo y el WO de reparacion con `ProductServiceCampaignItemId`;
  `RecordAlert` activas con `ValidUntilDate` > hoy; `AssetWarranty.WarrantyTermId` no vacio;
  hogar con 2 ACR; si hay flota, `Fleet` con 2 `FleetAsset` y 2 `FleetParticipant`.

Si algo obligatorio quedo vacio (validation rule / FLS que lo dropeo) → no dar el
registro por bueno; corregir o avisar exactamente que campo fallo y por que.

---

