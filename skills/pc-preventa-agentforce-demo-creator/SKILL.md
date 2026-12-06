---
name: "pc-preventa-agentforce-demo-creator"
description: "Arma el agente de Agentforce para una demo comercial de ProContacto y entrega el documento listo para cargar campo por campo en el lienzo del Agentforce Builder nuevo: subagentes con sus instrucciones, acciones, artículos de Knowledge con data real del cliente, registros a crear en el org, guion de la demo y utterances de prueba. Activar SIEMPRE con \"armemos la demo de Agentforce para [cliente]\", \"necesito un agente de WhatsApp para la demo\", \"ármame el agente que agende turnos\", \"diseñá los subagentes\", \"tengo demo de Agentforce con [cliente]\", \"build the Agentforce demo agent\". También proactivamente cuando alguien describa una conversación que un agente debería resolver frente a un cliente o comparta el sitio de una cuenta para modelar un asistente. NO cubre demos de Sales Cloud ni Marketing Cloud (pc-preventa-salescloud-demo-creator / pc-preventa-marketingcloud-demo-creator), aunque la demo combine ambas. ES/EN."
---

# Demos de Agentforce — ProContacto

Esta skill arma el agente conversacional de una demo comercial: la arquitectura de subagentes, sus instrucciones, las acciones, los artículos de Knowledge con la data del cliente y todo lo que hay que dejar cargado en el org antes de la reunión.

El entregable es **un documento .md** que el preventa va cargando campo por campo en el lienzo de Agentforce Builder. No es un deck ni un diseño teórico: es la configuración lista para pegar.

---

## Lo primero: estamos en el Agentforce nuevo

El vocabulario importa porque determina qué campos existen en la pantalla.

| Modelo viejo (no usar) | Modelo nuevo (usar) |
|---|---|
| Topics | **Subagentes** |
| Classification Description + Scope como campos separados | Un solo campo **Description** del subagente, que es lo que lee el router |
| Instrucciones cargadas de a una, numeradas | Un **bloque continuo** de instrucciones por subagente |
| Agent Actions globales, duplicadas cuando hace falta un valor fijo distinto | **Una acción** invocada por cada subagente con su propio `with parametro = "valor"` |
| Atomic/Reference Action Type | `target: "flow://Nombre_Del_Flow"` |

Si te encontrás escribiendo "Classification Description" o "Scope", te fuiste al builder viejo. Volvé.

El lenguaje de configuración se llama **Agentforce Script**. Conocerlo importa aunque el entregable sea campo por campo, porque la estructura del script *es* la estructura del lienzo: cada bloque del script corresponde a un panel de la pantalla.

### Anatomía del script

```
system:              → panel del agente: instrucciones + welcome + error
config:              → settings: label, developer_name, template, description
access:              → usuario de agente del org
language:            → locale por defecto y adicionales
variables:           → variables linked del canal (EndUserId, RoutableId, ContactId...)
start_agent:         → el nodo router del lienzo
subagent X:          → cada nodo de negocio
    label
    description      → lo que lee el router para clasificar
    reasoning:
        instructions → el bloque de instrucciones
        actions      → qué acciones invoca y con qué valores
    actions:         → definición de cada acción con inputs y outputs
connection:          → messaging / customer_web_client, mensaje de escalamiento
modality voice:      → solo si la demo es de voz
```

Los subagentes `escalation`, `off_topic` y `ambiguous_question` vienen con el template `SvcCopilotTmpl__AgentforceServiceAgent`. No los diseñes de cero: reusá el texto estándar y agregales, como mucho, una línea propia del rubro.

Las acciones se definen así, y las descripciones de cada parámetro son parte del producto, no comentarios: **son lo que lee el modelo para decidir qué mandar.**

```
Nombre_Accion:
    label: "Nombre visible"
    description: "Qué hace y cuándo usarla."
    target: "flow://Nombre_Del_Flow"
    inputs:
        parametro: string
            label: "parametro"
            description: "Qué valor poner, con ejemplo exacto si el formato importa."
            is_required: True
    outputs:
        resultado: string
            label: "resultado"
            description: "Qué es y qué hacer con esto."
            is_displayable: False      → si True, se le muestra al usuario final
            filter_from_agent: False   → si True, el modelo no lo ve (datos internos)
```

