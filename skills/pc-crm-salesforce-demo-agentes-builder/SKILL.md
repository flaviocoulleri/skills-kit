---
name: pc-crm-salesforce-demo-agentes-builder
metadata:
  version: 1.0.0
  last_modified: 2026-08-25
description: >
  Genera el Agent Script completo de un agente Agentforce de demo para Salesforce
  — persona, tono, subagents de FAQ, creación de Lead, creación de Case y el
  scaffold de escalación a un humano — a partir de notas del analista y la
  info del cliente. Activar con "armame un agente de Agentforce para...",
  "necesito el script de un agente para la demo de...", "crea el bot de
  WhatsApp para...", "arma el agente que cree lead y caso para...", "necesito
  que el agente escale a un humano", "hazme un Agentforce Service Agent
  para...", o cualquier pedido de asistente conversacional de ventas/soporte
  para una demo o POC de Salesforce. Pide notas, info del cliente y confirma
  tono, canal (WhatsApp/web/voz) y reglas duras antes de escribir. Incluye FAQ
  grounded contra un Knowledge Article real, Lead y Case, reusando las acciones
  ya deployadas (nunca inventa Flows). Entrega el script para pegar a mano en
  Agentforce Studio, más el contenido del Knowledge Article. Español e inglés.
---

# SF Demo Agentforce Builder

Redacta, de punta a punta, el **Agent Script** (el formato de configuración por
texto de Agentforce, no metadata XML) de un agente de demo para un cliente —
persona y tono de marca, subagents de FAQ/Lead/Case, y el scaffold fijo de
escalación a humano — para que se use en una reunión comercial o un POC.

**Este skill no escribe registros ni metadata en Salesforce.** Su output es texto:
el Agent Script completo (para pegar a mano en Agentforce Studio) y la redacción
del contenido del Knowledge Article que ese script consulta. El contrato de
escritura Q07 no aplica a la generación del script. Única excepción: la Fase 6
(prueba en vivo), que corre el agente ya desplegado como draft, crea registros de
prueba y los borra al terminar; nunca modifica flows ni metadata.

**Regla de encapsulamiento**: nunca inventa una acción/Flow nueva. Reusa siempre
y exactamente las 4 ya deployadas en el org `demos2026` — `Get_article_by_number`,
`Crear_Lead_Enriquecido` (o su variante `_con_Orden`), `Crear_Caso_Enriquecido`,
`Escalar_A_Cola_General` — documentadas con su input/output exacto en
`references/flow-actions-catalog.md`. Si una corrida puntual necesitara una quinta
acción que no está ahí, avisar y preguntar en vez de inventarla.

El scaffold de plomería (`variables`, `escalation`, `off_topic`,
`ambiguous_question`, `connection`, `modality voice`) sale siempre de
`assets/agent-script-scaffold.txt` — nunca se redacta a mano de nuevo, sólo se
completan sus tokens `<<...>>`.

---

## Fase 1 — Contexto del negocio

Pide, en un solo mensaje agrupado:

1. **¿Para qué cliente/empresa es este agente?**
2. **Notas del analista** — cualquier texto/adjunto sobre lo que dijo el cliente
   respecto a la reunión o a qué quiere que el agente resuelva.
3. **Info de la empresa** — un link a su sitio o a su Account de Salesforce (si
   ya corriste `pc-crm-salesforce-demo-sales` para este cliente, podés pegar acá
   el bloque "Contexto reutilizable" de esa corrida en vez de repetir todo).

Con eso, infiere: a qué se dedica el negocio, qué le compran o qué servicio le
piden, y qué necesidad de agente conversacional tiene sentido para él (venta,
soporte, agendamiento, afiliación...). Si no alcanza, preguntá directo — no
inventes el rubro del cliente.

Cierra la fase confirmando en una línea: "Voy a armar el agente para [cliente],
enfocado en [rubro/necesidad]. ¿Confirmás?" — no avances sin ese OK.

---

## Fase 2 — Alcance, canal y tono (gate de diseño)

Recorré `references/style-elicitation.md` punto por punto con el usuario, en
preguntas agrupadas (no una por mensaje — esto es config, no la conversación del
agente). Como mínimo, resolvé:

- Tratamiento (tú/vos/usted) y dialecto/locale. Por defecto el mismo tratamiento
  en todos los subagents; sólo se cambia en Case si el usuario lo pide.
- Política de emojis (ver `style-elicitation.md` punto 2). **Por defecto, Forma
  (b)**: "al menos un emoji por mensaje, no uses solo caritas felices, sé creativo
  y adáptate al contexto", sin categorías fijas ni tope ni límite de largo de
  mensaje. Sólo si el cliente pide un estilo más contenido se pasa a la Forma (a):
  máximo por mensaje + categorías con emoji fijo. En ambas, definir el matiz para
  momentos sensibles (reclamo, frustración): en (a) se atenúa a 0-1; en (b) se
  pide un emoji sobrio y pertinente (📝, 🙏, ✅), nunca celebración — sin bajar a
  cero.
