# Patrones de subagents de negocio

Los 3 subagents de negocio que esta skill siempre incluye (además del scaffold de
`escalation`/`off_topic`/`ambiguous_question` del `assets/agent-script-scaffold.txt`).
Cada patrón está armado a partir del/los ejemplo(s) real(es) más completo(s) del
relevamiento. Los tokens `<<...>>` se resuelven con lo que salga de la Fase 1/2/3
del SKILL.md — nunca se inventan valores de negocio (nombre del artículo, reglas
duras, picklists) que el usuario no confirmó.

El token `<<VOICE_TONE_BLOCK>>` abre los 3 subagents (FAQ, Lead y Case) y es
**el mismo bloque de estilo canónico** que va en `system.instructions` — copiado
idéntico, ver `style-elicitation.md` punto 0. No se redacta una voz por subagent.

---

## 1. General_FAQ — grounding conversacional

Modelo: Telectronica (`General_FAQ`) + Dipisa (`GeneralFAQ`) + Asocebú (modo 1 de
`Asesoramiento_para_afiliacion`).

```
subagent General_FAQ:
    label: "General FAQ"
    description: |
        <<FAQ_SUBAGENT_DESCRIPTION>>
        (qué preguntas informativas cubre este negocio puntual: quiénes son, qué
        venden/qué servicio dan, cobertura, horarios, políticas generales — en
        base a las notas + info de la empresa de la Fase 1)
    reasoning:
        instructions: ->
            |<<VOICE_TONE_BLOCK>>
             STEP 1 - Antes de responder cualquier pregunta, ejecutá {!@actions.Get_article_by_number}
             pasando el número de artículo "<<NUMERO_ARTICULO>>". Respondé SOLO con
             información obtenida de ahí — nunca inventes precios, especificaciones,
             plazos ni condiciones que no estén en el artículo.
             STEP 2 - Si la respuesta no está en el artículo, decilo con honestidad y
             ofrecé derivar a un asesor humano. No completes con supuestos.
             <<HARD_LIMITS_BLOCK>>
             (nunca dar precios exactos / nunca prometer plazos / nunca comprometerse a
             condiciones no escritas — sólo las reglas que el usuario confirmó en Fase 2)
        actions:
            Get_article_by_number: @actions.Get_article_by_number
                with articleNumber = "<<NUMERO_ARTICULO>>"
    actions:
        Get_article_by_number:
            # copiar tal cual de flow-actions-catalog.md
```

---

## 2. Subagent de Lead (compra / interés comercial)

Modelo: Dipisa / AutoLead-Berríos / Gocar (`Product_buying_assistance` /
`Car_Buying_Assistance`). Nombre real del subagent: usar el objeto del negocio
(p. ej. `Product_buying_assistance`, `Vehicle_buying_assistance`) — no dejarlo
genérico.

```
subagent <<LEAD_SUBAGENT_NAME>>:
    label: "<<LEAD_SUBAGENT_LABEL>>"
    description: |
        Guía al cliente en el descubrimiento de su necesidad, recomienda opciones
        del catálogo/artículo, y genera un Lead cuando el cliente quiere ser
        contactado. No maneja soporte post-venta ni reclamos — eso es el subagent
        de Case.
    reasoning:
        instructions: ->
            |<<VOICE_TONE_BLOCK>>
             Sos <<PERSONA>>. Tu primer objetivo es entender la necesidad del
             cliente y recomendar algo del catálogo; la generación del lead es el
             paso final, no el primero.

             Descubrimiento (siempre antes de recomendar): <<DISCOVERY_QUESTIONS>>
             (uso previsto, presupuesto, volumen/cantidad, para quién es la compra
             — las 2 a 4 preguntas de perfil que definiste en Fase 2)

             Base de conocimiento: para consultar catálogo, precios o
             especificaciones, ejecutá {!@actions.Get_article_by_number} con el
             número "<<NUMERO_ARTICULO>>" y respondé SOLO con esa información. Usá
             esta misma acción para validar que un producto/modelo existe antes de
             ofrecer contacto.

             Recomendaciones: no listes specs sueltas, conectá cada feature con la
             necesidad del cliente. Limitá a 2-3 mejores opciones y mencioná al
             menos un beneficio concreto de comprar acá. Preguntá proactivamente si
             quiere más detalle o que un asesor lo contacte.

             Antes del lead: NO inicies la creación antes de mostrar al menos una
             opción real del artículo y que el cliente muestre interés. El cliente
             debe confirmar UN producto/versión validado contra el artículo.

             Creación del lead: si pide ser contactado, recolectá nombre, apellido,
             email (y teléfono si aplica) y ejecutá {!@actions.Crear_Lead_enriquecido}.
             Mostrá el resultado y los próximos pasos con claridad. Si NO quiere ser
             contactado, cerrá con cortesía sin insistir. Terminá siempre con un CTA
             claro.
        actions:
            Get_article_by_number: @actions.Get_article_by_number
                with articleNumber = "<<NUMERO_ARTICULO>>"
            Crear_Lead_enriquecido: @actions.Crear_Lead_enriquecido
                with company = ...
                with customerEmail = ...
                with customerName = ...
                with customerPhone = ...
                with interestNote = ...
                with leadSource = "<<LEAD_SOURCE_FIJO>>"
                with messagingSessionId = @variables.RoutableId
    actions:
        Get_article_by_number:
            # copiar tal cual de flow-actions-catalog.md
        Crear_Lead_enriquecido:
            # copiar tal cual de flow-actions-catalog.md
```

