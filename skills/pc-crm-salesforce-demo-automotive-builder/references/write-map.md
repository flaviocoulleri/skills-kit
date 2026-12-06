# Mapa de escritura (contrato Q07)

Declara, objeto por objeto, que campos toca el skill y su obligatoriedad. Es la fuente
de verdad para el **gate pre-write** (Fase 3) y la **verificacion post-write** (Fase 6).

Convenciones:

- **Rol**: `simple` (texto/numero/fecha), `picklist`, `lookup`.
- **Obligatorio**: `T` = tecnico (`createable=true`, `nillable=false`, sin default), `N`
  = de negocio (lo exige este skill aunque el schema lo permita opcional), `—` = opcional.
- **Valor**: orientativo, **nunca contractual**. API names custom y valores de picklist
  mandan del `describe` real (Fase 2, cacheado en `orgMeta`).
- `⚠ resolver en runtime` = depende de la config del org; describe primero.

## Regla transversal: "todos los campos completos" en la Opp ganada

Para la **Opportunity ganada** (la profunda), el Person Account y el Vehicle nuevo:
tratar como `N` **todo campo `createable` no de sistema** y completarlo con datos
plausibles y coherentes con la marca — nunca "N/A" ni "test".

---

## VehicleDefinition (0-2 — solo si no existen para la marca/modelos pedidos)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Name | simple | T | Formato del catalogo del org: `"<anio> <Marca> <Modelo> <Trim>"` (p. ej. "2026 Toyota bZ4X Limited") |
| ProductId | lookup | **T** | a `Product2` — **obligatorio**. Crear un `Product2` de vehiculo por cada VehicleDefinition nueva (paso 1 de Fase 5). Si se quiere la related list "Compatible Parts & Accessories" del Vehicle, ese `Product2` va con `Type='Bundle'` (inmutable despues) |
| VehicleClass | simple | N | p. ej. "SUV", "Sedan", "Pickup" |
| ModelCode | simple | N | codigo corto del modelo |
| VariantName | simple | N | el trim/version |
| BodyType | simple | N | |
| FuelType | picklist | N | valor real del describe (Gasoline / Electric / Hybrid / ...) |
| DrivetrainType | picklist | N | FWD / RWD / AWD / ... segun el describe |
| TransmissionType | picklist | N | |

Crear una para el **modelo nuevo** y otra para el **usado** si ninguna del catalogo
matchea. Si el usuario elige la marca del propio org ("Electra Motors"), reusar los Ids
del catalogo (`references/automotive-schema.md`) y **no** crear ninguna.

---

## Dealer Account (0-1 — solo si no se reusa uno existente)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Name | simple | T | `"<Apellido>'s <Marca> of <Ciudad>"` o el formato que use el org |
| RecordTypeId | lookup | N | RT `Auto_IDO_Dealer` |
| BillingStreet/City/State/PostalCode/Country | simple | N | direccion real de la ciudad elegida |
| Phone | simple | N | |
| AutoIDO_Dealer_Status__c | picklist | N | p. ej. "Active - Steady" (valor real del describe) |

Preferir **siempre** reusar un `Auto_IDO_Dealer` existente con territorio de Field
Service activo. Crear uno solo si no hay ninguno razonable.

---

## Account — Person Account (1, el comprador)

Insertar como Person Account: `RecordTypeId` = RT person (`Auto_IDO_Consumer`) +
campos `Person*`.

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| RecordTypeId | lookup | N | RT `Auto_IDO_Consumer` (person) — confirmar `IsPersonAccount=true` |
| LastName | simple | T | apellido del comprador |
| FirstName | simple | N | |
| Salutation | picklist | N | |
| PersonEmail | simple | N | formato valido |
| PersonMobilePhone / Phone | simple | N | |
| PersonMailingStreet/City/State/PostalCode/Country | simple | N | direccion coherente con la ciudad del dealer |
| PersonBirthdate | simple | N | |
| PersonLeadSource | picklist | N | valor real (p. ej. "Website") |
| Auto_IDO_Customer_Status__c | picklist | N | "Customer" (valor real del describe) |
| Description | simple | N | 1-2 lineas sobre el comprador |

### Campos Cust360 (componente "Customer 360" del layout) — completar todos

Resolver los API names por Label en el describe (`__pc` = person fields). En el org de
referencia:

| Label | API name | Tipo | Valor sugerido |
|---|---|---|---|
| Cust360 Id | `SDO_Cust360_Id__pc` | string | id externo, p. ej. "C360-<PAIS>-000NNNN" |
| Customer Profile Id | `blng__CustomerProfileId__c` | string(50) | "CP-<PAIS>-000NNNN" |
| Cust360 Metric 1 | `SDO_Cust360_Metric1__pc` | string | **loyalty tier** (p. ej. "Gold") |
| Cust360 Metric 2 | `SDO_Cust360_Metric2__pc` | string | **segmento** (p. ej. "EV Premium - Particular") |
| Cust360 Contact Picture URL | `SDO_Cust360_Contact_Picture_URL__pc` | string(255) | **valor fijo** en el org de referencia: `/resource/1788315088000/hombre1` (static resource). Si el comprador es mujer, usar el static resource equivalente del org — no una URL externa |
| Cust360 Purchase Score | `Auto_Cust360_Purchase_Score__pc` | double | 0-100 (p. ej. 82) |
| Cust360 Lifetime Value | `Auto_Cust360_Metric3__pc` | string | "USD NN,NNN" (~ Amount de la Opp ganada + servicios) |
| Cust360 Engagement Score | `Auto_Cust360_Engagement_Score__pc` | double | 0-100 (p. ej. 76) |