- El **bloque de estilo canónico** que resulta de estos dos puntos (más `*negrita*`
  / `_cursiva_` y "cálido, claro y resolutivo") se redacta una vez y se reusa
  idéntico en `system.instructions` y en cada subagent — ver `style-elicitation.md`
  punto 0 y la "Regla del bloque de estilo" de la Fase 5.
- Canal(es): WhatsApp (aplica formato `*negrita*`/`_cursiva_` y mensajes cortos),
  web chat, voz (si hay voz, confirmar si se reusa el `voice_id` fijo del org o si
  hay que resolverlo con `pc-voice-elevenlabs-agent-builder`), o varios.
- Nombre propio del agente y personalidad/frase de marca, si el cliente tiene una.
- Reglas duras del negocio (qué nunca puede afirmar, prometer o cotizar).
- Tipos de caso/reclamo reales del negocio (para el subagent de Case) y el valor
  fijo de `leadSource`/`origin` a usar (deben ser valores reales de los picklists
  `Lead.LeadSource`/`Case.Origin` — si no los sabés, preguntá cuáles usa el org en
  vez de inventar uno).
- Si esta corrida es para una demo 1:1 frente a un prospecto puntual (patrón
  Berríos: hardcodear los datos de ese cliente) o un agente genérico.

Recordá siempre, sin necesidad de preguntarlo: nunca pedir datos bancarios ni de
tarjeta, y enmascarar cualquier documento sensible si el negocio lo maneja (ver
`style-elicitation.md` punto 6).

Cierra la fase con un resumen de una línea por punto y pedí confirmación antes de
pasar a redactar contenido.

---

## Fase 3 — Contenido del Knowledge Article

Redactá el texto completo que el agente va a consultar vía `Get_article_by_number`
(catálogo, FAQ, políticas, precios si el negocio los publica) a partir de las
notas + info de la empresa de la Fase 1. Entregalo como bloque de texto claro,
listo para pegar en un Knowledge Article real.

**Regla de volumen (no negociable)**: el cupo de Knowledge Articles del org es
limitado, y un artículo flaco que responde una o dos preguntas no justifica existir.
Por eso:

- **Un solo artículo por agente** (por defecto). Todo el contenido —catálogo,
  precios, FAQ, políticas, horarios, sucursales, plazos, medios de pago, garantías,
  proceso paso a paso, glosario, objeciones comunes— va en ese único artículo, con
  secciones `##` bien tituladas. Sólo se divide en 2+ si el usuario lo pide o si el
  contenido supera el límite del campo de cuerpo del artículo; nunca "uno por tema".
- **Extenso y denso, no un esqueleto**: apuntá a cubrir de 40 a 60+ preguntas
  plausibles que un cliente real haría. Mínimo orientativo: 1.500-3.000 palabras.
  Cada ítem de catálogo con descripción, variantes, precio/rango y condiciones;
  cada política con plazos, excepciones y ejemplos; una sección de "Preguntas
  frecuentes" con 20+ pares pregunta/respuesta redactados tal como los diría el
  cliente.
- **Rellenar con contenido verosímil del rubro** cuando las notas no alcanzan
  (datos de demo coherentes con el negocio, moneda local, nada contradictorio con
  la info real del cliente). Marcar en el chat qué datos fueron inferidos para que
  el analista los ajuste.
- Antes de entregarlo, autochequeo: si el artículo se podría responder en una
  pantalla, está vacío — expandilo.

Dejá explícito: "Este contenido va en **un único** Knowledge Article nuevo en
Salesforce — una vez creado, pasame su número (`KA-...` o el número interno) para
completarlo en el script. Mientras tanto uso el placeholder `<<NUMERO_ARTICULO>>`."
Todos los subagents que consultan Knowledge usan ese mismo número.

Si el usuario ya tiene el número a mano, usalo directamente y saltate el
placeholder.

---

## Fase 4 — Plan de generación (gate)

Antes de escribir el script completo, mostrá un resumen corto de lo que se va a
generar:

| Pieza | Detalle |
|---|---|
| Agente | nombre, canal(es), tratamiento/tono |
| Subagent FAQ | qué cubre, artículo que consulta |
| Subagent Lead | qué dispara la creación, `leadSource` fijo |
| Subagent Case | tipos de caso cubiertos, `origin`/`priority` fijos |
| Escalación | mensaje de espera, si hay voz el `voice_id` a usar |

Pedí el OK explícito antes de generar el archivo completo — es un documento largo,
no conviene regenerarlo por un detalle mal interpretado.

---

## Fase 5 — Generación del Agent Script

Componé el archivo completo en este orden, usando `assets/agent-script-scaffold.txt`
como esqueleto y `references/business-subagent-patterns.md` para cada subagent de
negocio.

**Regla no negociable de formato**: el archivo entregado nunca incluye títulos
organizativos ni separadores — nada de "BLOQUE N — ...", nada de líneas de "---"
o "===". Esos existen sólo en el preámbulo de `agent-script-scaffold.txt` para
orientar la edición del template; el contenido a copiar empieza recién después
de su línea de "=" y va bloque tras bloque sin nada intercalado. Pegar un título
así en Agentforce Studio tira errores de parseo en cadena ("Unrecognized syntax",
"Unknown block") — confirmado en la corrida Glam & Co, 2026-08-25.

