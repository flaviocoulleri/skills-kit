# Data model Auto IDO + Field Service — descubierto en el org de referencia

Descubierto el 2026-09-01 contra el org **`automotive2026`**
(`instanceUrl = https://pr1785518587286.my.salesforce.com`, marca ficticia
**"Electra Motors"**, autos electricos, red de concesionarias "X's Electra of City",
Field Service ya configurado).

> Esto es un **punto de partida**, no un sustituto del `describe`. Los Ids son
> especificos de este org — en cualquier otro org hay que re-resolverlos por SOQL. Los
> API names estandar (sin `__c`) son estables; los `__c` pueden variar.

---

## Record types

| Objeto | Label | DeveloperName | Nota |
|---|---|---|---|
| Lead | AutoIDO - Lead | `AutoIDO_Automotive_Lead` | tambien existe `AutoIDO_Lead_Trade_In` |
| Opportunity | Automotive Opportunity | `AutoIDO_Automotive_Opportunity` | |
| Account | Auto IDO - Consumer | `Auto_IDO_Consumer` | **Person Account** (`IsPersonAccount=true`) — el comprador |
| Account | Auto IDO - Household | `Auto_IDO_Household` | NO es person (`IsPersonAccount=false`) — agrupador |
| Account | Auto IDO - Dealer | `Auto_IDO_Dealer` | la concesionaria |
| Asset / Vehicle / WorkOrder / ServiceAppointment | — | `Master` | sin record types propios |

Person Accounts esta habilitado en el org. Confirmar el RT person consultando:
`SELECT Id, IsPersonAccount FROM Account WHERE RecordType.DeveloperName='Auto_IDO_Consumer' LIMIT 1`.

---

## Campos obligatorios reales por objeto (`createable=true, nillable=false, sin default`)

| Objeto | Obligatorios tecnicos |
|---|---|
| **Lead** | `LastName` (el describe de este org **no** marca `Company` como obligatorio para el RT Automotive — igual conviene setearlo) |
| **Opportunity** | `Name`, `StageName`, `CloseDate` |
| **Account** | ninguno (para Person Account: setear `RecordTypeId` person + `LastName`) |
| **Contact** | `LastName` (pero el "Contact" del escenario es el **PersonContact** del Person Account, no se crea directo) |
| **Asset** | `Name` |
| **Vehicle** | `Name`, `AssetId` (→ Asset), `VehicleDefinitionId` (→ VehicleDefinition), `VehicleIdentificationNumber` |
| **VehicleDefinition** | `Name`, **`ProductId`** (→ Product2 — obligatorio; crear un Product2 de vehiculo por cada VehicleDefinition nueva) |
| **AssetMilestone** | `Name`, `AssetId` (→ Asset), `UsageType` (`Automotive`), `MilestoneType`, `MilestoneDate`, `Stage` |
| **CampaignMember** | `CampaignId` (→ Campaign) — mas `LeadId`/`ContactId` segun el destino |
| **Quote** | `Name`, `OpportunityId` |
| **QuoteLineItem** | `QuoteId`, `PricebookEntryId`, `Quantity`, `Product2Id` |
| **WorkOrder** | ninguno estricto (`Subject`/`Status` tienen default) — pero setear `Pricebook2Id` en la creacion o falla el insert de `WorkOrderLineItem` |
| **WorkOrderLineItem** | `WorkOrderId`, `PricebookEntryId`, `Quantity`, `UnitPrice` (NO setear `Product2Id` directo) |
| **WorkPlan** | `Name` (+ `WorkOrderId`/`ParentRecordId` de negocio) · **WorkStep**: `Name`, `WorkPlanId` · **WorkPlanTemplate**: `Name` · **WorkStepTemplate**: `Name` · **WorkPlanTemplateEntry**: `WorkPlanTemplateId`, `WorkStepTemplateId`, `ExecutionOrder` |
| **ServiceAppointment** | `EarliestStartTime`, `DueDate` |
| **AssignedResource** | `ServiceAppointmentId`, `ServiceResourceId` |
| **AssetWarranty** | `AssetId`, `StartDate` |

