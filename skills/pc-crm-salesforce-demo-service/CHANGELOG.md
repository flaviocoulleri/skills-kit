# Changelog — pc-crm-salesforce-demo-service

## 0.2.0 (2026-10-23)
Plan de mejoras pedido por el usuario (relevamiento de novedades de Service Cloud + revisión de la corrida Clínica Pasteur). Verificado de punta a punta en demos2026 (alias automotive-berrios) con una corrida de prueba completa sobre la cuenta Clínica Pasteur, revisada en la consola y después borrada con `--cleanup`.

**Semáforo de SLA (bug):** en Clínica Pasteur los 5 casos salían con todos los hitos vencidos, incluso el cerrado.
- Causa 1: "Premium Service" vence First Response a los 10 min y Case Closed a los 90 min. Default nuevo: `BasicSupportProcess` (FR 2-4 h, Solution Proposed 24 h, Case Closed 32-40 h; los procesos se leyeron por Metadata API).
- Causa 2: nadie completaba hitos. `milestones()` setea `CaseMilestone.CompletionDate` por escenario (`first` / `due` / `all`) y deja a `phone_breach` como único caso en rojo. `verify()` reporta `completed` / `running` / `overdue` y avisa si otro caso queda en rojo.
- Un hito de un caso ya cerrado no acepta CompletionDate ("already exited an entitlement process"): `closed` se inserta en Working, se completan sus hitos y recién después se cierra.
- Completar un hito dispara acciones que cambian el Status (pasó a "Waiting on Customer"): se reaplica el Status del escenario al final.
- En prioridad High/Critical el proceso no crea First Response: la política `first` solo completa ese hito, nunca otro en su lugar.

**Nuevo:**
- `CreatedDate` retrodatado (= inicio del SLA) cuando el usuario tiene campos de auditoría (demos2026 sí). `ClosedDate` solo se puede setear en el insert, no en un update.
- Escenario `history` (0-n): casos cerrados de meses atrás para el cliente recurrente. demos2026 les auto-asigna el Entitlement de la cuenta; el script lo vacía y así desaparecen sus hitos.
- Escenario `incident` + bloque `incident`: Incident + CaseRelatedIssue (Root Cause).
- Bloque `swarm`: Swarm (UsageType Swarming) + SwarmMember; se ven en el timeline del caso.
- `_call`: VoiceCall copiando el call center de una llamada real (VendorType ContactCenter) + transcripción en ConversationEntry (ConversationId = VoiceCall). Antes el canal telefónico era solo una Task.
- `_csat`: SurveyInvitation con `Score__c`/`Case__c` + SurveySubject. SurveyResponse no es creatable; ParticipantId exige CommunityId.
- `_callback`: ContactRequest. `_return`: ReturnOrder + líneas (Product2Id obligatorio en la práctica).
- `org_profile.py`: picklists de los objetos nuevos, call center, encuestas, sitios, agentes de Agentforce, usuarios con ServicePlannerUser y si se puede retrodatar.
- `--cleanup runs/<AccountId>.json` borra una corrida (borra el EngagementAttendee que la org crea con cada VoiceCall). `report()` se escribe aunque la corrida se corte, y ya no pisa la corrida anterior de la misma cuenta (la renombra con fecha). Durante esta prueba la corrida real de Clínica Pasteur quedó pisada y se restauró a mano.

**Gotchas:**
- Un MessagingEndUser admite una sola MessagingSession (`DUPLICATE_VALUE` en ChannelEndUserFormula). Con un contacto reusado se prueban los otros canales de WhatsApp.
- Service Assistant aparece en el caso para Matías, pero dice "We couldn't draft a service plan because no relevant subagents exist": falta configurar subagentes en Setup (es configuración compartida y la skill no la toca). El guion avisa.

## 0.1.2 (2026-10-13)
Pedido del usuario (corrida Clínica Pasteur): el reporte final siempre trae el Omni Supervisor y el Service Executive Dashboard.
- `report()` agrega `links.service_executive_dashboard` (Dashboard por DeveloperName `Service_Executive_Dashboard`, fallback por título; warning si no existe) y `links.omni_supervisor`.
- Omni Supervisor ahora se llama "Command Center para Servicio" (nav item `standard-OmniSupervisorLightning`, directCmpReference `omni:supervisorPanel`). `/lightning/page/omnisupervisor`, `/lightning/n/standard-OmniSupervisorLightning` y `/lightning/cmp/omni__supervisorPanel` NO abren; sí abre `/one/one.app#<base64 de {"componentDef":"omni:supervisorPanel","attributes":{},"state":{}}>` (verificado en el navegador).
- SKILL.md Fase 5: dos secciones nuevas al final de `## Service Cloud`.
- Automatizado el gotcha de 0.1.1: `fix_stray_messaging_case()` espera hasta 30 s a que la automatización de demos2026 repunte `MessagingSession.CaseId`, lo devuelve al caso whatsapp_bot y borra el caso "Support WhatsApp Conversation with …" (deja un warning). Volvió a pasar en la corrida Clínica Pasteur (caso 00002055, arreglado a mano).

## 0.1.1 (2026-10-09)
Corrida Lezica (demos2026): el escenario `closed` fallaba con `FIELD_INTEGRITY_EXCEPTION: Closed Date before Create Date`, porque el script ponía ClosedDate en el pasado y CreatedDate siempre es "ahora". Ya no se setea ClosedDate (Salesforce lo estampa al cerrar); el SlaStartDate en el pasado sí se acepta.
- Gotcha (pendiente de automatizar): al insertar la MessagingSession, una automatización de demos2026 crea un Case extra "Support WhatsApp Conversation with <Contacto>" (Origin SMS) y repunta MessagingSession.CaseId a ese caso. Arreglo manual: borrar ese caso y volver a poner CaseId = caso whatsapp_bot.

## 0.1.0 (2026-10-08)
Primera versión. Escenario de contact center sobre una Account reusada: 5 cases por escenario (whatsapp_bot, email, phone_breach, web_queue, closed), Entitlement con SLA, Knowledge, Quick Text, sesión de WhatsApp bot→agente con transcripción.

Verificado en demos2026 con un Apex de prueba revertido (rollback), antes de la primera corrida real:
- Entitlement + Case con EntitlementId crea 3 CaseMilestone solos (proceso "Premium Service").
- MessagingEndUser de WhatsApp: `MessagingPlatformKey` solo con dígitos, sin `+` (`INVALID_INPUT`).
- MessagingSession, ConversationEntry, EmailMessage, QuickText y Case con dueño cola: se insertan bien.
- AgentWork falla si el agente no tiene presencia en el canal; PendingServiceRouting da `FIELD_INTEGRITY_EXCEPTION`; VoiceCall exige CallCenterId/VendorType. Ninguno de los tres se usa.
- El usuario del CLI (Flavio Coulleri) no es Knowledge User ni Service Cloud User: Knowledge__kav no se puede crear con él.

Pendiente de confirmar en la primera corrida real: que la transcripción de ConversationEntry se vea en el componente de conversación del registro de MessagingSession.

## 2026-10-14
- La skill ya no crea artículos de Knowledge (pedido del usuario): `build_service_demo.py` rechaza entradas `knowledge` sin `_id`; solo se reusan artículos publicados o se deja vacío.
