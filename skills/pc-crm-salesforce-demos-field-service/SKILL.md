---
name: pc-crm-salesforce-demos-field-service
metadata:
  version: 1.3.0
  last_modified: 2026-08-20
description: >
  Crea un escenario de demo de Salesforce Field Service (FSL) — Case, Work
  Order con line items, Service Appointments con técnico asignado, un Work
  Plan de checklist técnico y evidencia de servicio, sobre Asset instalado y
  Contacto de sitio — para una reunión comercial o POC de Field Service. Se
  acopla con pc-crm-salesforce-demo-sales:
  reusa la Account que esa skill ya creó (a partir de su bloque "Contexto
  reutilizable" de cierre) en vez de crear una Account nueva; si no hay una
  corrida de Sales previa, cae al flujo directo de pedir el link de la cuenta
  cliente y notas del analista para inferir la temática. Activar con "arma una
  demo de Field Service", "escenario de FSL para la reunión con...", "crea un
  Work Order de ejemplo", "pobláme el org con data de Field Service", "mostrar
  Service Appointments con técnico asignado", o pedidos de Case/Work
  Order/Service Appointments realistas para un cliente. Resuelve objetos y
  campos contra el schema real, nunca los inventa — reutiliza Service
  Territory, Service Resource y Work Type existentes, sin crearlos. Si Field
  Service no está habilitado, avisa antes de escribir. Entrega links de
  Account, Case, Work Order, Work Plan y Service Appointment. Español e
  inglés.
---

<!-- Changelog
1.4.0 (2026-10-23): Nueva **Fase 5b — Gantt-ready**: el escenario se arma para que el Gantt del Dispatcher Console luzca lleno y con historia (investigado en Help/Trailhead y release notes Summer '26/Winter '27). Sumado: 3-5 Service Appointments de contexto sobre el mismo técnico/territorio, `ResourceAbsence`, una SA de emergencia sin asignar, `FSL__Time_Dependency__c` entre SA programadas, `ResourcePreference` (Preferred) y `SkillRequirement` en el Work Order, y chequeo de políticas `Customer First`/`In-day`. Diagnóstico de `Settings:FieldService`: `optimizationServiceAccess` e `isLocationHistoryEnabled` se activan si están apagados (seguro/reversible, ya activados en demos2026 el 2026-10-23); `o2EngineEnabled` (Enhanced Scheduling & Optimization) sólo con OK explícito — afecta a todo el org. Fase 7 agrega el link al Gantt. Mismo día, a pedido del usuario: en demos2026 se activaron además `o2EngineEnabled`, `enableStandbyMode`, `enableServiceAppointmentLifecycle`, `useWorkCapacity` y la URL real de Appointment Assistant; se armó el escenario permanente de optimización en CABA y gotchas nuevos (Relocation vs Secondary, MaintenancePlan, BOM en apex run) quedaron en la Fase 5b.
1.3.0 (2026-08-20): El **Work Plan** (checklist técnico) pasa de extensión opcional a **parte del alcance base** (Fase 3/5) — se crea siempre, 1 por corrida, no sólo a pedido puntual. Corregida además la regla de nombre a pedido explícito del usuario: `WorkPlanTemplate.Name`/`WorkPlan.Name` es sólo el nombre del checklist (p. ej. "Chequeo de Televisores Philips"), **sin sufijo de sitio/ubicación** — la primera corrida (1.2.0) había agregado "- Vitrina Providencia" de más; el `WorkPlan` ya queda vinculado al Work Order correcto por `WorkOrderId`. Ver `references/write-map.md`.
1.2.0 (2026-08-20): Sumado soporte opcional para **Work Plan** (checklist de Field Service) a pedido explícito del usuario — no es parte del alcance base (Fase 3), se agrega sólo cuando se pide un checklist/work plan puntual. Confirmado en corrida real: requiere Dynamic Work Plans habilitado (`WorkPlan`/`WorkPlanTemplate`/`WorkPlanTemplateEntry`/`WorkStep`/`WorkStepTemplate`). Antes de crear un `WorkPlanTemplate` nuevo, buscar uno reusable existente; si ninguno encaja, crear uno nuevo está permitido sin gate adicional (es catálogo de checklist, no config de despacho/licencias como Service Territory/Resource/Work Type). Ver `references/write-map.md`.
1.1.1 (2026-08-20): Corrida real (org `automotive-berrios`, escenario TPV / Multitiendas Copihue, encadenada con `pc-crm-salesforce-demo-sales`). Confirmados 3 gotchas nuevos en `write-map.md`: `WorkOrder.Pricebook2Id` debe setearse antes de insertar `WorkOrderLineItem` (mismo patrón que `Opportunity.Pricebook2Id` en Sales) o el insert falla con `FIELD_INTEGRITY_EXCEPTION`; `WorkOrderLineItem` no acepta `Product2Id` seteado directo (sólo `PricebookEntryId`, que autocompleta el producto); `ServiceAppointment.EarliestStartTime`/`DueDate` son técnicamente obligatorios aunque no estaban en el mapa original. Confirmado también que este org auto-genera una Service Appointment "fantasma" al crear el Work Order y auto-asigna técnicos adicionales a cada Service Appointment real — Fase 6 debe verificar y limpiar ambos casos antes de dar la corrida por buena.
1.1.0 (2026-08-20): Acoplamiento con pc-crm-salesforce-demo-sales a pedido explícito del usuario. Fase 1 pasa a tener dos caminos: (a) primario — el usuario pega el bloque "Contexto reutilizable" que Sales emite al cierre de su Fase 8, de ahí se parsea Id/Nombre de la Account y la temática ya inferida, sin volver a preguntarla; (b) fallback — si no hay corrida de Sales previa, sigue el flujo original (link de cuenta cliente + notas del analista). Alcance de reuso decidido explícitamente por el usuario: **sólo la Account se reusa** — Contact, Asset, Case y todo lo demás lo sigue creando este skill como hasta ahora (evita forzar los 3 Cases genéricos de Sales, sin Asset asociado, dentro del flujo de Work Order). Fases 2/3/5 ajustadas: ya no describen/crean Account, sólo la referencian por Id. Ver `references/write-map.md`.
1.0.0 (2026-07-29): Primera versión, bajo la convención pc-[área]-[sistema]-[objeto]-[acción] con excepción de nomenclatura autorizada explícitamente por el usuario (ver nota abajo).
-->

<!--
Nota de gobernanza de nombre: el nombre `pc-crm-salesforce-demos-field-service` no
pasa `validate_name.py` (el token final "service" no es una acción de la tabla:
creator/builder/generator/...). Es deuda de nomenclatura aceptada a propósito, para
alinear con la familia `pc-crm-salesforce-demo-sales` / `demos-marketing` /
`demos-segmentos` (todas legacy, tampoco pasarían la validación estricta hoy). El
usuario confirmó explícitamente mantener este nombre pese a una alternativa
compliant propuesta (mismo objeto/acción, orden de tokens distinto). Si el
catálogo migra alguna vez toda la familia `demo(s)-*` a un patrón compliant, este
skill debería migrar junto con sus hermanos, no por separado.
-->

# SF Demos Field Service

Arma un escenario de demo completo e interrelacionado de **Salesforce Field Service** sobre una Account existente — Asset instalado, Contacto de sitio, Case, Work Order con Work Order Line Items, Service Appointments con técnico asignado, un Work Plan de checklist técnico, actividades y evidencia de servicio adjunta — con datos realistas sobre una temática elegida, para que preventa/ventas lo use frente a un cliente en una demo o POC de FSL.

Este skill **escribe registros en Salesforce**. Sigue el contrato de escritura (Fase 3, gate pre-write, y Fase 6, verificación post-write) sin excepciones — ver `references/write-map.md`. Nunca hardcodea API names de campos custom ni valores de picklist: todo se resuelve contra el schema real del org (`references/sf-cli-patterns.md`).

**Acoplamiento con `pc-crm-salesforce-demo-sales`**: la Account del escenario **no la crea este skill** — se reusa la que ya armó una corrida de Sales (vía su bloque "Contexto reutilizable" de cierre) o, si no hubo corrida previa, la Account cliente cuyo link pasa el usuario en la Fase 1. Todo lo demás (Contact, Asset, Case, Work Order y el resto) lo sigue creando este skill de cero, aunque la Account reusada ya tenga sus propios Contacts/Cases de Sales — decisión explícita para no forzar dentro del flujo de FSL los 3 Cases genéricos de Sales, que no están ligados a ningún Asset.

**Regla de encapsulamiento**: este skill sólo crea *datos* (Contact, Asset, Case, Work Order y sus relacionados) sobre la Account reusada. **Nunca crea Service Territory, Service Resource ni Work Type** — son configuración compartida de Field Service (afecta despacho, licencias y calendarios de todo el org, no sólo la demo). Siempre busca y reutiliza los que ya existen; si no hay ninguno disponible, avisa y pregunta cómo seguir en vez de crearlos.

---

## Fase 1 — Contexto y temática

Pregunta primero, en un solo mensaje: **¿corriste `pc-crm-salesforce-demo-sales` para este cliente?** Si el usuario tiene ese bloque, pídele que lo pegue tal cual — es el bloque `--- Contexto de la demo (para reusar en otra skill) ---` que esa skill emite al final de su Fase 8. Con eso hay dos caminos:

**Camino A — hay bloque de Sales (preferido):**

1. Parsea del bloque: `Org` (alias/instanceUrl), `Account demo` (Nombre + Id) y `Temática/industria` (ya inferida, no la vuelvas a preguntar ni a re-derivar desde Industry/Description).
2. Confirma con una query rápida que el Id de Account resuelve en el org indicado (`references/sf-cli-patterns.md`, sección 2) — si no existe o el org no coincide, avisa y pide el link directo (cae al Camino B).
3. Si el usuario quiere sumar matiz sobre el tipo de equipo/activo a modelar (más allá de la temática ya inferida por Sales), pídelo en la misma pregunta inicial como dato opcional.
4. Cierra confirmando en una línea: "Voy a armar el escenario de Field Service sobre la Account [Nombre] (de la corrida de Sales), tema [temática], con [tipo de equipo] como activo. ¿Confirmas?" — no avances a la Fase 2 sin ese OK.

**Camino B — sin corrida de Sales previa (fallback, flujo original):** pide, en un solo mensaje agrupado:

1. **¿Para quién es la demo?** — nombre del cliente/cuenta que va a ver la demo.
2. **Notas del analista** — cualquier texto pegado o adjunto sobre lo que dijo el cliente/analista respecto a la reunión (qué tipo de equipos/activos maneja, si ya usa Field Service, qué quiere ver).
3. **Link de la cuenta del cliente en Salesforce** — la cuenta a la que se le va a mostrar la demo (no la que se va a crear).

Con el link, extrae el Id y consulta la Account real (`references/sf-cli-patterns.md`, sección 2) para leer su industria, descripción y tamaño. Cruza eso con las notas del analista para inferir la temática del escenario: **el dataset de demo debe representar una empresa que instala/opera equipos que requieren mantenimiento o reparación en campo**, coherente con el negocio de esa cuenta (si la cuenta vende software de gestión para clínicas, el escenario de demo puede ser una clínica con equipamiento médico bajo contrato de mantenimiento; si vende para manufactura, una planta con maquinaria industrial).

Si la Account no trae suficiente información (Industry vacío, Description genérico) y las notas tampoco alcanzan, **pregunta directo**: "¿Sobre qué temática/industria y qué tipo de equipo armo el escenario?" — no inventes una temática sin base.

Cierra la fase confirmando en una línea: "Voy a armar el escenario de Field Service sobre [temática], con [tipo de equipo] como activo. ¿Confirmas?" — no avances a la Fase 2 sin ese OK.

En ambos caminos, la Account resultante (Id + Nombre) **se reusa, no se vuelve a crear** — ver Fases 2/3/5.

---

## Fase 2 — Descubrimiento de schema (org real, nunca inventado)

Antes de proponer un solo valor, describe contra el org conectado (`references/sf-cli-patterns.md`, secciones 1 y 3):

1. Confirma en qué org conectada corre el escenario (`sf org list`).
2. **Confirma que Field Service está habilitado**: describe `WorkOrder`, `WorkOrderLineItem`, `ServiceAppointment`, `AssignedResource`, `ServiceResource`, `ServiceTerritory`. Si alguno falla (`INVALID_TYPE`), el org no tiene Field Service habilitado — avisa al usuario y **detente**, no sigas con un objeto custom inventado (`sf-cli-patterns.md` sección 3d).
3. Describe también Contact, Case, Asset, Task, Event, ContentVersion — los objetos "de datos" que sí vas a crear (la Account ya existe, reusada según la Fase 1 — no hace falta describirla salvo que el usuario pida un campo custom puntual de ella).
4. Resuelve por **Label** cualquier campo custom que el usuario pida explícitamente (p. ej. un campo de "Contrato de mantenimiento" en Asset o Account). Si no existe con ese nombre exacto, avísalo y pide al usuario el nombre correcto en vez de adivinar.
5. Trae los valores reales de los picklists que vas a usar: `Case.Status`/`Origin`/`Priority`, `Asset.Status`, `WorkOrder.Status`/`Priority`, `WorkOrderLineItem.Status`, `ServiceAppointment.Status` (confirmar los valores equivalentes a "Completado"/"Programado"/"Despachado" — no asumir que vienen en español), `Task.Type`.
6. Trae del Pricebook estándar (`sf-cli-patterns.md` sección 4) los productos disponibles para elegir los que tengan sentido como repuestos/partes de la temática (Work Order Line Items).
7. **Busca configuración de Field Service existente — nunca la crees**:
   - `ServiceTerritory` activos (`IsActive=true`). Si hay más de uno, pregunta cuál usar o propone el más relevante a la temática/ubicación.
   - `ServiceResource` activos (`IsActive=true`, `ResourceType='T'`) que sean miembro (`ServiceTerritoryMember`) del territorio elegido. Este es el "técnico" que se va a asignar a las Service Appointments.
   - `WorkType` existentes (define duración estimada y, si aplica, skills requeridas). Si hay varios, elige el más coherente con la temática; si no hay ninguno, el Work Order se puede crear sin `WorkTypeId` — no lo bloquees por eso, pero avisa que el escenario queda sin ese dato.
   - Si **no hay ningún** `ServiceTerritory` activo o **ningún** `ServiceResource` disponible, **detente y avisa al usuario**: sin al menos un territorio y un recurso activos no se puede asignar ninguna Service Appointment de forma realista. Pregunta si prefiere que se los cree él mismo/el admin del org, o si sigue sin la asignación de técnico (Service Appointments sin `AssignedResource`, aclarado en el reporte final).
8. **Confirma que Dynamic Work Plans está habilitado**: describe `WorkPlan`, `WorkPlanTemplate`, `WorkPlanTemplateEntry`, `WorkStep`, `WorkStepTemplate`. Si falla, avisa al usuario y seguí sin Work Plan (no bloquea el resto de la corrida — ver `write-map.md`). Si está disponible, busca un `WorkPlanTemplate` reusable (`SELECT Id, Name, IsActive FROM WorkPlanTemplate`) cuyo checklist encaje con la temática; si ninguno encaja, se crea uno nuevo en la Fase 5 (permitido sin gate adicional, ver `write-map.md`).

Cachea todo esto en memoria de la corrida — no vuelvas a describir el mismo objeto dos veces.

---

## Fase 3 — Plan de escritura (gate pre-write, bloqueante)

Antes de crear un solo registro, presenta un resumen de **todo** lo que se va a crear (y de la configuración existente que se va a reutilizar):

| Objeto | Cantidad | Detalle |
|---|---|---|
| Contact | 2 | Contacto de sitio (solicitante) + responsable de mantenimiento, sobre la Account reusada |
| Asset | 2 | Equipos instalados en la Account, coherentes con la temática |
| Case | 1 | Service request que origina el Work Order |
| Work Order | 1 | Sobre la Account, Contact, Asset y Case; `WorkTypeId` si hay uno elegido |
| Work Order Line Item | ≥2 | Repuestos/partes del Pricebook, sobre el Work Order |
| Service Appointment | 3 | 2 completadas (diagnóstico + reparación) + 1 programada (seguimiento/mantenimiento preventivo) |
| Assigned Resource | hasta 3 | Une cada Service Appointment con el Service Resource elegido (Fase 2) — se omite si no hay recurso disponible |
| Work Plan Template + Work Step Template | 1 + N | Sólo si no había uno reusable (Fase 2) — checklist técnico nuevo, nombre sin sufijo de sitio (p. ej. "Chequeo de \<equipo\>") |
| Work Plan + Work Step | 1 + N | Aplicado al Work Order (`WorkOrderId`) — mismo nombre que el Work Plan Template, sin sufijo de sitio/cuenta |
| Actividades (Task/Event) | ≥12 | ≥4 en el Case, ≥4 en el Work Order, ≥4 en la Service Appointment completada de reparación |
| Archivos adjuntos | 2 | "Informe de servicio" sobre la Service Appointment de reparación, "Ficha técnica" sobre uno de los Asset |

**Account reusada** (no se crea): `<Nombre>` (`<Id>`), de la corrida de `pc-crm-salesforce-demo-sales` o del link pasado en la Fase 1.

**Configuración existente reutilizada** (no se crea, sólo se referencia): Service Territory `<nombre real>`, Service Resource `<nombre real>`, Work Type `<nombre real o "ninguno">`, Work Plan Template `<nombre real o "se crea uno nuevo">`.

Valida campo por campo contra `references/write-map.md`: todo obligatorio (técnico + de negocio) tiene un valor propuesto no vacío. Si falta algo, **no escribas nada** — pide el dato faltante o decide un valor razonable y muéstralo en el resumen para confirmación.

**Espera la confirmación explícita del usuario antes de ejecutar cualquier DML.** Este es un volumen grande de escritura (~24+ registros) — no se ejecuta sin un "sí" puntual.

---

## Fase 4 — Confirmar territorio, recurso y tipo de trabajo

De lo relevado en la Fase 2, confirma con el usuario (o propone y pide OK) cuál `ServiceTerritory`, `ServiceResource` y `WorkType` (si hay) se usan para todo el escenario. Esta elección no se crea — sólo se referencia por Id en el Work Order y las Service Appointments.

---

## Fase 5 — Creación (orden de dependencias)

Ejecuta en lotes, en este orden (`references/sf-cli-patterns.md` sección 5), usando `Database.insert(records, false)` para permitir éxito parcial y reportar cualquier error registro por registro:

La Account **no se crea** — se usa el Id resuelto en la Fase 1 (reusada de Sales o del link del cliente) directamente en los pasos siguientes.

1. **Contacts** (2) relacionados a la Account reusada.
2. **Assets** (2) relacionados a la Account reusada (y a Contact si el objeto lo permite), coherentes con la temática, `Status` = valor real equivalente a "instalado"/activo.
3. **Case** relacionado a la Account reusada, Contact y (si el schema lo permite) al Asset afectado.
4. **Work Order** — a partir del Case: `AccountId` (Account reusada), `ContactId`, `AssetId`, `CaseId`, `WorkTypeId` (si hay uno elegido), `ServiceTerritoryId` (el elegido en la Fase 4), `Status`, `Priority`.
5. **Work Order Line Items** (≥2) sobre el Work Order, con productos reales del Pricebook.
6. **Service Appointments** (3), `ParentRecordId` = el Work Order: 2 con `Status` equivalente a "Completada" (`SchedStartTime`/`ActualStartTime`/`ActualEndTime` en el pasado, una etiquetada como diagnóstico y otra como reparación) y 1 con `Status` equivalente a "Programada" (`SchedStartTime`/`SchedEndTime` en el futuro, sin campos `Actual*`).
7. **Assigned Resource** (hasta 3, una por Service Appointment) uniendo cada Service Appointment con el `ServiceResource` elegido en la Fase 4 — omitir este paso si la Fase 2 confirmó que no hay recurso disponible.
8. **Work Plan Template** (sólo si la Fase 2 no encontró uno reusable): 1 `WorkPlanTemplate` + N `WorkStepTemplate` (típ. 4-6 pasos) + sus `WorkPlanTemplateEntry` en orden. Nombre = sólo el checklist (p. ej. "Chequeo de \<equipo\>"), sin sufijo de sitio/cuenta.
9. **Work Plan** aplicado al Work Order: 1 `WorkPlan` (`WorkOrderId`/`ParentRecordId` = el Work Order, mismo nombre que el template reusado o creado en el paso 8) + un `WorkStep` por cada paso del template (`Status='New'`).
10. **Actividades** sobre el Case (≥4), el Work Order (≥4) y la Service Appointment de reparación (≥4).
11. **2 archivos adjuntos** vía `ContentVersion` + `ContentDocumentLink`: "Informe de servicio" sobre la Service Appointment de reparación, "Ficha técnica" sobre uno de los Asset.

---

## Fase 5b — Gantt-ready (para que la demo luzca)

Un Gantt con una sola barra no vende. Después de la Fase 5, deja el escenario listo para mostrarse en el Dispatcher Console (o Scheduling Console). Inclúyelo en el resumen del gate de la Fase 3:

1. **Ajustes del org** (`sf project retrieve start -m Settings:FieldService`): si `optimizationServiceAccess` o `isLocationHistoryEnabled` están en `false`, actívalos con deploy parcial (seguro y reversible). `o2EngineEnabled` (Enhanced Scheduling & Optimization) **no lo actives sin preguntar** — cambia el comportamiento de scheduling de todo el org.
2. **Contexto del Gantt**: 3-5 Service Appointments extra (Work Orders chicas sobre la misma Account, mismo territorio, `Status` Scheduled/Dispatched) sobre el técnico elegido y 1-2 técnicos más del territorio, repartidas en los próximos 5 días hábiles dentro del Operating Hours del territorio.
3. **ResourceAbsence** (almuerzo/capacitación, 1-2 por día) sobre el técnico elegido, para mostrar bloqueos en el Gantt.
4. **Emergencia**: 1 Service Appointment con `Priority` alta (valor real del picklist), sin `AssignedResource`, para mostrar Get Candidates / Book Appointment en vivo.
5. **Time Dependency** (`FSL__Time_Dependency__c`) entre la SA programada y una SA de contexto (p. ej. "Start After Finish"), y **ResourcePreference** (`PreferenceType` = Preferred) del técnico sobre el Work Order.
6. **SkillRequirement** en el Work Order con un `Skill` que el técnico ya tenga (`ServiceResourceSkill`) — nunca crear Skills.
7. Confirma que existen las políticas `FSL__Scheduling_Policy__c` `Customer First` e `In-day` y sugiérelas para el guion de la demo.

Mismas reglas que el resto: reusar Territory/Resource/Skill/Policy existentes, nunca crearlos. Fase 6 verifica también estos registros.

**Gotchas confirmados (demos2026, 2026-10-23):**
- Para que ESO/optimización calcule viajes reales, el técnico necesita base geolocalizada **en** el territorio. Un `ServiceTerritoryMember` `Secondary` **no acepta dirección ni Operating Hours** (validation rule) y viaja desde su territorio primario (p. ej. San Francisco). Para "traer" un técnico a otro territorio usar `TerritoryType='R'` (Relocation) con `EffectiveEndDate`, dirección y `OperatingHoursId`. Falla si el recurso ya es Secondary del mismo territorio en fechas superpuestas.
- ESO se prende por territorio: `ServiceTerritory.FSL__O2_Enabled__c = true`, además del setting `o2EngineEnabled`.
- Las direcciones de WO/SA se re-geocodifican al guardar (pisan Latitude/Longitude a mano) — poner calles reales.
- `MaintenancePlan` usa `MaintenancePlanTitle` (no `Title`) y no tiene Frequency: la recurrencia va en `MaintenanceWorkRule` (`ParentMaintenanceRecordId` = MaintenanceAsset, `RecurrencePattern='FREQ=MONTHLY;INTERVAL=3'`, `SortOrder`, `Title`).
- Inventario móvil: el técnico ve stock sólo si su `ServiceResource.LocationId` apunta a un `Location` `Van` con `IsInventoryLocation`/`IsMobile`, con `ProductItem` de los repuestos de la WO. `ProductConsumed` necesita `ProductItemId` + `PricebookEntryId` (WO con Pricebook) y descuenta `QuantityOnHand`; su `QuantityUnitOfMeasure` no es escribible. En Apex anónimo usar `Schema.Location` (choca con `System.Location`).
- Work Plan: `WorkPlanTemplate` + `WorkStepTemplate` + `WorkPlanTemplateEntry`; el `WorkPlan` va con `WorkOrderId` y `ParentRecordId` = la WO y un `WorkStep` por paso (`Status='New'`). SLA: `ServiceContract` (por cuenta) → `Entitlement` con `SlaProcessId` "Premium Field Service" y `Case.EntitlementId`. Reposición: `ProductRequest` (+ `ProductRequestLineItem`) desde la camioneta al depósito y `ProductTransfer` en `Ready For Pickup`; el depósito necesita sus propios `ProductItem`.
- Antes de sacar un técnico de un territorio, consultar sus `AssignedResource` abiertos ahí: puede tener turnos de otra demo (Roberto Soto tiene SA-0295 de la demo YPF en CABA, no tocarlo).
- Los Work Types del SDO (Break-Fix, Maintenance) heredan `ProductRequired` "Connector Cables": borrarlos y poner repuestos de la temática.
- `sf apex run -f`: el archivo debe ir en UTF-8 **sin BOM** (`Set-Content -Encoding utf8` de PowerShell 5.1 agrega BOM y rompe la compilación); usar `[IO.File]::WriteAllText` con `UTF8Encoding($false)` o escapes `\uXXXX`.

**Activo permanente en demos2026 (no recrear)**: territorio CABA con ESO, Martino Castanon y María José Fuentes en Relocation hasta 2026-12-22, 7 SA sin asignar (SA-0322 a SA-0328, WO 00000371-377, refrigeración comercial, una Critical) para "Optimize" en vivo el 26-27/10, y Maintenance Plan MP-0003 sobre el espresso de YPF ACA Flores. Si las fechas ya pasaron, reprogramar `EarliestStartTime`/`DueDate` antes de la demo.

---

## Fase 6 — Verificación post-write (bloqueante)

Para cada registro creado (no aplica a la Account, que se reusa y no se escribe), re-consulta y confirma que los campos obligatorios de `write-map.md` (técnicos + de negocio) persistieron (`references/sf-cli-patterns.md` sección 6). Presta particular atención a los `AssignedResource` (si el `ServiceResource` no era miembro del `ServiceTerritory` elegido, la asignación puede fallar silenciosamente o quedar sin disponibilidad — no des el registro por exitoso sin confirmarlo) y al `WorkOrder.ServiceTerritoryId`. Si algo quedó vacío por una validation rule o FLS que lo dropeó en silencio, **no des el registro por exitoso** — corrígelo o avisa al usuario exactamente qué campo no pudo guardarse y por qué.

Verifica también que el `WorkPlan` quedó con `WorkOrderId` apuntando al Work Order correcto y que sus `WorkStep` (`ExecutionOrder`, `Status`) persistieron — y que ni `WorkPlanTemplate.Name` ni `WorkPlan.Name` llevan sufijo de sitio/cuenta (ver regla de nombre en `write-map.md`).

**Verificación adicional confirmada en corrida real (ver `write-map.md`)**: algunos orgs auto-generan una Service Appointment extra al insertar el Work Order (`Status` en blanco/"None", sin horario) y/o auto-asignan técnicos adicionales al `ServiceResource` elegido en cada Service Appointment. Consultar explícitamente después del insert (`Status='None'` en ServiceAppointment; más de un `AssignedResource` por `ServiceAppointmentId`) y limpiar lo que sobre — no dejarlo en el escenario final de la demo.

---

## Fase 7 — Reporte final

Responde exactamente con este formato (sin texto adicional antes o después salvo que haya errores para reportar):

```
Cuenta: <link>
Case: <link>
Work Order: <link>
Work Plan: <link>
Service Appointment (programada): <link>
Gantt: <https://<mydomain>.lightning.force.com/lightning/n/FSL__FieldService>
```

Usa el formato de link real del org: `https://<mydomain>.lightning.force.com/lightning/r/<Object>/<Id>/view`. `Cuenta` es la Account reusada (Fase 1) — no una creada por esta corrida.

Si algún registro falló o quedó incompleto tras la Fase 6, repórtalo antes del bloque de links, sin ocultar el problema. Si no había Service Territory o Service Resource disponibles y el escenario quedó sin técnico asignado, acláralo también acá.

---

## Referencias

- `references/write-map.md` — mapa de escritura completo por objeto (contrato Q07: campos, obligatoriedad técnica/negocio, notas de runtime).
- `references/sf-cli-patterns.md` — patrones de SF CLI en Windows (patrón `.bat`/PowerShell), consultas de schema, Pricebook, búsqueda de configuración FSL existente, inserción por lotes y verificación post-write.