---

## Picklists clave (valores reales en este org)

- `Lead.Status`: New | Working | Qualified | Converted | Unqualified | ... (usar **Qualified**)
- `Lead.LeadSource` / `Opportunity.LeadSource` / `Account.PersonLeadSource`: Cold Call | Community | Data.com | Inbound Call | Marketing Event | Partner | Referral | Salesforce IoT | Social Media | **Website**
- `Opportunity.StageName` (re-chequeado 2026-09-30, **ahora traducido**): Calificación | Descubrimiento | Propuesta/Cotización | Negociación | **Closed Won** | Closed Lost — antes era Qualification/Discovery/Proposal/Quote/Negotiation; siempre leer el describe
- `Opportunity.Type`: New Business | Add-On Business | Services
- `Account.Auto_IDO_Customer_Status__c`: Prospect | **Customer** | Active Ownership | Renewal or Upgrade | Dormant or Lost Customer
- `Asset.Status`: Deinstalled | **Installed** | Manufactured | Obsolete | **Purchased** | **Registered** | Shipped
- `Vehicle.Status`: Manufactured | Distributed | **Sold** | **Registered** | **Operated/Maintained** | Resold | Recycled
- `Vehicle.ConditionType`: **Old** | **New** | Scrap
- `WorkOrder.Status`: **New** | **Scheduled** | Assigned | On Route | In Progress | **Completed** | Closed
- `WorkOrder.Priority`: Critical | High | Medium | Low
- `WorkOrderLineItem.Status`: confirmar en el describe (~ `New` | `In Progress` | `Completed` | `Cannot Complete` | `Closed`)
- `WorkStep.Status`: **New** | In Progress | Paused | **Completed** | Not Applicable
- `ServiceAppointment.Status`: None | **Scheduled** | Dispatched | Travel | In Progress | **Completed** | Canceled | Cannot Complete | Approaching
- `Vehicle.OdometerStatus`: New | Normal | Altered | Replaced | ...
- `AssetMilestone.MilestoneType`: Order Received | Manufactured | Delivered | Sold | Extended Warranty | Customer Delivery | 3 Months Service | 6 Months Service | 1 Year Service | 3 Year Service | 5 Year Service | Critical Recall
- `AssetMilestone.Stage`: **Active** | **Tentative** | Expired  ·  `AssetMilestone.UsageType`: **Automotive**  ·  `AssetMilestone.Description` **max 80 chars**
- `Quote.Status`: Draft | Needs Review | In Review | Approved | Rejected | Presented | **Accepted** | Denied
- `Task.Type`: Call | Email | Meeting | Prep | Other   ·   `Task.Status`: Not Started | In Progress | **Completed** | On Hold   ·   `Task.Priority`: High | Normal
- `ProductRelatedMaterial`: `ComponentRelationship` (Primary|Compatible), `SourcingType` (OEM|OEM_Approved|Aftermarket|Generic), `RelationshipType` (Manufacturing|Service), `ComponentLifecycleStatus` (Active|Preferred|Deprecated|Superseded|Obsolete)

---

## Lookups utiles para el encadenado

- `Vehicle.AssetId` → Asset (obligatorio) · `Vehicle.VehicleDefinitionId` → VehicleDefinition (obligatorio) · `Vehicle.CurrentOwnerId` → Account
- `Asset.AccountId` / `Asset.ContactId` / `Asset.Product2Id`
- `WorkOrder`: `AccountId`, `ContactId`, `AssetId`, `WorkTypeId`, `ServiceTerritoryId`, `Pricebook2Id`, `AssetWarrantyId`, `Opportunity__c` (→ Opportunity), `Order__c`
- `Opportunity`: `AccountId`, `ContactId`, `Pricebook2Id`, `SDO_SFS_Work_Order__c` (→ WorkOrder), `SDO_Service_Case__c` (→ Case)
- `ServiceAppointment`: `ParentRecordId` (polimorfico — incluye **WorkOrder**), `ServiceTerritoryId`, `ContactId`, `WorkTypeId`; campos de agenda `SchedStartTime`/`SchedEndTime`, `ActualStartTime`/`ActualEndTime`, `ArrivalWindowStartTime`/`ArrivalWindowEndTime`
- `AssignedResource`: `ServiceAppointmentId`, `ServiceResourceId`
- `AssetWarranty`: `AssetId`, `WarrantyTermId`, `Pricebook2Id`

