# Checklist de tono y voz

Cada uno de los 14 scripts reales tiene una identidad de voz completamente distinta
— no hay un "tono default" razonable para copiar. Antes de redactar
`system.instructions` y las `reasoning.instructions` de cada subagent, resolvé
estos puntos con el usuario (agrupados en una sola tanda de preguntas, Fase 2 del
SKILL.md). No completes ninguno con un valor inventado.

## 0. Bloque de estilo canónico (se completa, no se reinventa)

La voz del agente se declara en un bloque de estilo corto que se repite
**idéntico** al comienzo de `system.instructions` y del `reasoning.instructions`
de **cada** subagent (router, `General_FAQ`, Lead, Case). No se redacta una voz
distinta por subagent, ni se cambia el tratamiento entre subagents, salvo pedido
explícito del usuario. Si el trato o los emojis cambian en reclamos, es un matiz
*dentro* del mismo bloque en el subagent de Case, no un bloque nuevo.

Plantilla base — adaptá dialecto (punto 1), tratamiento (punto 1) y política de
emojis (punto 2); mantené la forma. Los verbos concuerdan con el tratamiento
elegido: "tú" → "usas" / "adáptate"; "vos" → "usás" / "adaptate"; "usted" →
"usa" / "adáptese". No mezclar (un bloque con "trato de tú" no lleva "usás").

    Estilo: <<dialecto: español de Chile / de México / rioplatense / neutro...>>,
    trato de "<<tú / vos / usted>>", cálido, claro y resolutivo. Mensajes
    amigables. En canales de texto <<usas/usás/usa>> *negrita* para lo importante y
    _cursiva_ para aclaraciones. <<política de emojis resuelta — ver punto 2>>. Sé
    creativo y <<adáptate/adaptate/adáptese>> al contexto del mensaje.

Ejemplo resuelto, el que se usa por defecto (Kupos — WhatsApp + voz, español de
Chile, trato de "tú", 2026-09-03):

    Estilo: español de Chile, trato de "tú", cálido, claro y resolutivo. Mensajes
    amigables. En canales de texto usas *negrita* para lo importante y _cursiva_
    para aclaraciones. Usa por lo menos un emoji en cada mensaje, no uses solo
    caritas felices, sé creativo y adáptate al contexto del mensaje.

En `business-subagent-patterns.md` este bloque es el token `<<VOICE_TONE_BLOCK>>`
y abre los 3 subagents de negocio.

## 1. Tratamiento y dialecto

- ¿Tú, vos, o usted? (varió entre Telectronica/Berríos = tú/vos chileno-argentino,
  Asocebú = usted colombiano, Dumascat = vos).
- `default_locale` (`es`, `es_MX`, `es_AR`...) y si hay `additional_locales`
  (varios ejemplos suman `en_GB`/`en_US`/`pt_BR` para clientes que puedan escribir
  en otro idioma).

## 2. Emojis

Nunca "usá emojis" a secas. Hay dos formas válidas; escribí la elegida dentro del
bloque de estilo canónico (punto 0).

**Forma (b) — al menos uno, libre y contextual. Es el default.** "Usa por lo menos
un emoji en cada mensaje, no uses solo caritas felices, sé creativo y adáptate al
contexto del mensaje." Sin categorías fijas ni tope, sin límite de largo de
mensaje. Ratificada en Naviera Austral y Kupos (2026-09-03). Usar esta salvo que
el cliente pida explícitamente un estilo más contenido.

**Forma (a) — máximo + categorías fijas. Sólo si el cliente lo pide.** Es el
patrón de varios de los 14 scripts viejos: mapean categorías de contenido a emojis
específicos (saludo, producto, urgencia, escalación...) y fijan un máximo por
mensaje (1, 2-3, o 2-5 según el canal). Si el cliente la pide, resolvé con él:
- ¿Cuántos emojis por mensaje como máximo?
- ¿Alguna categoría de contenido con su propio emoji fijo? (dar 3-4 ejemplos del
  negocio: producto, urgencia, confirmación, contacto)

En **ambas formas**, resolvé el matiz para momentos sensibles (reclamo,
frustración, seguridad): en (a) se atenúa a 0-1 emoji sobrio; en (b) se pide un
emoji sobrio y pertinente (ancla, salvavidas, reloj), nunca una carita feliz ni
una celebración. Todos los ejemplos con subagent de reclamo aplican esta bajada.

## 3. Canal y formato

- ¿WhatsApp, webchat, voz, o varios? Si es WhatsApp: aplicar `*negrita*` /
  `_cursiva_`, mensajes cortos (la mayoría usa ≤5-7 líneas), un emoji por ítem de
  lista (visto en Berríos/Granix/Dipisa).
- Si incluye voz: confirmar si se reusa el `voice_id` fijo del org
  (`UgBBYS2sOqTuMpoF3BR0`, ElevenLabs) o si el usuario quiere una voz distinta —
  en ese caso, esto se resuelve junto con `pc-voice-elevenlabs-agent-builder`, no
  se inventa un `voice_id` acá.

## 4. Personalidad / identidad de marca

- ¿El agente habla como parte del equipo ("nosotros", primera persona plural — regla
  fuerte de Telectronica) o como un asistente externo que habla *de* la empresa?
- ¿Nombre propio del agente? (Berri, Mel, Dumito, Cebúbot — casi todos los
  ejemplos le ponen nombre; a veces el negocio no lo pide).
- Frase/promesa de marca a repetir si existe (p. ej. "En Berríos te acompañamos en
  cada paso").

## 5. Reglas duras (hard limits)

Cuáles de estas aplican — no asumir todas, preguntar cuáles corresponden al
negocio real:
- Nunca dar precios exactos / sólo un especialista cotiza.
- Nunca prometer plazos de entrega, reparación o resolución.
- Nunca comprometer condiciones de pago, crédito o devolución.
- Nunca dar por aprobado/garantizado algo que dependa de una revisión humana
  (afiliación, financiamiento, garantía).
- Temas explícitamente fuera de alcance (RRHH, legales, Canal de Denuncias, temas
  institucionales) y a qué canal derivarlos.

## 6. Datos personales / PII

- ¿Hay algún dato sensible que nunca haya que repetir completo (DNI, pasaporte,
  tarjeta)? Si sí, aplicar el enmascarado visto en Dumascat (mostrar sólo los
  últimos 3 dígitos precedidos de `***`).
- Confirmar que el agente nunca pida datos bancarios, de tarjeta ni credenciales —
  esto es una regla fija en todos los ejemplos, se incluye siempre sin preguntar.

## 7. Personalización de UN cliente puntual (demo 1:1) vs. genérico

Si esta corrida es para una demo frente a un prospecto puntual (no un agente
genérico), preguntar si conviene el patrón Berríos: hardcodear los datos de ESE
cliente (nombre, producto/vehículo/cuenta, historial breve) directo en el
`reasoning.instructions` del subagent, para que el agente ya "lo conozca" desde el
primer mensaje — mucho más efectivo en vivo que una búsqueda genérica. Esto es
distinto del anti-patrón de Extrusiones (datos ficticios de *todo un portafolio*
inventados como respuesta canned): acá se trata de UN dato real y confirmado por
el usuario, no un catálogo inventado.