Hermanos opcionales del mismo grupo (completar si el usuario los pide): `SDO_Cust360_CSAT__pc`,
`SDO_Cust360_ChurnRisk__pc` ("Risk of Churn"), `Auto_Cust360_Metric_4__pc`, `pi__score__pc`
("Account Engagement Score").

Tras el insert: `SELECT PersonContactId FROM Account WHERE Id='<accId>'` → ese Id es el
**Contact** del escenario (se usa en `Opportunity.ContactId`, `Asset.ContactId`,
`WorkOrder.ContactId`, `ServiceAppointment.ContactId`).

---

## Lead (1)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| LastName | simple | T | |
| Company | simple | N | el describe del org no lo marca obligatorio para el RT Automotive, pero setearlo igual (p. ej. "Individual Consumer") |
| FirstName | simple | N | |
| RecordTypeId | lookup | N | RT `AutoIDO_Automotive_Lead` |
| Email / Phone / MobilePhone | simple | N | |
| Street/City/State/PostalCode/Country | simple | N | |
| LeadSource | picklist | N | valor real (p. ej. "Website") |
| Status | picklist | N | valor equivalente a **"Qualified"** — confirmar en el describe |
| Description | simple | N | que modelo le interesa y por que |

No se convierte. La relacion con el Person Account es narrativa (mismo nombre / misma
persona, distinto registro), igual que en `pc-crm-salesforce-demo-sales`.

Relacionadas: 4 actividades (`WhoId` = el Lead) + 1 `CampaignMember` (abajo).

---

## CampaignMember (1 — Campaign History del Lead)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| CampaignId | lookup | T | una `Campaign` existente coherente con `LeadSource='Website'` (Type ~ "Web Marketing" / "Web-to-Lead"). Crear campana solo si no hay ninguna razonable |
| LeadId | lookup | T | el Lead |
| Status | picklist | N | uno de los `CampaignMemberStatus` de esa campana con `HasResponded=true` (normalmente **"Responded"**) — asi el Lead figura como respondido |

Pre-check antes de insertar (`SELECT Id FROM CampaignMember WHERE LeadId=...`) para no
chocar con `DUPLICATE_VALUE` si se reejecuta.

---

## Opportunity (3, ligadas al Person Account; 1 se profundiza)

Las 3, campos base:

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Name | simple | T | p. ej. "<Comprador> — <anio> <Marca> <Modelo>" |
| AccountId | lookup | N | el Person Account |
| ContactId | lookup | N | el PersonContact |
| RecordTypeId | lookup | N | RT `AutoIDO_Automotive_Opportunity` |
| StageName | picklist | T | valor real del schema |
| CloseDate | date | T | |
| Amount | simple | N | en USD, coherente con el modelo |
| Type | picklist | N | p. ej. "New Business" |
| LeadSource | picklist | N | |

Reparto sugerido (los `StageName` pueden venir traducidos — en el org de referencia hoy son
Calificacion / Descubrimiento / Propuesta/Cotizacion / Negociacion / Closed Won / Closed
Lost; usar el valor exacto del describe):
- **A — compra del vehiculo nuevo** (la profunda): `StageName` ~ "Closed Won",
  `CloseDate` ~1-2 meses atras, `Amount` = precio del modelo nuevo.
- **B — accesorios / cargador + instalacion**: `StageName` ~ "Proposal/Quote", futura.
- **C — garantia extendida / plan de servicio**: `StageName` ~ "Negotiation".

Campos de **trade-in** (Opp y Lead — confirmados en el org de referencia; en el Lead el ano
es `Anio_trade_in__c`, en la Opp `A_o_trade_in__c`): `Marca_trade_in__c`,
`Modelo_trade_in__c`, ano, `Valor_aproximado_del_trade_in__c`, `Comentarios_del_trade_in__c`
= el usado entregado. El Lead ademas tiene `Make__c`/`Model__c`/`Year__c`/`Trim__c` (lo que
busca), `Trade_In_*`, `Mileage__c`, `Competitor_*` y `Next_Best_Action__c`.

La **Opp A** suma la regla transversal ("todos los campos completos") + explicitos:

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Description | simple | N | 2-4 lineas coherentes con la etapa |
| NextStep | simple | N | breve y accionable |
| Pricebook2Id | lookup | T ⚠ resolver en runtime | setear si se cargan line items o si el org es multi-pricebook |

Relacionadas a la Opp A: 6 actividades (`WhatId` = la Opp), 1 file "Buyer's Order",
el WorkOrder de mantenimiento (`Opportunity__c`), **1 `OpportunityLineItem`** (el
vehiculo) y **1 `Quote` + `QuoteLineItem`** sincronizados (ver secciones abajo).

---

## PricebookEntry + OpportunityLineItem (1 linea en la Opp A — el vehiculo)