---

## Anclajes concretos en el org de referencia `automotive2026`

Re-resolver por SOQL en cualquier otro org — estos Ids **no** son portables.

| Recurso | Nombre | Id |
|---|---|---|
| Dealer sugerido | Gauntlett's Electra of San Francisco | `001bm00002RDOdVAAX` |
| ServiceTerritory | \*San Francisco (activo, OH "Field Availability San Francisco") | `0Hhbm000001BVkgCAG` |
| ServiceResource (tecnico) | Jane Austin | `0Hnbm000000M0pPCAS` |
| ServiceResource (tecnico) | Alan Reed | `0Hnbm000000M0pVCAS` |
| ServiceResource (tecnico) | Harry Long | `0Hnbm000000M0pSCAS` |
| ServiceResource (tecnico) | Alexander Raneri / Gloria Barnes / Louise Martin / Matthew Parker / Ralph Clark | `0Hnbm000000M0pQCAS` / `...M0pTCAS` / `...M0pWCAS` / `...M0pNCAS` / `...M0pUCAS` |
| WorkType | Maintenance (60 min) | `08qbm000000ElyLAAS` |
| WorkType | Battery Replacement (60 min) | `08qbm000000ElyMAAS` |
| WorkType | Dealer Visit and Test Drive (1 h) — **test drives** | `08qbm000000ElyyAAC` |
| Pricebook2 estandar | Standard Price Book | `01sbm00000Hp7rNAAR` |
| Campaign (para Campaign History del Lead) | Web-to-Lead Campaign (Type "Web Marketing", Completed) | `701bm00002RDOrYAAX` |
| ProductRelationshipType (para ProductRelatedComponent) | **Bundle to Bundle Component Relationship** (Bundle / BundleComponent) — el que funciona | `0yobm000000cJT4AAM` |
| ProductRelationshipType (NO usar para PRC) | Accessories Bundle (AddOn / AddOnComponent) — falla con padre Bundle | `0yobm000000cJT6AAM` |
| UnitOfMeasure | Kilometers (`km`, creado en la corrida BYD) | `0hEbm000000YFB7EAO` |
| Case RT de servicio | SDO_Service_Case | `012bm00000BFpK1AAL` |
| VehicleDefinition | 2026 Electra Megavolt GT | `1Pqbm0000005zmMCAQ` |
| VehicleDefinition | 2025 Electra Reactive Elite | `1Pqbm0000005zmSCAQ` |
| VehicleDefinition | 2021 Electra Beam Premium (para trade-in) | `1Pqbm0000005zmhCAA` |
| Running user | Flavio Nicolas Coulleri | `005bm00000TfP6dAAF` |

> El org tiene **213** ServiceTerritory activos (todos de EE.UU.). Si el escenario es de
> otro pais, el dealer/comprador/vehiculos se tematizan igual pero los WO/SA se despachan
> sobre `*San Francisco` (u otro territorio activo) — Field Service **no se crea**, y hay
> que avisarlo en el reporte.

Query para los tecnicos de un territorio:
`SELECT ServiceResourceId, ServiceResource.Name FROM ServiceTerritoryMember WHERE ServiceTerritory.Name='<territorio>' AND ServiceResource.ResourceType='T'`

---

## Gotchas verificados (corrida BYD / Guatemala)

