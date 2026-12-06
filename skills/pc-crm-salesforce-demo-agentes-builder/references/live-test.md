# Prueba en vivo del agente (Fase 6)

Se hace **siempre** al final, cuando el agente quedó desplegado como draft en la org
(AiAuthoringBundle). Si el script solo se entregó como texto para pegar a mano, no hay
nada que correr: se entrega igual el guion de conversación, marcado "sin probar".

## 1. Guion de conversación

Escribí 8 a 10 mensajes como los tipearía una persona real: sin tildes a veces, con
"Sii", "q", mensajes largos con varios datos juntos. Si el usuario pegó su propio guion,
usá ese tal cual. El guion tiene que recorrer: saludo, necesidad, comparación, una
pregunta de precio/límite (para ver que el agente escala o deriva bien), pedido de
fecha, datos de contacto y confirmación. Si hay una agenda con fechas hardcodeadas,
pedí en el guion un día que exista en esa agenda.

## 2. Correrlo (PowerShell, no bash)

```powershell
$o = "<alias org>"; $b = "<DeveloperName del bundle>"
sf agent preview start -o $o --authoring-bundle $b --use-live-actions --json   # guarda result.sessionId
sf agent preview send  -o $o --session-id $S --authoring-bundle $b --utterance "<msg>" --json
sf agent preview end   -o $o --session-id $S --authoring-bundle $b
```

- Corré siempre desde la carpeta del proyecto SFDX donde está el bundle.
- **`-o` es obligatorio en `send`**; sin él da "Session not found".
- Desde bash falla a veces ("C:\Program no se reconoce"); usá PowerShell.
- Leé la respuesta en `result.messages[-1].message`.
- `start` no muestra el `messages.welcome`: se valida a mano que sea coherente con el
  primer mensaje del guion.
- `--use-live-actions` crea registros reales: avisá al usuario antes de correr.

## 3. Verificar contra la org

Con el código de confirmación que devolvió el agente, consultá y comprobá:
- Lead/Case/Event existen y tienen los campos llenos (nombre, email, teléfono, modelo,
  fuente, notas).
- La **hora del Event** coincide con la que dijo el agente (convertir a hora local del
  país; un offset hardcodeado de otro país ya mostró una diferencia de 3 horas).
- La fecha ofrecida existe en la agenda y no está vencida; avisá hasta cuándo alcanza.

## 4. Limpiar

Borrá los registros de prueba creados (Event antes que Lead) y decilo. Nunca toques
flows ni metadata compartida para arreglar una desviación: reportala.

## 5. Mostrar el resultado

Tabla `Vos escribís | El agente responde` con la respuesta real (resumida si es larga),
y debajo:
- Qué quedó en Salesforce y que se borró.
- **Desviaciones** respecto de lo esperado (pregunta repetida, paso de confirmación
  salteado, hora corrida, precio dado por error).
- Aclaración: es una corrida del modelo, no determinista; "probado una vez", no
  garantizado. Dejar el guion para repetirlo.