| Objeto / Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| PricebookEntry.Pricebook2Id | lookup | T | el estandar (mismo que `Opportunity.Pricebook2Id`) |
| PricebookEntry.Product2Id | lookup | T | el `Product2` del **modelo nuevo** |
| PricebookEntry.UnitPrice | simple | T | precio del modelo nuevo |
| PricebookEntry.IsActive | bool | N | `true` |
| OpportunityLineItem.OpportunityId | lookup | T | la Opp A |
| OpportunityLineItem.PricebookEntryId | lookup | T | la PBE de arriba |
| OpportunityLineItem.Quantity | simple | T | 1 |
| OpportunityLineItem.UnitPrice | simple | T | = precio del modelo |
| OpportunityLineItem.Description | simple | N | modelo + VIN + color |

Pre-check de la PBE (`SELECT Id FROM PricebookEntry WHERE Pricebook2Id=... AND Product2Id=...`)
y del OLI para no duplicar. Al haber lineas, `Opportunity.Amount` pasa a ser la **suma de
lineas** — con 1 linea al precio del modelo, queda igual.

Opcional: agregar los 4 accesorios "installed" como lineas extra (cambia el `Amount`).

---

## Quote + QuoteLineItem (1 + 1 sobre la Opp A)

| Objeto / Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Quote.Name | simple | T | "Cotizacion - <anio> <Marca> <Modelo>" |
| Quote.OpportunityId | lookup | T | la Opp A |
| Quote.Pricebook2Id | lookup | N | el estandar |
| Quote.Status | picklist | N | valor real (~ **"Accepted"**; el describe da Draft/Presented/Accepted/...) |
| Quote.ExpirationDate | date | N | ~ `CloseDate` de la Opp |
| Quote.QuoteToName / Email / Phone / Billing* | simple | N | datos del comprador (`BillingCountryCode`, no texto) |
| Quote.Description | simple | N | 1-2 lineas |
| QuoteLineItem.QuoteId | lookup | T | el Quote |
| QuoteLineItem.PricebookEntryId | lookup | T | la misma PBE del OLI |
| QuoteLineItem.Product2Id | lookup | T | el `Product2` del modelo |
| QuoteLineItem.Quantity | simple | T | 1 |
| QuoteLineItem.UnitPrice | simple | N | = precio del modelo |

Tras crear el Quote: `update Opportunity(Id=oppA, SyncedQuoteId=quote.Id)` para
sincronizarlo (aparece como "Synced" en la Opp).

---

## AssetMilestone (6-8 — Timeline / Milestones del Vehicle nuevo)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Name | simple | T | etiqueta corta ("Entrega al cliente", ...) |
| AssetId | lookup | T | el Asset del vehiculo nuevo |
| VehicleId | lookup | N | el Vehicle nuevo — **setearlo** (es lo que lo muestra en la related list del Vehicle) |
| UsageType | picklist | T | `Automotive` |
| MilestoneType | picklist | T | valores reales: `Order Received`, `Manufactured`, `Delivered`, `Sold`, `Customer Delivery`, `Extended Warranty`, `3 Months Service`, `6 Months Service`, `1 Year Service`, `3 Year Service`, `5 Year Service`, `Critical Recall` |
| MilestoneDate | date | T | escalonadas por el ciclo de vida |
| Stage | picklist | T | `Active` (pasadas) / `Tentative` (futuras) / `Expired` |
| Description | simple | N | **max 80 caracteres** — recortar |

Set sugerido: Order Received → Manufactured → Sold → Delivered → Customer Delivery →
Extended Warranty (todas `Active`) + 3 Months Service + 1 Year Service (`Tentative`).

---

## ProductRelatedMaterial (3-4 — "Installed Parts & Accessories" del Vehicle)

La related list del Vehicle filtra por `ProductId` = el `Product2` del **modelo** del
vehiculo (via `VehicleDefinition.ProductId`). Requiere `Product2` de accesorios creados.

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Name | simple | T | nombre corto del accesorio |
| ProductId | lookup | N (para que aparezca) | el `Product2` del modelo del vehiculo |
| ProductComponentId | lookup | N | el `Product2` del accesorio |
| QuantityPerProductUnit | simple | N | 1 |
| RelationshipType | picklist | N | `Manufacturing` / `Service` |
| ComponentRelationship | picklist | N | `Primary` (instalado) / `Compatible` |
| ComponentLifecycleStatus | picklist | N | `Active` |
| SourcingType | picklist | N | `OEM` / `OEM_Approved` / `Aftermarket` / `Generic` |
| EffectiveStartDate | date | N | fecha de entrega |

---

## ProductRelatedComponent (3 — "Compatible Parts & Accessories" del Vehicle)