- **State/Country picklists activados**: los campos de direccion de **texto**
  (`BillingState`, `PersonMailingState/Country`, `Lead.State/Country`,
  `WorkOrder.State/Country`, ...) fallan con `FIELD_INTEGRITY_EXCEPTION`. Usar
  `*CountryCode` con ISO (`GT`, `MX`, ...) y **omitir el State** si el pais no tiene
  subdivisiones en el picklist (Guatemala no las tiene). `BillingCountryCode` incluye `GT`.
- **`Vehicle` — campos read-only por API**: `MakeName`, `ModelName`, `ModelYear`,
  `TrimLevel` → `INVALID_FIELD_FOR_INSERT_UPDATE` (los llena la ingesta de datos de
  Automotive). `RegistrationRegionCode` y `OdometerState` son picklists sin valores
  activos. Todos los demas (incluidos `ActiveWarrantyCount` y hermanos, enteros) SI son
  escribibles. El odometro es `LastOdometerReading` (double).
- **`Vehicle.OdometerReadingUomId`** necesita un `UnitOfMeasure`; el org trae "Miles" pero
  **no "Kilometers"** → crearlo (`Type='Custom'`, `UnitCode='km'`).
- **`VehicleDefinition.ProductId`** obligatorio → crear `Product2` de vehiculo primero.
- **"Compatible Parts & Accessories" (`ProductRelatedComponent`)**: el insert exige
  `ParentProductId` con `Product2.Type='Bundle'`; `Product2.Type` es **inmutable** y
  `VehicleDefinition.ProductId` tambien → solo se puede poblar si el `Product2` del modelo
  se creo como bundle desde el origen. Si no, se omite y se reporta como limitacion.
- **"Installed Parts & Accessories" (`ProductRelatedMaterial`)** y **"Test Drive
  Appointments"**: se descubren mirando las related lists del Lightning page del Vehicle
  (`sf api request rest "/services/data/vXX.0/sobjects/Vehicle/describe/layouts/"`). Las
  test-drive SA se cuelgan del **Asset** del vehiculo (`ParentRecordId`), no del Vehicle.
- **`ProductRelationshipType`**: crear uno con roles `AddOn`/`AddOnComponent` tira
  `DUPLICATE_VALUE` (ya existe "Accessories Bundle") — reusar.
- **Apex anonimo = 1 transaccion**: una excepcion no capturada hace rollback total.
  Pre-check con SOQL para `PricebookEntry`, `CampaignMember`, `ProductRelationshipType`,
  `UnitOfMeasure`, `WorkPlanTemplate`.

### Work Order completo (acoplado de `pc-crm-salesforce-demos-field-service`)

- **`WorkOrder.Pricebook2Id`**: setearlo **en la creacion del WO**. Si el WO no tiene
  Pricebook, insertar `WorkOrderLineItem` falla con `FIELD_INTEGRITY_EXCEPTION` (misma
  logica que `Opportunity.Pricebook2Id`).
- **`WorkOrderLineItem`**: insertar **solo con `PricebookEntryId`** (+ Quantity/UnitPrice).
  Setear `Product2Id` directo tira `FIELD_INTEGRITY_EXCEPTION` — se autocompleta de la PBE.
- **`WorkOrderLineItem` auto-creado**: al insertar el WO aparece 1 linea con la `PricebookEntryId` del **vehiculo** (heredada del Asset) y `Quantity=null` — borrarla filtrando `Quantity = null` (filtrar por `PricebookEntryId = null` no la encuentra). Confirmado 2026-09-30.
- **ServiceAppointment "fantasma"**: al insertar el `WorkOrder`, el org auto-crea una SA
  extra (`Status='None'`, sin horario, mismo `Subject` que el WO). Borrarla despues del
  insert (`WHERE ParentRecordId IN (:woIds) AND Status='None'`).
- **`AssignedResource` auto-asignados**: insertar la SA puede auto-asignar
  `ServiceResource` adicionales del territorio. Verificar y dejar 1 por SA (el elegido).
- **Borrar un `AssignedResource` desprograma la `ServiceAppointment`**: el org le vacia
  `SchedStartTime`/`SchedEndTime`/`Actual*` y la pasa a `Status='None'`. Para cambiar de
  tecnico: `update` de la SA restaurando tiempos + `Status`, y **despues** insertar el
  nuevo `AssignedResource` (si no: "Falta de hora de programacion de cita de servicio").
