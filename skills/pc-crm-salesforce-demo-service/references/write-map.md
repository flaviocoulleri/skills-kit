# Mapa de escritura (contrato Q07)

Fuente de verdad del gate pre-write (`--validate-only`) y de la verificación post-write (`verify()` en `build_service_demo.py`).

- **Obligatorio**: `T` = técnico (lo exige el schema), `N` = de negocio (lo exige esta skill), `—` = opcional.
- Los API names y valores de picklist se validan contra la caché de `org_profile.py`; nunca se hardcodean en el spec sin pasar por ahí.

## Lo que esta skill NUNCA crea

| Objeto | Por qué |
|---|---|
| Account | Se reusa (corrida de Sales o link del cliente). |
| SlaProcess / MilestoneType / BusinessHours | Configuración compartida de la org: se eligen por nombre. |
| Queue / ServiceChannel / routing / presencia | Configuración de Omni-Channel compartida. El caso `web_queue` solo queda con `OwnerId` = la cola. |
| Macro | Se listan las existentes para usarlas en vivo. |
| MessagingChannel | Se reusa un canal de WhatsApp activo. |
| AgentWork / PendingServiceRouting | No se pueden insertar sin un agente conectado a Omni (`FIELD_INTEGRITY_EXCEPTION`, verificado 2026-10-08). |
| CallCenter / Survey / Network | Se reusan: el call center sale de la llamada entrante más reciente de la org (`org_profile.py` → `voice`), la encuesta por nombre, el sitio de Experience Cloud el primero activo. |
| Configuración de Service Assistant (subagentes de Service Planner) | Configuración compartida. Si no hay subagentes, el componente aparece en el caso pero no arma plan ("no relevant subagents exist", visto 2026-10-23): se avisa, no se configura. |
| Knowledge__kav | Regla del usuario (2026-10-14): solo se reusan artículos publicados. |

## Contact (0-3)

| Campo | Oblig. | Nota |
|---|---|---|
| LastName | T | |
| AccountId | N | La Account reusada |
| FirstName, Email, Phone | N | Phone arma la clave de WhatsApp; Email arma el hilo de email |
| Title | — | |

## Entitlement (1)

| Campo | Oblig. | Nota |
|---|---|---|
| Name | T | "Soporte Premium — <Cuenta>" |
| AccountId | T | |
| SlaProcessId | N | Por nombre (`_sla`), default "BasicSupportProcess" (FR 2-4 h, Solution Proposed 24 h, Case Closed 32-40 h). "Premium Service" vence todo en 10-90 min y dejaba los 5 casos en rojo |
| BusinessHoursId | N | Por nombre (`_business_hours`), default el BusinessHours default de la org |
| StartDate / EndDate | N | Hoy −180 / +185 días (vigente) |
| Type | — | Picklist real (`Phone Support`, `Web Support` en demos2026) |

## Knowledge (0-3, solo reuso)

`{"_id": "ka0..."}` de un artículo publicado (`org_profile.py --kb`). El CaseArticle usa su `KnowledgeArticleId` (`kA…`).

## Case (5 núcleo + 0-n `incident` + 0-n `history`)

| Campo | Oblig. | Nota |
|---|---|---|
| Subject, Description | N | |
| Status, Origin, Priority | N | Defaults por escenario (ver `spec-format.md`), validados contra el picklist |
| AccountId, ContactId | N | |
| EntitlementId | N | Dispara los CaseMilestone del proceso de SLA. `history` no lleva: demos2026 auto-asigna el Entitlement de la cuenta al insertar, y el script lo vacía después (así se borran sus hitos y queda el ClosedDate) |
| SlaStartDate | N | Ahora − `sla_h` del escenario: es lo que hace que un hito esté en curso o vencido |
| CreatedDate | — | = SlaStartDate, solo si el usuario puede setear campos de auditoría (`CreatedDate` creatable en la caché) |
| ClosedDate | — | Solo `history`, en el insert (CreatedDate + `_resolution_hours`). En update da `INVALID_FIELD_FOR_INSERT_UPDATE` |
| Status | N | Los casos cerrados con SLA (`closed`) se insertan en `Working`, se completan sus hitos y recién después se cierran: un hito de un caso cerrado ya salió del proceso y no acepta CompletionDate |
| BusinessHoursId | N | El del Entitlement |
| OwnerId | N | Agente (`agent`) o cola (`queue`) |
| RecordTypeId | — | `SDO_Service_Case` si existe |
| IsEscalated | — | `true` en `phone_breach` |

## Hijos del Case

| Objeto | Oblig. | Nota |
|---|---|---|
| CaseArticle | CaseId, KnowledgeArticleId (T) | KnowledgeArticleId es el del artículo (`kA…`), no el de la versión |
| CaseComment | ParentId (T), CommentBody (N) | `IsPublished=false` (nota interna) |
| Task | Subject, ActivityDate, Status (N) | WhatId = caso, WhoId = contacto, OwnerId = agente |
| EmailMessage | Status (T); ParentId, Incoming, From/To, Subject, TextBody, MessageDate (N) | Status `1` (leído) si entra, `3` (enviado) si sale |

## Mensajería (escenario `whatsapp_bot`)