**Regla del bloque `language`**: `default_locale` debe ser un código base
soportado ("es", "en", "pt"...) — códigos país-específicos como "es_CL" son
rechazados por Agentforce Studio ("Invalid default_locale"). Si no hay locales
adicionales confirmados, OMITÍ la línea `additional_locales` por completo — ni
`""` ni `[]` pasan la validación del parser; sólo agregala (como lista real,
ej. `["en_US"]`) si el usuario confirmó dialectos adicionales reales.

**Regla del bloque de estilo**: la voz del agente se define **una sola vez**, con
el bloque de estilo canónico de `references/style-elicitation.md` (punto 0) ya
resuelto con el dialecto, el tratamiento y la política de emojis de la Fase 2, y
se copia **idéntico** al comienzo de `system.instructions` y del
`reasoning.instructions` de **todos** los subagents — router, `General_FAQ`, el de
Lead y el de Case. No se redacta una voz distinta por subagent ni se cambia el
tratamiento entre subagents salvo pedido explícito del usuario. Si pide un matiz
para reclamos (emoji más sobrio, sin celebración, tono más empático), es una
frase extra **dentro** del mismo bloque en el subagent de Case, no un bloque
nuevo. En `business-subagent-patterns.md` este bloque es el token
`<<VOICE_TONE_BLOCK>>`. Confirmado en la corrida Naviera Austral, 2026-09-03.

1. Bloque `system`/`config`/`access`/`variables`/`language`/`knowledge` del
   scaffold, con `system.instructions` redactado con la persona/tono de la Fase 2
   (abriendo con el bloque de estilo canónico) y `messages.welcome`/`error`
   acordes al mismo estilo.
2. `start_agent agent_router` con las reglas de ruteo hacia `General_FAQ`, el
   subagent de Lead y el subagent de Case (nombralos según el objeto real del
   negocio, no genérico) más el trío fijo de escalación.
3. Los 3 subagents de negocio, instanciados con el contenido y las reglas
   confirmadas — nunca placeholders genéricos tipo "aquí van tus reglas".
4. El trío `escalation`/`off_topic`/`ambiguous_question` **copiado literal** del
   scaffold — nunca redactado de nuevo.
5. Bloques `connection` (mensaje de escalación de la Fase 2) y `modality voice`
   sólo si hay canal de voz en alcance.

Guardá el resultado en un único archivo de texto (`.txt` o `.md`, según prefiera
el usuario) y entregalo con `SendUserFile` — es un documento largo, no conviene
pegarlo entero en el chat.

---

## Fase 6 — Prueba en vivo (siempre)

Antes de cerrar, probá el agente y mostrale al usuario la conversación posible ya
probada: guion de 8 a 10 mensajes, corrida real con `sf agent preview`, verificación
de lo que quedó en la org, limpieza y tabla "Vos escribís / El agente responde" con
las desviaciones. Procedimiento exacto en `references/live-test.md`. Si el agente solo
se entregó como texto (sin deploy), entregá igual el guion marcado "sin probar".

---

## Fase 7 — Entrega y próximos pasos

Cerrá con, en prosa corta (no un bloque de links, porque acá no hay registros de
Salesforce que linkear):

1. Recordá que el deploy es manual: crear el Knowledge Article con el contenido de
   la Fase 3, anotar su número, reemplazar `<<NUMERO_ARTICULO>>` en el script si
   quedó pendiente, y pegar el script completo en Agentforce Studio / Agent
   Builder.
2. Si el agente usa voz y todavía no se resolvió el `voice_id`, recordá que eso se
   completa con `pc-voice-elevenlabs-agent-builder`.
3. Si el cliente ya tiene datos reales de Salesforce (Account/Contact de una
   corrida de `pc-crm-salesforce-demo-sales`) y esta corrida fue un agente
   genérico, ofrecé opcionalmente regenerar la versión "demo 1:1" (patrón
   Berríos) hardcodeando esos datos reales en el subagent correspondiente.

---

## Referencias

- `references/live-test.md` — Fase 6: guion, corrida con `sf agent preview`,
  verificación, limpieza y formato del resultado.
- `assets/agent-script-scaffold.txt` — esqueleto fijo del Agent Script (variables,
  escalation/off_topic/ambiguous_question, connections, modality voice) con
  tokens `<<...>>` a completar. Q01: nunca se improvisa de nuevo por corrida.
- `references/flow-actions-catalog.md` — las 4 acciones reusables del org
  (`Get_article_by_number`, `Crear_Lead_Enriquecido[_con_Orden]`,
  `Crear_Caso_Enriquecido`, `Escalar_A_Cola_General`) con su input/output exacto.
- `references/business-subagent-patterns.md` — plantillas de los 3 subagents de
  negocio (FAQ, Lead, Case, con variante de troubleshooting guiado opcional).
- `references/style-elicitation.md` — checklist de tono, dialecto, emojis, canal,
  reglas duras y PII a resolver en la Fase 2, nunca a inventar.