- **Genero consistente**: los `Salutation`/nombres del comprador y los `ServiceResource`
  (tecnicos) asignados deben respetar el genero pedido por el usuario. Tecnicos del
  territorio `*San Francisco`: hombres → Alan Reed, Harry Long, Alexander Raneri, Matthew
  Parker, Ralph Clark; mujeres → Jane Austin, Gloria Barnes, Louise Martin.
- **Dynamic Work Plans**: `WorkPlan`/`WorkPlanTemplate`/`WorkPlanTemplateEntry`/`WorkStep`/
  `WorkStepTemplate` — si el describe falla (`INVALID_TYPE`), el feature no esta
  habilitado → seguir sin Work Plan (no bloquea). `WorkPlanTemplate.Name` / `WorkPlan.Name`
  **sin sufijo de sitio/cuenta**. `WorkStep` **no tiene `WorkStepTemplateId`** (no lo setees).
- **`WorkPlan` auto-generado**: si el `WorkType` del WorkOrder tiene un `WorkPlanTemplate`
  asociado, el org **crea el `WorkPlan` + sus `WorkStep` solo** al insertar el WorkOrder
  (confirmado: el WorkType "Battery Replacement" trae "Work Plan For Battery Replacement").
  Antes de crear un WorkPlan: `SELECT Id FROM WorkPlan WHERE WorkOrderId = :woId` — si ya
  hay uno, **reusarlo** (a lo sumo actualizar sus `WorkStep.Status`), nunca crear otro.
- **`WorkPlan` no tiene `Status` ni `IsActive`** — el estado del checklist esta en cada
  `WorkStep.Status` (`New`|`In Progress`|`Paused`|`Completed`|`Not Applicable`). La related
  list "Work Plans" del `WorkOrder` filtra por **`WorkOrderId`** (no `ParentRecordId`), asi
  que setear ambos. `WorkStep` no tiene `WorkStepTemplateId`.
- **Estado coherente WO ↔ hijos**: al crear o al cambiar el `Status` del WorkOrder,
  propagarlo. `Completed` → `WorkStep`/`WorkOrderLineItem` `Completed`, `ServiceAppointment`
  `Completed` con `ActualStartTime`/`ActualEndTime`. `In Progress` → primeros `WorkStep`
  `In Progress`, resto `New`; `ServiceAppointment` `In Progress` con `ActualStartTime`
  seteado y **`ActualEndTime` vacio**; `WorkOrderLineItem` `In Progress`. `Scheduled`/`New`
  → todo `New`/`Scheduled`, sin `Actual*`.

---

## Marca distinta de "Electra Motors"

Si el usuario pide una marca real (Toyota, BMW, ...), el catalogo `VehicleDefinition`
del org (todo "Electra") no va a tener match. En ese caso el skill **crea** las
`VehicleDefinition` de la marca/modelos pedidos (es data del escenario, no metadata
compartida) y, si no hay un dealer razonable, crea un Account `Auto_IDO_Dealer`
branded. La infra de Field Service (territorio, tecnicos, WorkTypes, pricebook)
**siempre se reutiliza** — nunca se crea.

---

## Ficha 360 de la cuenta (picklists reales, 2026-10-01)

Related lists del layout del RT `Auto_IDO_Consumer` (via
`/sobjects/Account/describe/layouts/<rtId>`): Reclamaciones (`Claim.AccountId`), Claims
(`Claim.AutoIDO_Dealer_or_IRC__c`), Contratos de servicio, Ordenes de trabajo, Pedidos,
Asignaciones (`Entitlement`), Casos, Contratos, Quotes (CPQ `SBQQ__Quote__c`), Vehiculos
(`Vehicle.CurrentOwnerId`), Contactos relacionados / Cuentas relacionadas
(`AccountContactRelation`), Accounts (`Auto_IDO_Household_Account__c`).

