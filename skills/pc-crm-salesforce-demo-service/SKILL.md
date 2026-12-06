---
name: pc-crm-salesforce-demo-service
metadata:
  version: 0.2.0
  last_modified: 2026-10-23
description: >
  Crea un escenario de demo de Salesforce Service Cloud (contact center) sobre
  una Account existente: Cases por canal (WhatsApp, email, teléfono, web) con
  semáforo de SLA realista (verde, en curso y uno vencido), transcripción de un
  bot de WhatsApp que escala a un humano, llamada de Service Cloud Voice con
  transcripción, historial de casos del cliente recurrente, incidente masivo
  con casos vinculados, swarming de especialistas, encuesta CSAT, pedido de
  callback, devolución (RMA), Knowledge reusado y un caso en la cola de
  Omni-Channel, listo para que Service Assistant lo resuma. Se acopla con
  pc-crm-salesforce-demo-sales: reusa la Account de su bloque "Contexto
  reutilizable"; si no hay corrida previa, pide el link de la cuenta cliente y
  notas del analista. Activar con "arma una demo de Service Cloud", "demo de
  contact center para...", "escenario de servicio al cliente", "casos con SLA
  para la demo", "mostrar Omni-Channel / consola de servicio", "demo de
  escalamiento del bot a un humano", "incidente masivo", "swarming", o pedidos
  de Cases, Knowledge y SLA realistas para un cliente. Reusa SLA, colas,
  canales, call center, encuestas y macros existentes, nunca los crea. Español
  e inglés.
---

<!--
Nota de gobernanza de nombre: `pc-crm-salesforce-demo-service` no pasa `validate_name.py`
(el token final "service" no es una acción). Nombre elegido explícitamente por el usuario
el 2026-10-08 pese a la alternativa compliant `pc-crm-salesforce-demo-service-builder`, para
alinear con `pc-crm-salesforce-demo-sales`. Si la familia demo(s)-* migra a un patrón
compliant, esta skill migra junto con sus hermanas.
-->

# SF Demo Service Cloud

Arma un escenario de contact center completo sobre una Account existente, para mostrar la consola de servicio frente a un cliente. **Todo lo mecánico lo hacen los scripts de `scripts/`**: Claude solo decide la temática y escribe el contenido en un JSON. No escribas Apex anónimo ni hagas describes a mano; si algo falla, arreglalo en el script (una vez) y anotalo en `CHANGELOG.md`.

Org por defecto: `demos2026` (por CLI/API con el alias `automotive-berrios`, usuario Matías López). La skill **escribe registros** y sigue el contrato de `references/write-map.md`: gate antes de escribir (Fase 3) y verificación después (Fase 4).

**Nunca crea configuración compartida**: Account, procesos de SLA, horarios, colas, canales de servicio o mensajería, call center, encuestas, macros, subagentes de Service Assistant ni artículos de Knowledge. Elige entre lo que ya existe. Si falta algo imprescindible (por ejemplo, no hay ningún proceso de SLA activo), avisa y pregunta.

## Fase 1 — Contexto y temática

Pregunta en un solo mensaje: **¿corriste `pc-crm-salesforce-demo-sales` para este cliente?**

- **Con bloque de Sales (preferido):** pide que lo pegue. De ahí salen la org, la Account (Id + nombre), la temática y el país. No vuelvas a preguntarlos.
- **Sin corrida previa:** pide (1) para quién es la demo, (2) notas del analista y (3) el link de la Account del cliente. Lee su industria y descripción; si no alcanza, pregunta la temática en lugar de inventarla.
- **Agente de Agentforce:** buscá en la línea `AGENTFORCE / BOTS` de `org_profile.py` (Fase 2) un agente con el nombre del cliente (por ejemplo, armado con `pc-crm-salesforce-demo-agentes-builder`). Si hay uno, el bot de la transcripción usa ese nombre y su tono sin preguntar; si no, preguntá el nombre del bot.
- **¿Vende productos físicos?** Si sí, la demo suma una devolución (`_return`) con productos reales del catálogo del cliente en la org.

Cierra con: "Voy a armar el escenario de Service Cloud sobre [Account] ([temática], [país]). ¿Confirmas?". No sigas sin ese OK.

## Fase 2 — Schema y configuración desde la caché (1 comando)

`python scripts/org_profile.py --org <alias>` imprime en ~20 líneas:
- picklists de Case, Entitlement, Task, MessagingSession, QuickText, Incident, ContactRequest y ReturnOrder;
- si el usuario del CLI es **Knowledge User** y **Service Cloud User**, y si puede retrodatar `CreatedDate` (AUDIT FIELDS);
- procesos de SLA, horarios, colas de Case, agentes de servicio, canales de WhatsApp, macros, Quick Text y apps de consola;
- el call center de Service Cloud Voice que se copia para la llamada, las encuestas activas, los agentes de Agentforce y quién tiene **Service Assistant** (ServicePlannerUser).

Usa la caché `cache/<alias>.json` (se regenera sola a los 7 días; `--refresh` si la org cambió).

- **Knowledge:** busca artículos publicados reusables con `--kb "palabra1,palabra2"`. **Esta skill nunca crea artículos de Knowledge** (regla del usuario, 2026-10-14): solo reusa artículos ya publicados con `{"_id": ...}` o deja `knowledge` vacío.
- **Agente:** el dueño de los casos por defecto es el usuario del CLI. Tiene que ser Service Cloud User y, para que Service Assistant aparezca en el caso, tener ServicePlannerUser (Matías López cumple las dos en demos2026).
- **Productos para la devolución:** buscá los ProductCode del cliente en la org (por ejemplo, `KOK-*`, `AP-*`) con una consulta SOQL de lectura.