---

## Convenciones de ProContacto (las aprendimos a los golpes)

**El entregable es campo por campo, no un volcado de script.** El preventa carga en el lienzo. Un bloque gigante de Agentforce Script no se usa en la práctica: no se puede pegar por partes y obliga a leer sintaxis para encontrar el texto. Entregá cada campo con su encabezado ("Description del subagente X", "Instructions del subagente X") y su bloque de texto listo para copiar.

**Sin variables. Los IDs van hardcodeados en las instrucciones.** Una variable de agente es más elegante, pero cuando algo falla en vivo hay que abrir el panel de variables, verificar el binding y adivinar si el valor llegó. Con el Id escrito en la instrucción, lo que ves es lo que se ejecuta. En una demo eso vale más que la elegancia.

**Emojis siempre, a criterio del agente.** No los raciones ni los prohíbas por contexto: el agente elige cuáles y cuántos según de qué se está hablando. Da mucho mejor en pantalla que un agente pulcro y seco, y es lo primero que nota el cliente.

**No le impongas longitud ni formato a las respuestas.** El instinto es escribir "responde en máximo 4 o 5 líneas, mensajes cortos". Es un error: achica el agente y lo hace ver pobre justo en la pantalla donde el cliente lo está evaluando. El modelo formatea mejor que nosotros si lo dejamos — negritas, viñetas, saltos, listas numeradas, lo que la respuesta pida. Decile *qué* tiene que comunicar y con qué estructura lógica (primero general, después el caso puntual), y dejale a él cómo se ve. Si hay que decir algo sobre formato, que sea permisivo: "usá el formato que haga la respuesta más clara y fácil de leer en el canal".

**El cliente se reconoce por el número de teléfono, pero eso se narra.** El Contact va hardcodeado. En el discurso decís "el agente ya sabe quién es porque lo identificó por el número de WhatsApp". Si el org tiene el MessagingEndUser bien mapeado, se puede hacer real cambiando el Id por `@variables.ContactId`, pero eso es decisión del preventa y va como nota, no como default.

**Toda la data de la demo vive en artículos de Knowledge, nunca en las instrucciones.** Así se cambia la demo sin tocar el agente, y —lo más importante— se puede **abrir el artículo en pantalla durante la reunión** para mostrar de dónde sale cada respuesta. Ese momento es el que convence: demuestra que no está alucinando.

**Reusar flows antes que crear.** La mayoría de las demos no necesitan un Flow nuevo.

---

## Antes de escribir nada: preguntá

Usá AskUserQuestion. Sin estas respuestas vas a inventar la mitad.

1. **Cliente e industria** — y el sitio web, que vas a necesitar.
2. **Canal** — WhatsApp, web chat, voz. Define qué formato tiene sentido y si hace falta el bloque `modality voice` (la voz sí necesita respuestas más breves y sin markdown, porque se leen en voz alta).
3. **Qué tiene que resolver el agente** — típicamente dos cosas: responder consultas (FAQ) y ejecutar algo (agendar, crear un caso, consultar un pedido). Una demo con más de tres subagentes de negocio se vuelve difícil de contar en 6 minutos.
4. **De dónde sale la data** — artículo de Knowledge hardcodeado (lo más común y lo más robusto), un flow que ya existe, o uno nuevo.
5. **Si escribe en Salesforce, qué objeto** — Event, Case, Lead, Order, un custom.
6. **Tono y país** — neutro latinoamericano, voseo argentino, tuteo mexicano. Mirá cómo comunica la marca en su propio sitio y proponé eso.

---

## Paso 1 — Investigá al cliente de verdad

Antes de escribir los artículos, leé el sitio del cliente: productos y servicios con sus nombres reales, proceso, sedes y direcciones, equipo, horarios, política de precios, sus propias FAQ, trayectoria y números que usan para venderse.