- `AccountContactRelation.Roles`: Business User | Decision Maker | Economic Buyer | ... | Sales Manager | **Service Manager** | **Sales Rep** | Service Technician | **F&I Manager** | Owner | **Primary Driver** | **Occasional Driver** | Car Enthusiast | Billing & Payments
- `Order.Status`: **Draft** → **Activated** → Shipped | **Delivered** (insert en Draft, avanzar por update). `Order.Type` sin valores
- `Contract.Status`: In Approval Process | **Activated** | **Draft** | Rejected | **Negotiating** | Awaiting Signature | Signed | ... — insert solo en Draft (Negotiating al insertar = `INVALID_STATUS`). **`Contract` no tiene `Name`**
- `Case.Status`: New | Reply Received | **Working** | **Waiting on Customer** | Escalated | **Closed** · `Origin`: Chat | Email | Mobile Device | Phone | Website | ... · `Type`: Product Support | Account Support | General · `Reason`: New problem | Existing problem | Instructions not clear | ...
- `ServiceContract.ApprovalStatus`: Draft | In Approval Process | **Activated** · `ContractLineItem` obligatorios: ServiceContractId, PricebookEntryId, Quantity, UnitPrice
- `Entitlement.Type`: **Phone Support | Web Support** (no hay "Warranty")
- `Claim` (sin record types): `ClaimType` Warranty Claim | Pre Warranty Authorization | Supplier Recovery Claim (+ los de seguros: Home/Auto/Life...) · `ClaimTypeCode` WarrantyClaim | PreWarrantyAuthorization | SupplierRecoveryClaim · `UsageType` Automotive | Manufacturing · `Status` Draft | Submitted | Approved | Rejected | Closed | ... · `StatusCode` Draft | Submitted | Approved | Rejected · `Severity` High | Medium | Low · `LossType` Repairs | Replacement | ... · `FnolChannel` Web | Phone | Mobile | Chatbot · `FinancialAuthorityStatus` Pending Authority | Authority Approved | Authority Denied · `SourceId` → BusinessMilestone, PersonLifeEvent, ProductServiceCampaignItem, **WorkOrder**
- `ClaimItem.Category`: Involved Injury | Damaged Property | Parent Asset | **Claim Asset** (tiene `AssetId`, `VehicleId`, `ProductId`, `AssetUsageValue`) · `ClaimParticipant.Roles` (multipicklist): **Claimant** | **Claim Representative** | Claim Adjuster | Claim Payer | ...

## Org sin Marketing ni base de PDF (para Fase 9)

- `automotive2026` **no** tiene Marketing Cloud Next (ningun CMS space tipo marketing,
  sin acciones `sendEmailMessage`/`sendWhatsAppMessage`) ni Data Cloud (0
  `DataLakeObjectInstance`). Las campanas de la demo se arman en `demos2026`.
- Tampoco tiene la base del patron de PDF de cotizacion; desde 2026-10-01 tiene
  `QuotePdfResultDTO`, `QuotePdfDAO` (recortada, sin metodo de costeo) y el set `*Lepic`.

## Piezas 1.5.0 (picklists y obligatorios reales, 2026-10-23)