El insert exige que el `Product2` **padre** (`ParentProductId` = el Product2 del modelo,
por el que filtra la related list) tenga `Type='Bundle'`. `Product2.Type` es
**inmutable** post-creacion y `VehicleDefinition.ProductId` tambien → crear el `Product2`
del modelo como `Type='Bundle'` **desde el paso 1** (es el default del skill desde 1.3.0).

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| ParentProductId | lookup | T | el `Product2` del modelo (`Type='Bundle'`) |
| ChildProductId | lookup | N | el `Product2` del accesorio compatible |
| ProductRelationshipTypeId | lookup | T | **"Bundle to Bundle Component Relationship"** (`SELECT Id FROM ProductRelationshipType WHERE MainProductRoleCat='Bundle' AND AssociatedProductRoleCat='BundleComponent'`). Confirmado 2026-10-01: el "Accessories Bundle" (AddOn) falla ("...debe tener un componente de clasificacion de producto como secundario"). No crear tipos nuevos (`DUPLICATE_VALUE`) |
| Quantity | simple | N | 1 |
| Sequence | simple | N | 1..n |
| IsDefaultComponent | bool | **T (runtime)** | **`true`** — con `false` falla: "Debe agregarse un componente secundario de forma predeterminada para un producto principal estatico" |
| IsComponentRequired | bool | N | `false` |

---

## Test Drive ServiceAppointment (1-2 — related list "Test Drive Appointments" del Vehicle)

`ServiceAppointment` **no tiene lookup a `Vehicle`**; la related list del Vehicle resuelve
por el **Asset** del vehiculo. Crear la SA con `ParentRecordId` = el Asset del vehiculo
nuevo.

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| ParentRecordId | lookup | T | el **Asset** del vehiculo nuevo |
| Subject | simple | N | "Test drive <modelo> - <comprador>" |
| WorkTypeId | lookup | N | WorkType equivalente a "Dealer Visit and Test Drive" |
| ServiceTerritoryId | lookup | N | el del escenario |
| ContactId | lookup | N | el PersonContact |
| Status | picklist | N | `Completed` |
| EarliestStartTime / DueDate | datetime | T | ventana en el pasado (antes de la compra) |
| SchedStartTime / SchedEndTime / ActualStartTime / ActualEndTime | datetime | N | en el pasado |
| Description | simple | N | |

+ 1 `AssignedResource` por test drive (un `ServiceResource` del territorio).

---

## Vehicle — actividades (Activity / Timeline: 4 Task + 2 Event)

`Task` y `Event` con `WhatId` = el Vehicle nuevo (soporta ambos). Alimentan la pestana
Timeline / Activity del Vehicle.

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Subject | simple | T | PDI, alta en app, registro ante autoridad, recordatorio rotacion de neumaticos / entrega, onboarding |
| WhatId | lookup | N | el Vehicle nuevo |
| WhoId | lookup | N | el PersonContact |
| Type (Task) | picklist | N | valores reales (`Call`/`Email`/`Meeting`/`Prep`/`Other`) |
| Status (Task) | picklist | T | `Completed` (pasadas) / `Not Started` (futura) |
| ActivityDate (Task) / StartDateTime+EndDateTime+DurationInMinutes (Event) | — | T | fechas alrededor de la entrega |

---

## Asset (2 — uno por vehiculo)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Name | simple | T | "<anio> <Marca> <Modelo> — VIN …<4 ultimos>" |
| AccountId | lookup | N | el Person Account |
| ContactId | lookup | N | el PersonContact |
| Product2Id | lookup | — | opcional; solo si hay un Product2 de vehiculo razonable en el org |
| SerialNumber | simple | N | el VIN |
| Status | picklist | N | nuevo ~ "Registered" / "Purchased"; usado ~ "Registered" |
| PurchaseDate | date | N | nuevo = `CloseDate` de la Opp A; usado = varios anios atras |
| InstallDate | date | N | fecha de entrega |
| Price | simple | N | |

---

## Vehicle (2 — uno por Asset)

### Campos base (los 2 vehiculos)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Name | simple | T | igual criterio que el Asset |
| AssetId | lookup | T | el Asset del paso anterior |
| VehicleDefinitionId | lookup | T | del catalogo (reuso) o de la VehicleDefinition creada |
| VehicleIdentificationNumber | simple | T | VIN de 17 caracteres, plausible, distinto por vehiculo |
| CurrentOwnerId | lookup | N | el Person Account |
| Status | picklist | N | nuevo ~ "Registered"; usado ~ "Operated/Maintained" o "Resold" |
| ConditionType | picklist | N | nuevo = "New"; usado = "Old" |
| LastOdometerReading | simple (double) | N | el API name real del odometro es **`LastOdometerReading`** (no `OdometerReading`). nuevo ~ bajo; usado ~ alto |
| OdometerReadingDate | date | N | |
| OdometerReadingUomId | lookup | N | a `UnitOfMeasure`; usar "Kilometers" — si no existe, crearlo (`Type='Custom'`, `UnitCode='km'`) |
| OdometerStatus | picklist | N | `New`/`Normal`/`Altered`/... |
| ExteriorColor / InteriorColor | simple | N | |

### Build profundo — SOLO el Vehicle nuevo (`N` = "todos los campos completos")

Completar **todos** los campos escribibles con datos plausibles y coherentes con la marca:

| Campo | Nota |
|---|---|
| UpholsteryType / UpholsteryColor | tapiceria |
| ManufacturedDate / ManufacturingBatchNumber / ManufacturingPlantName | fabricacion |
| ManufacturerWarrantyStartDt / ManufacturerWarrantyEndDate | garantia de fabrica (~6 anios) |
| FrontRimSize / RearRimSize / FrontTireSize / RearTireSize | llantas y neumaticos |
| SteeringType / GearBoxType / CylinderCount / EngineNumber / ChassisNumber | tren motriz (EV: `CylinderCount='0'`) |
| HeadUnitName / HeadUnitSecurityCode / IgnitionKeyCode | infotainment / llaves |
| VehicleRegistrationNumber / RegistrationValidityDate | placa del pais del dealer + validez |
| LocationStreet / LocationCity / LocationPostalCode / LocationCountryCode | ubicacion (usar `LocationCountryCode`, no texto) |
| MarketPrice / MarketPriceDate / MarketPriceSource / AverageMarketValue / HighestMarketValue / LowestMarketValue | valores de mercado |
| LatestResidualValue / LatestResidualValueDate | valor residual |
| ActiveWarrantyCount / ActiveServiceContractCount / ActiveSubscriptionCount / ActiveRecallCount | **enteros escribibles** — setear coherente (p. ej. 2 / 1 / 1 / 0) |
| LastServiceDate | = fecha del WO de mantenimiento |
| IsRecallOpen / IsTelematicsServiceActive / IsConnectedServiceActive | flags |
| StockCode / SourceSystemName / SourceSystemIdentifier / ExtlSystemVehicleIdentifier | codigos de sistema |
| AutoIDO_Golden_Record__c | `true` |

**NO escribibles por API** (`INVALID_FIELD_FOR_INSERT_UPDATE`) — quedan vacios, es
limitacion de plataforma (los llena la ingesta de datos de Automotive): **`MakeName`,
`ModelName`, `ModelYear`, `TrimLevel`**. Tambien omitir `RegistrationRegionCode` y
`OdometerState` si son picklists sin valores activos.

---

## AssetWarranty (1 — sobre el Asset nuevo)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| AssetId | lookup | T | el Asset nuevo |
| StartDate | date | T | fecha de entrega del vehiculo nuevo |
| EndDate | date | N | +3 / +5 anios |
| WarrantyTermId | lookup | N | reusar un `WarrantyTerm` del org si hay uno razonable (`SELECT Id, Name FROM WarrantyTerm LIMIT 20`); si no, omitir |
| WarrantyType | picklist | N | "Standard" |

---

## WorkOrder (2 — completos, al nivel de `pc-crm-salesforce-demos-field-service`)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Subject | simple | N | "Primer mantenimiento programado — <modelo>" / "Reemplazo de modulo de bateria (garantia) — <modelo>" |
| AccountId | lookup | N | el Person Account |
| ContactId | lookup | N | el PersonContact |
| AssetId | lookup | N | el Asset nuevo |
| ServiceTerritoryId | lookup | N | territorio activo del dealer/ciudad (reuso) |
| WorkTypeId | lookup | N | "Maintenance" / "Battery Replacement" (o equivalentes del org) |
| **Pricebook2Id** | lookup | **T (de negocio)** | el estandar. **Setearlo en la creacion del WO** — si no, insertar `WorkOrderLineItem` falla con `FIELD_INTEGRITY_EXCEPTION` (mismo patron que `Opportunity.Pricebook2Id`). |
| Status | picklist | N | mantenimiento ~ "Completed"; reparacion ~ "New" / "Scheduled" |
| Priority | picklist | N | mantenimiento ~ "Medium"; reparacion ~ "High" |
| StartDate / EndDate | datetime | N | ventana que **contenga** las fechas de las SA; mantenimiento en el pasado, reparacion a futuro |
| Description | simple | N | 2-3 lineas del trabajo |
| Street / City / PostalCode / CountryCode | simple | N | direccion del dealer/cliente (usar `CountryCode`, no texto) |
| Opportunity__c | lookup | N (Fase 6 lo verifica) | **solo el de mantenimiento** → Opp A |
| AssetWarrantyId | lookup | N | **solo el de reparacion** → la AssetWarranty creada |

Relacionados a cada WorkOrder: `WorkOrderLineItem` (abajo), `WorkPlan` (abajo),
>=4 actividades (`WhatId` = el WO) y 1 file de evidencia.

### Regla de estado coherente (WorkOrder profundo + sus hijos)

El `Status` del WorkOrder **manda** el estado de todo lo que cuelga — no dejar hijos en
un estado que contradiga al WO:

| WorkOrder | WorkStep | ServiceAppointment | WorkOrderLineItem |
|---|---|---|---|
| `Completed` | todos `Completed` | `Completed` + `ActualStartTime`/`ActualEndTime` | `Completed` |
| `In Progress` | los primeros `Completed`/`In Progress`, el resto `New` (ninguno debe quedar como si el trabajo estuviera cerrado) | `In Progress` + `ActualStartTime` seteado, **`ActualEndTime` vacio** | `In Progress` |
| `New` / `Scheduled` | todos `New` | `Scheduled`, sin campos `Actual*` | `New` |

Si el usuario pide cambiar el `Status` del WorkOrder despues de creado, **propagar** el
cambio a `WorkStep`, `ServiceAppointment` (incl. limpiar/poner `Actual*`) y
`WorkOrderLineItem` en la misma pasada.

---