Esto no es decoración. Un artículo con el vocabulario real de la marca hace que el cliente se reconozca y deja de discutir el ejemplo para empezar a discutir su negocio. Un artículo genérico hace lo contrario.

**Cuidado con los nombres propios.** Si usás los profesionales, vendedores o sucursales reales que el cliente publica, la demo se siente suya — pero les estás inventando disponibilidad a personas reales frente a ellos mismos. Usalos si querés ese efecto, y dejá anotado en el entregable cómo cambiarlos por genéricos en un minuto. Que la decisión sea explícita, no un descuido.

---

## Paso 2 — Diseñá la arquitectura

```
agent_router (start_agent)
├── FAQ_<Cliente>              → responde desde el artículo de contenido
├── <Accion>_<Objeto>          → el subagente transaccional, el que hace la demo memorable
├── escalation                 → del template
├── off_topic                  → del template
└── ambiguous_question         → del template
```

El **Description** de cada subagente es lo que usa el router para clasificar. Escribilo enumerando **intenciones del usuario**, no procedimientos: "responde en qué consiste X, cuánto dura Y, qué pasa si Z". El router no lee las instrucciones, solo esto.

El **scope** —lo que el subagente no hace— va dentro de las instrucciones, en una línea seca: "no cancela ni reprograma, no cotiza, no diagnostica".

---

## Paso 3 — Escribí los artículos de Knowledge

Casi siempre son dos, y cumplen funciones distintas.

**Artículo de contenido (FAQ).** Todo lo que el agente puede explicar: qué es cada servicio, cómo es el proceso paso a paso, qué incluye, cuidados o condiciones, qué no se responde por chat (típicamente precios), sedes y horarios, y cuándo hay que derivar sí o sí a una persona. Sale casi entero de la investigación del paso 1. Escribilo para que sea presentable en pantalla: títulos en mayúscula, secciones cortas, sin markdown raro.

Escribí el artículo **completo y detallado**. Es la materia prima del agente: si el artículo es pobre, las respuestas van a ser pobres por más buenas que sean las instrucciones. Y como parte de la demo es abrirlo en pantalla, la densidad juega a favor.

**Artículo de datos volátiles.** La agenda de turnos, el listado de pedidos del cliente, el stock, lo que la demo tenga que "consultar". Empezá con un encabezado que le diga al agente cómo usarlo:

```
COMO USAR ESTE ARTICULO
Esta es la agenda oficial vigente. Solo se pueden ofrecer los dias, horarios y
sedes que figuran aca. Si el cliente pide algo que no esta en esta lista, no se
le ofrece una alternativa inventada: se le ofrece que lo contacte su asesor.
```

Y terminá con las indicaciones que el agente debe dar al confirmar. Marcá en el entregable, bien visible, que **este artículo hay que actualizarlo antes de cada demo**: es el error número uno, el agente ofreciendo turnos de la semana pasada.

---

## Paso 4 — Escribí las instrucciones de los subagentes

Patrones que funcionan, en orden de importancia:

**Recuperar antes de responder.** "Para responder DEBES ejecutar primero {!@actions.Get_article_by_number} con el número de artículo 000001470. No respondas nunca de memoria ni con conocimiento propio. Responde únicamente con la información que devuelva esa acción." Sin esto el modelo improvisa y la demo se cae en la primera pregunta específica.

**Primero general, después para el cliente.** Es el patrón que hace que se note la personalización:

```
1. Primero da la regla o el procedimiento general, tal como esta en el articulo.
2. Despues aterrizalo al caso de <Nombre>, introduciendolo con "En tu caso, <Nombre>:".
Si la respuesta es igual para todos y no hay nada que personalizar, no fuerces
la segunda parte.
```

Seguido del contexto del cliente hardcodeado: qué contrató, en qué etapa está, qué le toca ahora, quién lo atiende.