- `Appraisal` (obligatorios `ReferenceRecordId` → Account/Case/FinancialAccount/Lead/**Opportunity**, `PurposeType`, `UsageType` Automotive | Lending). `PurposeType`, `Status`, y en `AppraisalItem` `MakeName`/`ModelName`/`ModelYear`/`Trim`/`ExteriorColor`/`ConditionType`/`OwnershipType` y `AppraisalAdjustment.Type` son picklists **sin valores** y no restringidos: aceptan texto libre (la org no tiene tasaciones previas). `AppraisalItem` obligatorios: `AppraisalId`, `Type` (Vehicle | Asset | PartyFinancialAsset), `ConditionType`, `Usage`. `AppraisalAdjustment.Status`: InReview | Approved | Rejected.
- `FinancialAccount.Type`: … **Automotive Loan | Automotive Lease** · `Status` Active | Closed | Delinquent | On Hold · `InterestType` Fixed | Variable · obligatorios `Name`, `FinancialAccountNumber`, `Type`. Sin lookup a Vehicle/Asset (la org de referencia vincula por `ProductId` = Product2 del modelo). Las 98 transacciones existentes no tienen `Type`.
- `FinancialAccountParty.Role`: Owner | Beneficiary | Leasee | Driver · `FinancialAccountBalance.Type`: Total Balance | Principal Balance | Lease Balance | … · `FinancialAccountTransaction.DebitCreditIndicator` Credit | Debit, `Status` Pending | Booked · `FinancialAccountMilestone` (obligatorios `UsageType` Automotive, `MilestoneDate`, `MilestoneType` Title Transferred | Beneficiary Added | Payment Deferred | Marked Delinquent | Debt Charged Off | Asset Repossessed, `Stage` Active | Tentative | Expired).
- `ProductServiceCampaign` (obligatorios `ProductServiceCampaignName`, `StartDate`, `Type` Modification | **Recall** | Service | Upgrade) · `Priority` Low…Critical · `Status` New | In Progress | On Hold | Completed | Closed | Cannot Complete | Canceled. `ProductServiceCampaignItem` con `VehicleId`/`AssetId`. `WorkOrder` y `WorkOrderLineItem` tienen `ProductServiceCampaignItemId` (en WOLI `ProductServiceCampaignId` no es createable). La org trae 4 campanas genericas de FSL (End of Life, Product Upgrade, Product Recall, Proactive Service).
- `RecordAlert` (obligatorios `WhatId`, `EffectiveDate`, `ValidUntilDate`) · `Severity` Error | Warning | Info · `RecordAlertCategory` **no es createable**: reusar el `RecordAlertCategoryId` de alertas existentes ("Tire Pressure Imbalance", "Past Due Account", "New Website Activity"). Custom `AutoIDO_Alert_Age__c`.
- `VehicleTelematicsActnblEvnt` / `AssetTelematicsActnblEvnt`: eventos de plataforma (no queryables). No sirven como dato de demo.
- `PartyRelationshipGroup` (obligatorios `Name`, `AccountId`) · `Type` Group | Household · `Subtype` Nuclear Household | Extension Household | Three Person Household · `Category` Staying under same roof | Meals together · campos `Lifetime*`. Account RT `Auto_IDO_Household` (los hogares existentes, p. ej. "Morris Household", usan ACR con `Roles`).
- `CodeSet.CodeSetType`: … **Product Fault Code** | Product Labor Code | Product Expense Code (la org trae 5 codigos de Electra `FLT-*`). `ProductFaultCode` (obligatorio `FaultCodeId`).
- `WarrantyTerm` (obligatorios `WarrantyTermName`, `WarrantyType` Repair | Standard | Supplier, `WarrantyDuration`, `WarrantyUnitOfTime` Days | Weeks | Months | Years, `EffectiveStartDate` Install Date | Manufacture Date | Purchase Date) · `ExchangeType` Advance Exchange | Loaner | Return Exchange · `ProductWarrantyTerm` (`WarrantyTermId`, `CoveredProductId`) · `WarrantyTermCoverage` (`ProductPartId`, `CoveredCodeId` → CodeSet, `IsExcluded`). `AssetWarranty.WarrantyTermId`.
- `Fleet.Type`: Employee | Material | Executive | Commercial · `FleetAsset` (obligatorios `FleetId`, `AssetId`, `EffectiveStartDate`, `Status` Registered | Active | Assigned | Under Maintenance | Out of Service | Inactive) · `FleetParticipant` (`ParticipantId` → Account/Contact/User, `ParticipantRole` Driver | Maintenance Associate | Manager | Operations Manager, `Status` Active | Inactive | Resigned).
- Objetos que **no** existen en `automotive2026`: ActionableEventOrchestration, FleetVehicle, VehicleRegistration, DriverQualification, PartnerPerformanceMeasure, Repossession, TelemetryDefinition.