| Objeto | Oblig. | Nota |
|---|---|---|
| MessagingEndUser | Name, MessagingChannelId, MessageType, MessagingPlatformKey (T) | **La clave de WhatsApp va solo con dígitos, sin `+`** (`INVALID_INPUT` si no). Se reusa si ya existe para ese canal + clave. AccountId/ContactId para que la sesión muestre al cliente |
| MessagingSession | MessagingChannelId, MessagingEndUserId, Status (T); CaseId, AgentType=`BotToAgent`, OwnerId, Start/Accept/EndTime (N) | Status `Ended` (no compite con Omni en vivo) |
| ConversationEntry | ConversationId, Seq, EntryTime, EntryType, ActorType (T); Message, ActorName (N) | El turno de escalamiento va con `EntryType=BotEscalated`, `ActorType=System`. ActorId = agente en sus turnos |

Gotcha (2026-10-23): un MessagingEndUser admite **una sola** MessagingSession (`DUPLICATE_VALUE ... ChannelEndUserFormula`). Si el contacto ya tiene sesión en ese canal (contacto reusado de otra corrida), el script prueba los otros canales de WhatsApp activos; si no queda ninguno, error: usar un contacto nuevo.

## CaseMilestone (semáforo, solo update)

| Campo | Nota |
|---|---|
| CompletionDate | `first`: el hito "First Response" a los 3 min (si el proceso lo crea para esa prioridad; no se completa otro en su lugar). `due`: todo hito con TargetDate pasado, 30 min antes del target. `all`: todos, después se cierra el caso. Siempre ≤ ahora − 1 min |

Completar un hito dispara acciones de la org que pueden cambiar `Case.Status` (visto: pasa a "Waiting on Customer"); por eso el script vuelve a aplicar el Status del escenario al final.

## Incident + CaseRelatedIssue

| Objeto | Oblig. | Nota |
|---|---|---|
| Incident | Subject (T) | Defaults: Status In Progress, Impact/Urgency High, Priority Critical, ReportedMethod Case. DetectedDateTime/StartDateTime = ahora − `_hours_ago` |
| CaseRelatedIssue | CaseId, RelatedIssueId (T) | RelationshipType `Root Cause` para cada caso `incident` + los escenarios de `_link` |

## Swarm + SwarmMember

| Objeto | Oblig. | Nota |
|---|---|---|
| Swarm | Name, RelatedRecordId (T) | UsageType `Swarming`, CollaborationTool `None`, Status In Progress, OwnerId = agente, StartedDateTime |
| SwarmMember | Name, RelatedRecordId (T) | SwarmId, OwnerId = el miembro (usuario Service activo por nombre), AssignedDateTime escalonado |

Se ven en el timeline del caso ("Swarm") y en la acción "Begin Swarming" de la consola.

## VoiceCall (`_call`)

| Campo | Oblig. | Nota |
|---|---|---|
| CallCenterId, VendorType | N | Del perfil (`voice`): llamada entrante más reciente con VendorType `ContactCenter` (en demos2026: "Contact Center Amazon") |
| CallType, FromPhoneNumber, ToPhoneNumber, CallStartDateTime, CallEndDateTime | T | Inbound; From = teléfono del contacto en E.164; To = `support_phone` o la línea del call center |
| RelatedRecordId, Case__c, Contact__c | N | El caso (y el contacto) — así aparece en el timeline |
| ConversationEntry | | Transcripción con `ConversationId` = VoiceCall (verificado 2026-10-23) |

Al insertar, la org crea un `EngagementAttendee`: hay que borrarlo antes de poder borrar la VoiceCall (`--cleanup` lo hace).

## SurveyInvitation (`_csat`), ContactRequest (`_callback`), ReturnOrder (`_return`)

| Objeto | Nota |
|---|---|
| SurveyInvitation | Name, SurveyId (T); ParticipantId = contacto **+ CommunityId** (sin sitio: "Select the Experience Cloud site that this participant belongs to"); `Case__c`, `Score__c` (custom del SDO). `SurveyResponse` no es creatable. |
| SurveySubject | Name, ParentId = invitación, SubjectId = caso |
| ContactRequest | WhatId = caso, WhoId = contacto, PreferredPhone, RequestReason `Case`, Status `New` |
| ReturnOrder | CaseId, AccountId, ContactId, Status `Submitted` |
| ReturnOrderLineItem | ReturnOrderId, QuantityReturned (T) + **Product2Id** obligatorio en la práctica ("Indicate which items are being returned") |

## Verificación post-write

`verify()` vuelve a consultar cada Case y controla Subject/Status (el del escenario)/Origin/OwnerId/Priority/SlaStartDate/EntitlementId y que CreatedDate esté retrodatado; arma el semáforo por caso (`completed` / `running` / `overdue`) y avisa si `phone_breach` no está en rojo o si otro caso sí lo está; controla CaseArticle, EmailMessage, ConversationEntry de la sesión y de la llamada, líneas de la devolución, casos vinculados al incidente y miembros del swarm. Lo que falte va a `errors` y se reporta tal cual.

## Limpieza de corridas de prueba

`build_service_demo.py --org <alias> --cleanup runs/<AccountId>.json` borra todo lo que esa corrida creó, hijos primero. Cada corrida nueva renombra la anterior de la misma cuenta a `runs/<AccountId>_<fecha>.json` en lugar de pisarla.