Fijate que esto define la **estructura lógica** de la respuesta, no su longitud ni su maquetado. Esa es la distinción que hay que mantener en todas las instrucciones: decile qué decir y en qué orden, no cuántas líneas ni con qué viñetas.

**El subagente transaccional va por pasos numerados.** PASO 1 definir qué necesita, PASO 2 recuperar la data, PASO 3 presentar las opciones, PASO 4 resumir y pedir confirmación explícita, PASO 5 verificar que no haya duplicado releyendo la conversación, PASO 6 ejecutar la acción, PASO 7 confirmar con el código que devolvió.

En el paso de presentar opciones, lo que importa es **cuántas** ofrecer, no cómo se ven: más de cuatro alternativas paraliza a cualquiera. Decí "presentá hasta 4 opciones, cada una con día, hora, profesional y sede, de la forma más clara posible" y dejale el armado.

**Nunca confirmar éxito si la acción falló.** "Si la acción devuelve error o no devuelve éxito, NO inventes que quedó agendado: pedí disculpas, decí que no pudiste completar la reserva en el sistema y derivá a escalation." Es la instrucción que salva la demo cuando algo se rompe: en lugar de una mentira en pantalla, un escalamiento elegante.

**Los formatos que el modelo tiende a errar, con ejemplo exacto.** Fechas sobre todo: "en formato ISO 8601 con zona horaria, exactamente así: 2026-10-01T10:30:00-03:00. No uses otro formato, texto libre ni fechas relativas." Esto es rigidez sobre *datos que viajan a un Flow*, no sobre texto que lee una persona — ahí sí conviene ser estricto.

**Cuándo escalar, enumerado.** El cliente lo pide, está molesto, hay urgencia, quiere cancelar o modificar algo existente, o no lograste cerrar después de dos intentos.

**Los límites duros del rubro.** Salud: no diagnostica, no indica medicación, no interpreta síntomas ni fotos, y ante señal de alarma escala sin dar ninguna indicación. Financiero: no confirma aprobaciones ni montos. Transporte: no garantiza horarios. Retail: no promete stock ni fechas de entrega. Estos límites son los que hacen que el cliente confíe en mostrarlo.

**Nunca mencionar la maquinaria.** "Nunca menciones subagentes, acciones, flujos, artículos ni números de artículo. Para el cliente, simplemente sabés la respuesta."

---

## Paso 5 — Las acciones

**`Get_article_by_number`** ya existe en los orgs de demo y es el caballito de batalla. Una sola definición, invocada por cada subagente con su artículo:

```
actions:
    Get_article_by_number: @actions.Get_article_by_number
        with articleNumber = "000001470"
```

La descripción del input tiene que cerrarle la puerta al modelo: "Este valor NO se le pregunta al usuario ni se infiere: cada subagente tiene un número de artículo fijo indicado en sus instrucciones y debes usar exactamente ese."

El output va con `is_displayable: False` — el artículo crudo nunca se le muestra al usuario final.

**La acción de escritura** (crear el Event, el Case, el Lead). Sus outputs conviene separarlos:

| Output | is_displayable | filter_from_agent | Por qué |
|---|---|---|---|
| `isSuccess` | False | False | El modelo lo necesita para decidir si confirma o escala |
| `confirmationCode` | **True** | False | Es lo único técnico que se le dice al cliente |
| `eventId` | False | **True** | Ruido interno, que el modelo ni lo vea |
| `errorMessage` | False | **True** | Nunca se le muestra al usuario final |

---

## Paso 6 — Flows: reusar antes que crear

Empezá preguntando qué hay en el org. En los orgs de demo suele estar `Get_article_by_number`, algún flow de escalamiento a cola (`Escalar_A_Cola_General`), y flows de creación de Case de demos anteriores. Con eso solo ya se arman demos completas.

Necesitás uno nuevo cuando la demo escribe en un objeto que ningún flow existente cubre. En ese caso, generá un **prompt aparte para Claude Code**, no el XML acá. Y pedilo **genérico y reutilizable**, sin nada del cliente adentro: el próximo `Crear_Evento_Agentforce` sirve para la demo siguiente.