## Fase 3 — Spec JSON + plan (gate bloqueante)

1. Escribe el spec en el scratchpad siguiendo `references/spec-format.md`. Contenido base:
   - 2-3 Contacts nuevos (o reusados de Sales), con email y teléfono. El del caso de WhatsApp conviene que sea **nuevo**: un contacto con sesión de WhatsApp de otra corrida obliga a usar otro canal.
   - 1 Entitlement con el proceso `BasicSupportProcess` (default).
   - Knowledge: solo artículos ya publicados y reusados, o ninguno.
   - 1 Quick Text de saludo con la marca del cliente.
   - Los 5 casos núcleo: `whatsapp_bot` (con `_conversation`), `email` (con `_emails`), `phone_breach` (con `_call`), `web_queue` (con `_callback`) y `closed` (con `_csat`, más `_return` si vende productos).
   - **Cliente recurrente:** 2-4 casos `history` resueltos en los últimos meses, del contacto del WhatsApp.
   - **Incidente masivo:** un `incident` con 1-3 casos `incident` de otros contactos (+ `_link: ["web_queue"]` si es el mismo síntoma).
   - **Swarm** sobre `phone_breach` con 2 usuarios Service (por ejemplo, Brenda Service y Jay Service).
   - Notas internas y tareas donde sumen (por ejemplo, la tarea de llamar al cliente del CSAT bajo).

   Todo coherente con la temática y el país, sin placeholders.
2. `python scripts/build_service_demo.py --org <alias> --spec <file> --validate-only`. No escribe nada: imprime la tabla del plan (con la antigüedad de cada caso) y los errores. Corrige el spec hasta que diga `VALID`.
3. Muestra la tabla al usuario y **espera un "sí" explícito** antes de escribir.

## Fase 4 — Creación + verificación (1 comando)

`python scripts/build_service_demo.py --org <alias> --spec <file>`

Crea todo en orden de dependencias: Contacts → Entitlement → Quick Text → Cases (con CreatedDate retrodatado) → artículos, notas, tareas, emails → sesión de WhatsApp, llamada, callback y devolución → **semáforo de SLA** (completa hitos y reaplica el Status) → CSAT → incidente y swarm. Después vuelve a consultar todo (`verify()`) e imprime un JSON con `errors`, `warnings`, `counts`, `cases` (semáforo `completed` / `running` / `overdue` por caso), `service_assistant` y `links`. El resultado queda en `runs/<AccountId>.json` (la corrida anterior de la misma cuenta se renombra, no se pisa).

- Si `errors` no está vacío, repórtalo tal cual, sin ocultarlo.
- Solo `phone_breach` debe quedar en rojo. Si otro caso quedó vencido o `phone_breach` no, el warning dice qué ajustar (`_sla_hours_ago`).
- Un problema nuevo se arregla en el script y se anota en `CHANGELOG.md`.
- Corridas de prueba: `--cleanup runs/<AccountId>.json` borra todo lo que creó.

## Fase 5 — Reporte final

Abre con un resumen narrativo de 3-5 oraciones con los datos reales: quién escribió por WhatsApp, qué resolvió el bot y por qué escaló, qué caso tiene el SLA vencido (y quién se sumó al swarm), qué incidente agrupa casos y cuál espera en la cola.

Después, markdown real (**nunca dentro de un bloque de código**):

## Service Cloud
### Consola de servicio
### Cuenta
### Caso WhatsApp (bot → agente) / ### Sesión de mensajería
### Caso email
### Caso SLA vencido / ### Llamada / ### Swarm
### Caso en cola / ### Pedido de callback
### Caso cerrado / ### Encuesta CSAT / ### Devolución
### Incidente masivo (y sus casos)
### Historial del cliente
### Entitlement
### Knowledge
### Omni Supervisor (Command Center para Servicio)
### Service Executive Dashboard

(cada uno con su link del JSON `links`; omití las secciones que la corrida no creó. `omni_supervisor` y `service_executive_dashboard` salen siempre).

Cierra con:
- las **macros existentes** para usar en vivo (por ejemplo "Propose Resolution" sobre el caso de email);
- un **guion en dos actos**:
  - **Agente (5 pasos):** consola → caso de WhatsApp: transcripción y **Service Assistant** (resumen del caso; si `service_assistant` es false o el componente dice que no hay subagentes, avisá que hay que configurarlo en Setup antes de la demo) → historial del cliente y Knowledge sugerido → caso con SLA vencido: llamada, escalamiento y swarm → tomar el caso de la cola y su callback.
  - **Supervisor (3 pasos):** Omni Supervisor con la cola → incidente masivo con sus casos vinculados → CSAT bajo del caso cerrado y Service Executive Dashboard.
- el bloque **Contexto reutilizable** (org, Account, Contacts, Case Ids por escenario, Entitlement, Incident, artículos), con valores reales, para encadenar con `pc-crm-salesforce-demos-field-service` (el caso `phone_breach` o la devolución pueden originar un Work Order).

El output es texto en el chat: esta skill no produce entregables HTML.

## Referencias

- `references/spec-format.md`: formato del spec, escenarios y extras (lo único que hay que leer en una corrida normal).
- `references/write-map.md`: contrato de campos (Q07), qué no se crea nunca y gotchas verificados.
- Scripts: `org_profile.py` (caché de configuración), `build_service_demo.py` (validar/crear/verificar/limpiar), `sf_org.py` (cliente REST con auth del sf CLI).