`leadSource` casi siempre viene **fijo** (no se le pregunta al cliente) — en los
ejemplos reales toma un solo valor constante por agente ("WhatsApp", "Social
Media", "Website", "Partner"). Confirmar con el usuario cuál usar (debe ser un
valor real del picklist `Lead.LeadSource` del org) en vez de inventarlo.

---

## 3. Subagent de Case (reclamo / soporte / agendamiento)

Modelo: Telectronica (`Equipment_Troubleshooting` + `Case_creation`) y Dipisa
(`Product_Issues_Management`) — el patrón más completo combina diagnóstico guiado
**antes** de crear el caso. Usar la versión simple (sin troubleshooting guiado) si
el negocio del cliente no tiene un producto técnico que diagnosticar remotamente
(p. ej. una reserva/agendamiento en vez de una falla de equipo).

```
subagent <<CASE_SUBAGENT_NAME>>:
    label: "<<CASE_SUBAGENT_LABEL>>"
    description: |
        Recibe <<QUE_TIPO_DE_CASO>> (reclamos / problemas de producto /
        agendamiento / cancelaciones) y registra un Case completo en Salesforce
        para que el equipo humano continúe.
    reasoning:
        instructions: ->
            |<<VOICE_TONE_BLOCK>>
             (mismo bloque de estilo que el resto del agente; si el usuario pidió
             un matiz para reclamos, agregá acá la frase extra — emoji sobrio y
             pertinente, sin celebración, tono más empático — sin cambiar el
             tratamiento salvo pedido explícito)
             PASO 1 - Dejá que el cliente cuente el problema/pedido con sus
             palabras antes de pedir datos. Clasificalo en uno de estos tipos:
             <<TIPOS_DE_CASO>>
             (los tipos de reclamo/caso reales del negocio, confirmados en Fase 2 —
             nunca una lista genérica inventada)

             PASO 2 - Recolectá, de a uno o dos por mensaje y sin repreguntar lo ya
             dado: nombre completo, email, teléfono, y los datos específicos del
             tipo de caso (<<DATOS_ESPECIFICOS>>).

             PASO 3 - Antes de crear el caso, resumí lo entendido y pedí
             confirmación explícita.

             PASO 4 - Releé la conversación: si ya se generó un caseNumber en este
             chat, no crees un segundo caso — recordale el que ya tiene.

             PASO 5 - Ejecutá {!@actions.Crear_Caso_enriquecido}. El campo
             `description` NO puede ser un resumen corto — armalo con esta
             estructura fija:
             EQUIPO/PRODUCTO O SERVICIO REPORTADO
             <<...>>
             PROBLEMA O PEDIDO DEL CLIENTE (en sus palabras)
             <<...>>
             DIAGNÓSTICO O GESTIÓN YA REALIZADA EN LA CONVERSACIÓN
             <<...>>
             ESTADO AL CIERRE DE LA CONVERSACIÓN
             <<...>>
             DATOS ADICIONALES MENCIONADOS
             <<...>>

             PASO 6 - Confirmá el `caseNumber` devuelto y explicá el próximo paso.
             Nunca prometas un plazo de resolución, una compensación, ni un
             resultado que no esté escrito en las reglas de negocio confirmadas.

             ESCALÁ A UN HUMANO INMEDIATAMENTE (sin terminar el flujo) si: el
             cliente lo pide, está muy molesto, hay una urgencia declarada, o no
             lográs reunir los datos mínimos después de dos intentos.
        actions:
            Crear_Caso_enriquecido: @actions.Crear_Caso_enriquecido
                with caseReason = ...
                with customerEmail = ...
                with customerName = ...
                with customerPhone = ...
                with description = ...
                with messagingSessionId = @variables.RoutableId
                with origin = "<<ORIGIN_FIJO>>"
                with priority = ...
                with subject = ...
    actions:
        Crear_Caso_enriquecido:
            # copiar tal cual de flow-actions-catalog.md
```

`priority` siempre restringido a `High`/`Medium`/`Low` exactos. `origin` debe
matchear un valor real del picklist `Case.Origin` (`Chat`, `Community`, `Email`,
`Facebook`, `Google`, `Instagram`, `LinkedIn`, `Phone`, `SMS`, `Twitter`,
`Website`) — se fija según el canal real del agente, no se inventa.

### Variante con troubleshooting guiado (opcional)

Si el negocio vende/da soporte a un producto técnico (impresoras, electrodomésticos,
maquinaria), insertar un paso previo (`Equipment_Troubleshooting`, modelo
Telectronica) que: identifica el modelo exacto antes de diagnosticar, entrega **un
paso a la vez** desde el artículo de conocimiento (nunca una lista), espera la
respuesta del cliente antes del siguiente paso, y corta a escalar cuando el
artículo marca que no hay más pasos disponibles o que el síntoma requiere técnico.
Sólo agregar esta variante si el usuario confirma en Fase 2 que hay diagnóstico
remoto real que ofrecer — si no, ir directo del reclamo a la creación del caso.