El prompt tiene que incluir, sí o sí:

- Que quien invoca el Flow es un LLM, y qué implica: las fechas llegan como texto y a veces mal.
- **Validación y conversión de fecha** con ISO 8601 y offset, y una **validación de cordura**: si la fecha resultante quedó en el pasado o a más de un año, no crear nada. Atrapa el caso clásico del modelo alucinando el año.
- **Fault path obligatorio** en el Create Records, devolviendo `isSuccess = false` y un `errorMessage` corto en español, sin stack traces.
- **Cero dependencias de metadata custom**: tiene que desplegar en un org limpio. Un código de confirmación se arma con los últimos 6 caracteres del Id, no con un Auto Number.
- Descripciones escritas en cada variable de entrada y salida, porque son las que después lee el agente.
- Entregables: el `.flow-meta.xml`, un README con la tabla de parámetros, y casos de prueba manuales que cubran el camino feliz más los errores (fecha inválida, fecha pasada, Id inexistente, campo requerido vacío).

---

## Estructura del entregable

Un solo archivo .md con este esqueleto. Los anexos no son relleno: son lo que hace que la demo no se caiga.

```
# <Cliente> — Agente de <canal> · Agentforce

Alcance de la demo en dos líneas.

## Orden de carga
   Numerado, con las dependencias explícitas.

## 1. Datos generales del agente
   Instructions (system) · Welcome · Error · Escalation message
   Settings: label, developer name, template, locale, description

## 2. Nodo router
   Label · Description · Instructions · transiciones a dibujar

## 3..N. Un bloque por subagente
   Label · Description · Instructions · acciones asignadas

## Acciones
   Label · target · description · cada input y output con su descripción

## Placeholders a reemplazar
   Tabla: placeholder | dónde aparece | por qué reemplazarlo

## Anexo A — Artículo de Knowledge de contenido
## Anexo B — Artículo de Knowledge de datos (con el aviso de actualizar fechas)
## Anexo C — Registros a crear en el org
   El Contact/Account de la demo, y los registros históricos opcionales que
   hacen que el cierre se vea bien.
## Anexo D — Guion de la demo
   Tabla: qué decís vos | qué escribe el cliente | qué mostrar
## Anexo E — Utterances de prueba
   Tres grupos: deben funcionar / deben escalar / deben rebotar o negarse.
## Anexo F — Las tres cosas que rompen esta demo

Fuentes: los links del sitio del cliente que usaste para los artículos.
```

El **Anexo C** casi siempre incluye un truco que vale la pena: crear a mano dos o tres registros históricos sobre el Contact (turnos pasados, pedidos anteriores). Cuando al final abrís la ficha en Salesforce, se ve el historial completo con lo que el agente acaba de crear arriba de todo. Ese es el momento que cierra la demo.

El **Anexo E** necesita los tres grupos. Los que deben escalar y los que deben rebotar son los que el cliente va a probar apenas le des el teléfono, y son los que demuestran que el agente tiene límites.

---

## Cosas que ya nos pasaron

**Armarlo con la lógica del builder viejo.** Topics, Classification Description, Scope, instrucciones numeradas de a una. No entra en la pantalla nueva y hay que rehacerlo. Chequealo antes de entregar.

**Entregar el script completo en vez de campo por campo.** No se usa. El preventa carga en el lienzo.

**Pedirle mensajes cortos.** El agente contesta en tres líneas secas y se ve más pobre de lo que es. Dejale la longitud y el formato a él.

**Duplicar la acción de Knowledge.** Era necesario en el builder viejo porque no dejaba pasar un valor distinto por topic. En el nuevo no: una acción, cada subagente la invoca con su `with articleNumber`.

**Fechas viejas en el artículo de disponibilidad.** El agente ofrece turnos del pasado, o el Flow los rechaza por la validación de rango. Revisalo el día anterior, siempre.

**El Id del Contact de 15 dígitos en lugar de 18.** El registro se crea sin vincular y el cierre de la demo no muestra nada.

