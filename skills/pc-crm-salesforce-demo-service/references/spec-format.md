# Formato del spec (lo único que Claude escribe en una corrida)

Un JSON en el scratchpad. `build_service_demo.py` resuelve todo lo demás. Las claves con `_` son directivas para el script; el resto son API names de campos reales (los valida contra la caché de `org_profile.py`).

```json
{
  "account_id": "001...",                       // Account reusada (de la corrida de Sales o del link del cliente). Nunca se crea.
  "agent": "Matias Lopez",                      // opcional: usuario dueño de los casos (default: usuario del CLI). Ideal: uno con ServicePlannerUser
  "queue": "SDO_Service_General",               // opcional: cola de Omni-Channel para web_queue / incident
  "channel": "WHATSAPP_US_834872073035988",     // opcional: canal de WhatsApp (default: el último WhatsApp activo)
  "bot_name": "Vita",                           // nombre del bot en la transcripción (si hay agente de Agentforce, el mismo)
  "support_email": "soporte@cliente.com",       // casilla de soporte del cliente para el hilo de email
  "support_phone": "+548001234567",             // opcional: línea 0800 del cliente para la llamada (default: la del call center de la org)

  "contacts": [                                 // 1-3; el [0] es el que escribe por WhatsApp
    {"FirstName": "Lucía", "LastName": "Ríos", "Email": "lucia.rios@...", "Phone": "+54 9 11 5555 1234", "Title": "Jefa de Compras"},
    {"_id": "003..."}                           // o reusar uno existente (ojo: si ya tiene sesión de WhatsApp, ver gotchas)
  ],

  "entitlement": {"Name": "Soporte estándar — <Cuenta>", "Type": "Phone Support"},
  // _sla por defecto "BasicSupportProcess" (hitos en horas). Premium Service vence todo en 10-90 min: no usarlo.
  // o {"_id": "550..."} para reusar uno existente

  "knowledge": [{"_id": "ka0..."}],             // SOLO artículos publicados reusados (org_profile.py --kb). Nunca se crean.

  "quicktext": [{"Name": "Saludo <Cliente>", "Message": "Hola {!Contact.FirstName}, ...", "Category": "Greetings", "Channel": "Messaging"}],

  "incident": {                                 // opcional: incidente masivo (Incident Management)
    "Subject": "Caída del Portal Pacientes", "Description": "...", "Category": "Software", "Type": "Incident",
    "_hours_ago": 2, "_link": ["web_queue"]     // se vinculan todos los casos "incident" + los escenarios de _link
  },
  "swarm": {                                    // opcional: enjambre de especialistas sobre un caso
    "Name": "Enjambre: resultados demorados", "HelpNeeded": "Necesitamos a laboratorio y sistemas...",
    "_case": "phone_breach", "_members": ["Brenda Service", "Jay Service"], "_hours_ago": 20
  },

  "cases": [
    {"_scenario": "whatsapp_bot", "_contact": 0, "Subject": "...", "Description": "...", "Type": "Product Support", "_kb": [0],
     "_conversation": [["bot", "¡Hola! Soy Vita 👋 ..."], ["cliente", "..."], ["bot", "..."], ["cliente", "Quiero hablar con una persona"],
                       ["escalamiento", "Transferido a un agente"], ["agente", "Hola Lucía, soy Brenda ..."], ["cliente", "..."]],
     "_comments": ["Nota interna: ..."], "_tasks": [{"Subject": "...", "Type": "Call", "_days_ago": 0}]},
    {"_scenario": "email", "_contact": 1, "Subject": "...", "Description": "...", "_kb": [0],
     "_emails": [{"in": true, "body": "..."}, {"in": false, "body": "...", "hours_after": 1.5}, {"in": true, "body": "...", "hours_after": 15}]},
    {"_scenario": "phone_breach", "Subject": "...", "Description": "...",
     "_call": {"minutes": 6, "transcript": [["cliente", "..."], ["agente", "..."], ["cliente", "..."], ["agente", "..."]]},
     "_comments": ["Escalado a supervisión: ..."]},
    {"_scenario": "web_queue", "_contact": 1, "Subject": "...", "Description": "...",
     "_callback": {"RequestDescription": "Prefiere que la llamen después de las 18 h"}},
    {"_scenario": "closed", "Subject": "...", "Description": "...", "_kb": [0],
     "_csat": {"score": 2},
     "_return": {"Description": "...", "_items": [{"_product": "KOK-123", "QuantityReturned": 2, "ReasonForReturn": "Defective", "RepaymentMethod": "Replace"}]},
     "_tasks": [{"Subject": "Llamar a la clienta por CSAT 2/5", "Type": "Call", "_days_ago": 0}]},
    {"_scenario": "incident", "_contact": 1, "Subject": "No puedo ver mis estudios en el portal", "Description": "..."},
    {"_scenario": "history", "_contact": 0, "Subject": "...", "Description": "...", "Origin": "WhatsApp", "_days_ago": 120, "_resolution_hours": 3}
  ]
}
```