## WorkOrderLineItem (>=2 por WorkOrder)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| WorkOrderId | lookup | T | |
| PricebookEntryId | lookup | T | del Pricebook estandar. **NO setear `Product2Id` directo** (tira `FIELD_INTEGRITY_EXCEPTION`; se autocompleta desde la PBE) |
| Quantity | simple | T | |
| UnitPrice | simple | T | coherente con el Pricebook |
| Status | picklist | N | valor real (`Completed` en el WO de mantenimiento, `New` en el agendado) |
| Description | simple | N | |
| Subject | simple | N | nombre del repuesto / linea de mano de obra |

Contenido sugerido — mantenimiento: kit de servicio, filtro de habitaculo, hora de
taller. Reparacion en garantia: modulo de bateria, hora de taller (precio 0 o simbolico
por ser garantia). Si el Pricebook no tiene productos razonables → crear `Product2` +
`PricebookEntry` de repuesto (data del escenario, igual que los accesorios del Vehicle).

---

## Work Plan (checklist tecnico — 1 por WorkOrder, si Dynamic Work Plans esta habilitado)

Requiere el feature "Dynamic Work Plans" (`WorkPlan`, `WorkPlanTemplate`,
`WorkPlanTemplateEntry`, `WorkStep`, `WorkStepTemplate` — describe antes). Si el describe
de alguno falla (`INVALID_TYPE`) → seguir **sin** Work Plan (no bloquea la corrida) y
aclararlo en el reporte.

Antes de crear un `WorkPlanTemplate` nuevo: buscar uno reusable
(`SELECT Id, Name, IsActive FROM WorkPlanTemplate`). Si ninguno encaja, crear uno nuevo
es aceptable sin gate adicional (catalogo de checklist, no config de despacho).

⚠ **`WorkPlan` auto-generado**: si el `WorkType` del WorkOrder tiene un `WorkPlanTemplate`
asociado, el org crea el `WorkPlan` + sus `WorkStep` **solo** al insertar el WorkOrder.
Antes de crear el WorkPlan: `SELECT Id FROM WorkPlan WHERE WorkOrderId = :woId` — si ya
existe, **reusarlo** (como mucho actualizar `WorkStep.Status`), no crear un duplicado.
`WorkStep` **no tiene `WorkStepTemplateId`**.

| Objeto | Cant | Detalle |
|---|---|---|
| WorkPlanTemplate | 1 por checklist | solo `Name`, `Description`, `IsActive=true` |
| WorkStepTemplate | N (4-6) | 1 por item del checklist (`Name`, `Description`, `IsActive=true`; `ActionDefinition` vacio para pasos manuales) |
| WorkPlanTemplateEntry | N | une cada `WorkStepTemplate` al `WorkPlanTemplate`, con `ExecutionOrder` (1,2,3...) |
| WorkPlan | 1 por WorkOrder | `ParentRecordId` = el WorkOrder, `WorkOrderId` = el mismo Id. **`WorkPlan` no tiene campo `Status`/`IsActive`** — el estado del checklist vive en cada `WorkStep`. La related list "Work Plans" del WorkOrder filtra por **`WorkOrderId`** (no `ParentRecordId`). |
| WorkStep | N | 1 por paso (`WorkPlanId`, `Name`, `Description`, `ExecutionOrder`, `Status`). **No tiene `WorkStepTemplateId`.** `Status` segun la regla de estado coherente de la seccion WorkOrder |

