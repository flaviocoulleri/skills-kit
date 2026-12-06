# Catálogo de acciones reusables — org demos2026

Estas 4 acciones (respaldadas por Flows ya deployados en `demos2026`) aparecen
**exactamente con el mismo nombre y el mismo target** en los 14 scripts reales
relevados. Son infraestructura compartida del org: **nunca se crean de nuevo, nunca
se renombran, nunca se les inventan inputs/outputs**. Cada corrida del skill sólo
cambia los *valores* que se pasan (`with X = ...`), no la forma de la acción.

Si en algún momento una corrida necesita algo que ninguna de estas 4 cubre (p. ej.
crear una Opportunity, no un Lead), **avisar al usuario y preguntar** — no
inventar un quinto `flow://` que no está confirmado en el org.

---

## 1. `Get_article_by_number` — grounding contra Knowledge

```
Get_article_by_number:
    label: "Get article by number"
    description: "retrieves knowledge from the knowledge base using a reference article number"
    target: "flow://Get_article_by_number"
    inputs:
        articleNumber: string
            label: "articleNumber"
            description: "Stores the searched article's number"
            is_required: True
    outputs:
        knowledgeFound: string
            label: "knowledgeFound"
            description: "stores the knowledge retreived from the knowledge base"
            is_displayable: False
            filter_from_agent: False
```

- El `articleNumber` es un **placeholder que el usuario final de este skill debe
  resolver**: esta skill no crea el Knowledge Article en el org, sólo redacta su
  contenido (ver Fase 3 del SKILL.md) y deja el token `<<NUMERO_ARTICULO>>` en el
  script para que se reemplace una vez creado el artículo real.
- Un mismo subagent puede llamarla con un número de artículo fijo hardcodeado en el
  `with articleNumber = "000001450"` (visto en la mayoría de los scripts) en vez de
  pedirlo con `...` — es el patrón preferido cuando el artículo es fijo para todo
  el subagent.
- **Un solo artículo, muy completo**: todos los subagents apuntan al mismo
  `articleNumber`. No se crean artículos por tema (el cupo de Knowledge del org es
  limitado); el artículo único debe ser extenso (ver "Regla de volumen" en Fase 3).
- Nunca decirle al usuario final (el cliente que chatea) que se está "consultando
  un artículo" — la instrucción explícita en varios scripts es tratarlo como una
  herramienta interna invisible.

---

## 2. `Crear_Lead_Enriquecido` — creación de Lead

```
Crear_Lead_enriquecido:
    label: "Crear Lead enriquecido"
    description: "Creates a Contact Request (lead) when the customer wants a sales representative to contact them."
    target: "flow://Crear_Lead_Enriquecido"
    inputs:
        company: string          (is_required: False)  # "Individual" si viene vacío (Company es obligatorio en Lead)
        customerEmail: string    (is_required: True)
        customerName: string     (is_required: True)   # nombre completo tal cual lo escribió; el flow lo separa en First/Last
        customerPhone: string    (is_required: False u True según el script)
        interestNote: string     (is_required: False)   # texto libre: resumen de interés, o score 1-10 según el script
        leadSource: string       (is_required: False)   # si viene vacío, el flow pone un default (ej. "WhatsApp"); debe matchear un valor real del picklist Lead.LeadSource
        messagingSessionId: string (is_required: False) # @variables.RoutableId — vincula la MessagingSession al Lead
    outputs:
        leadId: string (is_displayable: False, filter_from_agent: False)
```

Variante **`Crear_Lead_Enriquecido_con_Orden`** (`target: "flow://Crear_Lead_Enriquecido_con_Orden"`,
acción `Crear_lead_y_orden`): mismos inputs, pero además crea **siempre** una Orden
mayorista y devuelve un segundo output `orderId`. Usarla sólo cuando el negocio del
cliente es de venta mayorista/por caja (patrón visto en Granix) — para el resto,
usar la versión simple.

**Regla de negocio no negociable**: nunca inventar el Lead antes de que el cliente
haya visto al menos una opción real del catálogo/artículo y haya mostrado interés,
y nunca crearlo sin los datos de contacto mínimos que el propio `is_required` de
cada input exige. Antes de llamar la acción, chequear (leyendo la conversación) que
no se haya creado ya un Lead en este mismo chat.

---

## 3. `Crear_Caso_Enriquecido` — creación de Case

```
Crear_Caso_enriquecido:
    label: "Crear Caso enriquecido"
    description: "Crea un Case enriquecido desde una conversacion de WhatsApp (Enhanced Messaging), recupera el CaseNumber autogenerado y, si se recibe el Id de la MessagingSession, la vincula al Case via el campo estandar CaseId."
    target: "flow://Crear_Caso_Enriquecido"
    inputs:
        caseReason: string       (is_required: False)  # debe matchear un valor real del picklist Case.Reason del org
        customerEmail: string    (is_required: True)
        customerName: string     (is_required: True)
        customerPhone: string    (is_required: False u True según el script)
        description: string      (is_required: True)   # ver estructura obligatoria más abajo
        messagingSessionId: string (is_required: False)
        origin: string           (is_required: False)  # debe matchear un valor real del picklist Case.Origin (Chat/Community/Email/Facebook/Google/Instagram/LinkedIn/Phone/SMS/Twitter/Website)
        priority: string         (is_required: True o False según el script) # High / Medium / Low exactos
        subject: string          (is_required: True)   # una oración corta, sin emojis
    outputs:
        caseId: string     (is_displayable: False, filter_from_agent: True)
        caseNumber: string  (is_displayable: True, filter_from_agent: False)  # este es el que se le comunica al cliente
```

**El campo `description` es el más importante de toda la acción.** Los mejores
ejemplos (Telectronica, Berríos) lo arman con una estructura fija de secciones —
ver `references/business-subagent-patterns.md` sección Case — para que un técnico
humano pueda actuar sin leer el chat completo. Nunca dejarlo como un resumen corto
ni escribir "ver conversación".

**Regla anti-duplicado**: antes de llamar esta acción, releer el historial de la
conversación — si ya se generó un `caseNumber` en este mismo chat, no crear un
segundo Case: recordarle al cliente el número que ya tiene.

---

## 4. `Escalar_A_Cola_General` — ruteo de escalación a humano

No es una `action` dentro de un subagent — es el `outbound_route_name` de los
bloques `connection` (bloque 5 del scaffold) y lo que efectivamente ejecuta
`@utils.escalate` en el subagent `escalation`. Mismo nombre y mismo
`outbound_route_type: "OmniChannelFlow"` en los 14 scripts. El `escalation_message`
sí varía por cliente (es lo único personalizable de este bloque) — redactarlo en
el mismo tono/voseo-tuteo-usted que el resto del agente.