## Escenarios (`_scenario`)

| Escenario | Origin | Status | Prioridad | Dueño | Creado hace | Semáforo de SLA | Qué muestra |
|---|---|---|---|---|---|---|---|
| `whatsapp_bot` | WhatsApp | Working | High | agente | 3 h | First Response cumplido (si aplica), resto en curso | Transcripción bot → humano; Service Assistant la resume |
| `email` | Email | Waiting on Customer | Medium | agente | 20 h | Hitos vencidos ya cumplidos a tiempo; Solution Proposed por vencer | Hilo de emails + artículo adjunto |
| `phone_breach` | Phone | Escalated | Critical | agente | 2 días | **Vencido (rojo)**: el único caso en rojo | Llamada con transcripción (`_call`), swarm, escalamiento |
| `web_queue` | Website | New | High | cola | 20 min | Todo en curso | Caso esperando en Omni-Channel; pedido de callback (`_callback`) |
| `closed` | Email | Closed | Low | agente | 30 h | **Todo cumplido (verde)** | Resolución, CSAT (`_csat`), devolución (`_return`) |
| `incident` (0-n) | Website | New | High | cola | 1,5 h | En curso | Casos de otros contactos vinculados al incidente masivo |
| `history` (0-n) | Phone | Closed | Medium | agente | `_days_ago` días | Sin SLA (se le quita el Entitlement) | Historial del cliente recurrente: CreatedDate y ClosedDate en el pasado |

- El semáforo lo arma el script: completa los hitos (`CaseMilestone.CompletionDate`) según el escenario y después vuelve a aplicar el Status. Solo `phone_breach` puede quedar en rojo; si otro caso queda vencido, `verify()` avisa.
- Con permiso de campos de auditoría (`CreatedDate` creatable, sí en demos2026), cada caso nace con `CreatedDate` = inicio del SLA, así la consola muestra la antigüedad real. Si no hay permiso, el script avisa y los casos quedan "creados hoy".
- Cualquier default se puede pisar en el caso (`"Priority": "High"`, `"Origin": "Phone"`, `"_owner": "queue"`, `"_sla_hours_ago": 72`).

## Extras por caso

| Directiva | Dónde | Qué crea |
|---|---|---|
| `_call` | normalmente `phone_breach` | `VoiceCall` entrante (call center de Service Cloud Voice copiado de la org) + transcripción en `ConversationEntry`. `minutes`, `hours_after` (desde el inicio del SLA), `description` opcionales. Actores: `cliente`, `agente`. |
| `_csat` | normalmente `closed` | `SurveyInvitation` (encuesta `_survey`, default "Customer Satisfaction") con `Score__c` y `Case__c`, + `SurveySubject` al caso. `SurveyResponse` no se puede insertar: el puntaje vive en `Score__c`. |
| `_callback` | cualquiera (típico `web_queue`) | `ContactRequest` (pedido de llamada) con el teléfono del contacto. |
| `_return` | cualquiera (típico `closed`, clientes con productos) | `ReturnOrder` + líneas. Cada línea necesita `_product` (ProductCode o Name de un Product2 activo). |

## Reglas de contenido

- Todo en el idioma y el país del cliente, coherente con la temática; nada de placeholders.
- `_conversation`: ≥4 turnos; tiene que incluir un turno `escalamiento` y al menos uno de `agente`. Actores válidos: `bot`, `cliente`, `escalamiento`, `agente`. El bot usa el mismo nombre, tono y emojis que el agente de Agentforce del cliente (la lista de agentes de la org sale en `org_profile.py`, línea AGENTFORCE / BOTS).
- `_emails`: ≥2, alternando entrante (`"in": true`) y respuesta del agente. `hours_after` se cuenta desde el inicio del SLA del caso; la primera respuesta, antes de las 2 h (First Response).
- `_call.transcript`: ≥2 turnos, con al menos uno de `cliente` y uno de `agente`.
- `history`: 2-4 casos chicos y resueltos (turnos, consultas, un reclamo viejo) para que el cliente se vea recurrente y Service Assistant tenga contexto.
- `incident`: 1-3 casos `incident` de **otros** contactos (o del contacto [1]) con el mismo síntoma; el texto del incidente explica la causa raíz.
- Los Contacts nuevos necesitan `FirstName`, `Email` y `Phone` (el teléfono arma la clave de WhatsApp sin `+` y el número de la llamada).
- Las macros no se crean: el reporte lista las que ya existen en la org para usarlas en vivo.