**Regla de nombre**: `WorkPlanTemplate.Name` / `WorkPlan.Name` = el nombre del checklist
("Inspeccion de mantenimiento programado — <modelo>", "Reemplazo de modulo de bateria —
<modelo>") — **sin** sufijo de sitio/cuenta. El WorkPlan ya queda ligado al WO por
`WorkOrderId`.

`WorkStep.Status` valores reales: `New`, `In Progress`, `Paused`, `Completed`,
`Not Applicable`. → WO de mantenimiento: pasos en `Completed`. WO agendado: pasos en `New`.

---

## ServiceAppointment (2 — uno por WorkOrder)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| ParentRecordId | lookup | T | el `WorkOrder` correspondiente (campo polimorfico) |
| EarliestStartTime | datetime | T | |
| DueDate | datetime | T | |
| ServiceTerritoryId | lookup | N | mismo del WorkOrder |
| ContactId | lookup | N | el PersonContact |
| WorkTypeId | lookup | N | mismo del WorkOrder |
| Subject | simple | N | |
| SchedStartTime / SchedEndTime | datetime | N | ventana agendada (duracion segun el WorkType) |
| ActualStartTime / ActualEndTime | datetime | N | **solo** el `Completed`, en el pasado |
| Status | picklist | N | mantenimiento ~ "Completed"; reparacion ~ "Scheduled" |
| Description | simple | N | |

⚠ **Gotcha (importado de FSL)**: al insertar el `WorkOrder` el org puede auto-generar una
`ServiceAppointment` "fantasma" (mismo `Subject` que el WO, `Status='None'`, sin horario).
Tras el insert del WO: `SELECT Id FROM ServiceAppointment WHERE ParentRecordId IN (:woIds)
AND Status='None'` → borrarla. No dejarla en el escenario final.

---

## AssignedResource (2 — uno por ServiceAppointment)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| ServiceAppointmentId | lookup | T | |
| ServiceResourceId | lookup | T | un `ServiceResource` con `ResourceType='T'` del territorio (via `ServiceTerritoryMember`) |

⚠ **Gotcha (importado de FSL)**: insertar la SA puede disparar una automatizacion que
auto-asigna `ServiceResource` **adicionales** (mas de 1 `AssignedResource` por SA).
Verificar (`SELECT Id, ServiceResource.Name FROM AssignedResource WHERE
ServiceAppointmentId IN (...)`) y borrar los que no sean el tecnico elegido — dejar 1 por
SA.

⚠ **Gotcha (confirmado en corrida real)**: **borrar el `AssignedResource` desprograma la
`ServiceAppointment`** — el org le vacia `SchedStartTime`/`SchedEndTime`/`Actual*` y la
pasa a `Status='None'`. Para **cambiar de tecnico**: (1) volver a setear los tiempos + el
`Status` de la SA en un `update`, (2) recien ahi insertar el nuevo `AssignedResource` (si
no, el insert falla con "Falta de hora de programacion de cita de servicio"). Idealmente,
si el objeto lo permite, **actualizar `AssignedResource.ServiceResourceId`** en vez de
delete + insert.

---

## Actividades (Task / Event)

- **Opp A**: 6 (`WhatId` = la Opp) — test drive, follow-up, negociacion, firma, entrega.
- **Lead**: 4 (`WhoId` = el Lead) — consulta web, llamada, agenda de visita.
- **Account**: 3 (`WhatId` = el Person Account) — onboarding, encuesta de satisfaccion.
- **Vehicle nuevo**: 4 Task + 2 Event (`WhatId` = el Vehicle) — ver seccion "Vehicle — actividades".
- **WorkOrder (cada uno)**: >=4 (`WhatId` = el WO) — agenda de la visita, llamada de
  confirmacion, notas del tecnico, cierre / control de calidad. Variar el `Type`.

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Subject | simple | T | coherente con la etapa |
| WhoId / WhatId | lookup | N | segun el destino |
| ActivityDate (Task) / StartDateTime+EndDateTime (Event) | — | T | fechas escalonadas |
| Type | picklist | N | usar los valores reales del describe (no asumir "Call"/"Meeting"/"Email") |
| Status (Task) | picklist | T | |

---

## Files (3 — ContentVersion + ContentDocumentLink)

| Destino | Titulo | Tipo |
|---|---|---|
| Opp A | "Buyer's Order — <modelo>" | `.txt` |
| WorkOrder de mantenimiento | "Reporte de servicio — <modelo>" | `.txt` |
| WorkOrder de reparacion (bateria) | "Informe de reparacion en garantia — <modelo>" | `.txt` |

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| ContentVersion.Title | simple | N | segun la tabla |
| ContentVersion.PathOnClient | simple | T | `.txt` |
| ContentVersion.VersionData | simple | T | texto plano base64, coherente con el titulo |
| ContentDocumentLink.LinkedEntityId | lookup | T | Opp A o el WorkOrder correspondiente |
| ContentDocumentLink.ShareType | picklist | N | `V` |

---

## Ficha 360 de la cuenta (Fase 5 paso 18 — desde 1.3.0)

Validado de punta a punta el 2026-10-01 sobre el Person Account de la corrida Renault/Lepic
en `automotive2026`. Todo con `Database.insert/update(list, false)`; los cambios de estado
van en **updates separados** despues del insert.

### Contactos relacionados — Person Account del familiar + Contact del dealer + AccountContactRelation

| Objeto / Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Account (familiar) | — | N | RT Consumer (Person Account), misma direccion (`PersonMailing*` + `PersonMailingCountryCode`), `Salutation` coherente con el genero, `Auto_IDO_Customer_Status__c`, `Description` (quien es y como usa el auto) |
| Contact (staff) x3 | — | N | `AccountId` = **dealer**; `Title`/`Department`/`Email`/`Phone`: asesor comercial (Ventas), asesor de servicio (Postventa), F&I (Financiacion) |
| AccountContactRelation.AccountId | lookup | T | el Person Account del comprador |
| AccountContactRelation.ContactId | lookup | T | el PersonContact del familiar o el Contact del staff |
| AccountContactRelation.Roles | multipicklist | N | valores Auto: familiar `Occasional Driver`/`Primary Driver`; staff `Sales Rep`, `Service Manager`, `F&I Manager` |
| AccountContactRelation.IsActive / StartDate | — | N | `true` / fecha en que empezo la relacion |

### Order + OrderItem (4 pedidos)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| AccountId / EffectiveDate / Status | — | T | insertar **`Status='Draft'`**; despues `update` a `Activated` y en otro `update` a `Delivered` |
| Pricebook2Id | lookup | T (para items) | el estandar |
| Name / Description / OrderReferenceNumber | simple | N | "Pedido 0 km - <modelo> <color>", referencia tipo "LEP-0KM-2026-1182" |
| OpportunityId / QuoteId / ContractId | lookup | N | el 0 km → Opp ganada + Quote + Contract de compraventa (`ContractId` se puede setear con el pedido ya entregado) |
| BillToContactId / ShipToContactId / CustomerAuthorizedById | lookup | N | PersonContact del comprador |
| Billing* / Shipping* + `*CountryCode` | simple | N | casa del comprador / retiro en el dealer |
| OrderItem.PricebookEntryId / Quantity / UnitPrice | — | T | solo `PricebookEntryId` |

Set: 0 km (`Delivered`), accesorios instalados en la entrega (`Delivered`, alguno a precio 0
"bonificado"), repuestos del service (`Delivered`), pack de accesorios pendiente (`Draft`,
mismas lineas que la Opp de accesorios).

### Contract (3)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| AccountId | lookup | T | |
| StartDate / ContractTerm | — | N | `ContractTerm` en meses; `EndDate` se calcula solo |
| Status | picklist | N | insertar **`Draft`** y luego `update` a `Activated` / `Negotiating`. Insertar en `Negotiating` da `INVALID_STATUS` |
| Name | — | — | **no existe en el org de referencia** (error de compilacion) — el titulo va al inicio de `Description` |
| Description / SpecialTerms | simple | N | objeto del contrato + condiciones |
| CustomerSignedId / CustomerSignedDate / CustomerSignedTitle / CompanySignedId / CompanySignedDate | — | N | solo en los activos |
| OwnerExpirationNotice | picklist | N | p. ej. `30` |
| Billing* + `BillingCountryCode` | simple | N | |

Set: compraventa (1 mes, `Activated`), financiacion prendaria (24 meses, `Activated`),
garantia extendida (empieza al vencer la de fabrica, `Negotiating`).

### Case (3-4)

| Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| RecordTypeId | lookup | N | RT de servicio (`SDO_Service_Case` en el org de referencia) |
| AccountId / ContactId / AssetId | lookup | N | comprador / PersonContact / Asset nuevo |
| Subject / Description / Status / Priority / Origin / Type / Reason | — | N | valores del describe |

Despues: `update WorkOrder.CaseId` (reparacion → caso de garantia `Working`;
mantenimiento → incidente resuelto en el service `Closed`).

### ServiceContract + ContractLineItem + Entitlement

| Objeto / Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| ServiceContract.Name | simple | T | "<Servicio> - <modelo> <patente>" |
| ServiceContract.AccountId / ContactId / Pricebook2Id | lookup | N (Pricebook T para lineas) | |
| ServiceContract.StartDate / EndDate / Term | — | N | |
| ServiceContract.ApprovalStatus | picklist | N | `update` a `Activated` despues de las lineas; el `Status` (Active/Inactive) es calculado por fechas |
| ServiceContract.Description / SpecialTerms / Billing* | simple | N | |
| ContractLineItem.ServiceContractId / PricebookEntryId / Quantity / UnitPrice | — | T | crear Product2 + PBE de servicio si faltan (precio 0 lo incluido) |
| ContractLineItem.AssetId / StartDate / EndDate / Description | — | N | Asset nuevo |
| Entitlement.Name / AccountId | — | T | |
| Entitlement.Type | picklist | N | solo `Phone Support` / `Web Support` en el org de referencia |
| Entitlement.AssetId / ServiceContractId / StartDate / EndDate | — | N | |

Despues: `update Vehicle.ActiveServiceContractCount` = contratos activos.

### Claim + ClaimItem + ClaimParticipant (reclamaciones de garantia)

| Objeto / Campo | Rol | Oblig. | Nota |
|---|---|---|---|
| Claim.Name | simple | T | "Garantia - <pieza> - <modelo> <patente>" |
| Claim.AccountId / AutoIDO_Dealer_or_IRC__c | lookup | N | comprador / dealer (asi aparece en las dos related lists) |
| Claim.UsageType | picklist | N | `Automotive` |
| Claim.ClaimType + ClaimTypeCode | picklist | N | `Warranty Claim`+`WarrantyClaim` · `Pre Warranty Authorization`+`PreWarrantyAuthorization` · `Supplier Recovery Claim`+`SupplierRecoveryClaim` |
| Claim.Status + StatusCode | picklist | N | p. ej. `Approved`+`Approved`, `Closed`+`Approved`, `Submitted`+`Submitted` |
| Claim.CaseId / SourceId / ProductId / RelatedClaimId | lookup | N | caso / **WorkOrder** / repuesto / (recupero → la de garantia, insertarla despues) |
| Claim.EstimatedAmount / ApprovedAmount / ActualAmount | currency | N | repuesto + mano de obra |
| Claim.InitiationDate / AssessmentDate / FinalizedDate / LossDate / ClaimLossDate / VisitDate | — | N | coherentes con el service y el turno |
| Claim.ClaimReason / Summary / Severity / LossType / IsDrivable / FnolChannel / FinancialAuthorityStatus | — | N | |
| Claim.RepairShop / RepairShopLocation / IncidentSite* + `IncidentSiteCountryCode` | — | N | |
| Claim.SourceSystem / SourceSystemIdentifier | simple | N | p. ej. portal de garantias de la marca, "RA-GAR-2026-118734" |
| ClaimItem.ClaimId / Name | — | T | |
| ClaimItem.Category / AssetId / VehicleId / ProductId / AssetUsageValue / Description | — | N | `Claim Asset`; `AssetUsageValue` = km |
| ClaimParticipant.ClaimId / Roles | — | T | `Claimant` (comprador) + `Claim Representative` (asesor de servicio del dealer) |
| ClaimParticipant.ParticipantAccountId / ParticipantContactId | lookup | N | |
