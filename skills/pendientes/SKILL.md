---
name: pendientes
description: Lee y actualiza el canvas de Slack "Updates y pendientes" de ProContacto. Usar cuando el usuario escriba /pendientes, pida ver, agregar, tachar, cambiar de estado o reordenar pendientes, o diga "anotá en pendientes", "qué tengo pendiente", "actualizá el canvas de pendientes".
---

# /pendientes

Gestiona el canvas de Slack **Updates y pendientes**.

- Canvas ID: `F0C4J06PSLE`
- URL: https://procontacto.slack.com/docs/T02RYSAGANS/F0C4J06PSLE

## Herramientas

Cargar con ToolSearch si están diferidas: `slack_read_canvas`, `slack_update_canvas`.

## Flujo

1. **Siempre leer primero** con `slack_read_canvas` (canvas_id `F0C4J06PSLE`). Los `section_id` cambian después de cada update; nunca reusar IDs de una lectura anterior.
2. Sin argumentos: mostrar los pendientes en un resumen corto, separando abiertos de tachados (`~~texto~~`) y destacando los de la tabla de estado (Pendiente / Casi).
3. Con un pedido de cambio, editar solo la sección afectada con `slack_update_canvas`:
   - Agregar ítem: `append` sobre la sección de la lista del cliente/tema correspondiente, o un bullet nuevo en la lista.
   - Tachar/completar: `replace` de la sección de la lista con el ítem envuelto en `~~...~~`.
   - Cambiar estado en la tabla: `replace` de la sección de la tabla completa, preservando filas y columnas.
   - Cliente nuevo: nuevo bullet de primer nivel con sus sub-bullets.
   - Comentarios/notas nuevas: van **al principio** del canvas, justo debajo del título `# Updates y pendientes` y antes de la tabla. Usar `prepend` sobre la sección de la tabla (nunca sobre el título). Formato: una línea corta, con fecha `![](slack_date:YYYY-MM-DD)` al inicio y el autor entre paréntesis, p. ej. `![](slack_date:2026-10-21) Comentario (Fla)`.
   - Los pendientes van **numerados** (`1.`, `2.`, …) en una lista numerada; los pendientes nuevos se agregan al principio de la lista y la numeración se renumera de corrido. Los comentarios sueltos no se numeran.
4. Devolver el `canvas_url` al terminar y decir en una línea qué cambió.

## Estructura actual del canvas

- Título `# Updates y pendientes`.
- Tabla de 3 columnas: tarea, responsable (mención `<@U...>`), estado.
- Lista anidada por cliente/demo (Café Cabrales, Dartel, Sanatorios Delta, Radio Victoria…), cada sub-ítem con responsable entre paréntesis, p. ej. `(Fla)`, `(Mati)`. Lo hecho va tachado.
- Un archivo adjunto al final (no tocarlo).

## Reglas

- Respetar el formato existente: responsables entre paréntesis, tachado para lo hecho, mismo idioma (español rioplatense, sin tildes forzadas si el canvas no las usa).
- Preservar las menciones de usuario tal cual (`<@U09NPBW09AM>` es Flavio).
- No borrar ni reordenar contenido que el usuario no pidió tocar.
- Si el pedido es ambiguo (¿en qué cliente va?, ¿a quién se asigna?), preguntar antes de escribir.
- Es un canvas compartido: editar solo lo pedido y nunca borrar secciones sin confirmación.
