---
name: pc-crm-salesforce-demos-campos
metadata:
  version: 0.1.0
  last_modified: 2026-09-02
description: >
  Crea rápido campos custom en Salesforce para escenarios de demo/POC — campos de
  Texto o Número que se suman a un objeto para completar la demo. Activar cuando
  el usuario diga "crea estos campos para la demo", "suma un campo de texto a
  Lead", "necesito campos custom en Opportunity para el escenario", "agrega un
  campo custom a Account", "arma los campos de la demo", o pase una lista o una
  imagen del asistente de Setup con campos para un org de demo. Deriva el API
  name, valida objeto y duplicados contra el schema real, genera el
  .field-meta.xml, resuelve la FLS con un
  Permission Set, suma el campo a los layouts y despliega con sf CLI tras
  confirmación. NO es para Diccionario de Datos, governance de nombres, PII ni
  matriz de Record Types (eso es pc-crm-salesforce-field-creator), ni para mapear
  campos a Data Cloud (pc-crm-salesforce-demos-segmentos). Por defecto corre
  contra el org demos2026. Funciona en español e inglés.
---

<!-- Changelog
0.1.0 (2026-09-02): Primera versión. El nombre lo forzó el usuario fuera de la convención del skill-manager (el último token `campos` no es una acción válida de la fórmula) para alinearlo con la familia pc-crm-salesforce-demos-*. Alcance derivado del proceso real del usuario — asistente "Nuevo campo personalizado" de Setup, 4 pasos, tipo Texto/Número: este skill reproduce ese proceso por Metadata API + sf CLI en vez de clickear Setup.
-->

# SF Demos — Campos

Suma campos custom a un objeto de Salesforce para que un escenario de demo se vea
completo, sin la ceremonia de `pc-crm-salesforce-field-creator`. Optimizado para
tandas chicas de campos de **Texto** o **Número** (el 90 % de los casos de demo);
soporta también picklist, checkbox, fecha y algunos más.

Este skill **escribe metadata en Salesforce** — `CustomField`, `PermissionSet`
(FLS) y, opcionalmente, `Layout`. Sigue el contrato de escritura de
`references/write-map.md`: gate pre-write en la Fase 3, verificación post-write en
la Fase 6, sin excepciones. Nunca inventa el API name de un objeto ni valores de
picklist: todo se resuelve contra el schema real del org.

## Cuándo NO usar este skill

- Hay un **Diccionario de Datos** formal, análisis de PII, governance de nombres
  en inglés, o matriz de Record Types / FLS por perfil → `pc-crm-salesforce-field-creator`.
- Los campos tienen que **llegar a Data Cloud para un segmento** →
  `pc-crm-salesforce-demos-segmentos`.
- Es **un cambio puntual sobre metadata compartida sensible de un proyecto vivo**
  (no un org de demo) → frena y confirma el alcance con el usuario antes de tocar nada.

---

## Fase 1 — Qué campos

Pide la lista de campos a crear: texto pegado, imagen del asistente de Setup, o
dictado en el chat. Por cada campo:

| Dato | Default si no lo dan |
|---|---|
| **Label** (etiqueta) | — (obligatorio) |
| **Tipo** | `Text` |
| **Objeto** | — (obligatorio; pregunta una sola vez si toda la tanda va al mismo) |
| Longitud (solo `Text`) | `255` |
| Precisión / escala (solo `Number`) | `18` / `0` |
| Requerido / Único / Id externo | `false` los tres |
| Descripción / Texto de ayuda | vacío |
| Valor predeterminado | ninguno |

Tipos soportados y su XML en `references/field-types.md`. Prioriza `Text` y
`Number`; para el resto sigue esa referencia y pide los datos extra (valores de
picklist, objeto relacionado de un lookup, definición de fórmula).

Agrupa todo lo que falte en **un solo mensaje** — no vayas campo por campo. Cierra
la fase con una tabla de lo que entendiste y pasa a la Fase 2.

---

## Fase 2 — Org y schema (real, nunca inventado)

1. **Org**: confirma en qué org conectada corre (`sf org list`). Default de
   referencia: **`demos2026`** — confírmalo igual, nunca lo asumas
   (`references/sf-cli-patterns.md` sección 1).
2. **El objeto existe**: por cada objeto destino, verifícalo con una consulta
   liviana a `EntityDefinition` — **no uses `sf sobject describe`**
   (`references/sf-cli-patterns.md` sección 2). Si no existe, avisa y pide el API
   name correcto.
3. **Duplicados**: por cada objeto, una consulta a `FieldDefinition` con los API
   names ya derivados (Fase 3) para ver si alguno existe. Si existe, muéstralo y
   pregunta si se reusa, se renombra o se omite — no lo pises.
4. **Picklists**: si un campo es picklist y tiene que alinear con valores
   existentes, trae los valores reales del campo de referencia
   (`references/sf-cli-patterns.md` sección 3). No inventes valores.

Cachea lo que consultes — no consultes el mismo objeto dos veces.

---

## Fase 3 — API names + plan de escritura (gate pre-write, bloqueante)

Deriva el API name de cada label con `scripts/derive_api_name.py` (reglas en
`references/api-name-rules.md`): espacios y no-alfanuméricos → `_`, repetidos
colapsados, se recorta, se conserva la capitalización del label, sufijo `__c`,
máximo 40 caracteres. Rechaza labels que deriven en un genérico (`campo1`,
`test`, `dato`) o en un nombre que ya exista.

Presenta **una tabla** con todo lo que se va a escribir y espera un "sí" explícito:

| Label | API name | Tipo | Objeto | Layouts a tocar | Permission Set |
|---|---|---|---|---|---|
| Marca trade-in | `Marca_trade_in__c` | Text(255) | Lead | AutoIDO - Lead, Lead Layout, SDO - Lead… | `PC_Demos_Campos` |

Aclara explícitamente estas tres diferencias contra el asistente de Setup — que
las resuelve solo, y el deploy por metadata **no**:

- **FLS**: el deploy por metadata deja el campo **oculto para todos los perfiles**.
  Este skill lo resuelve agregando `fieldPermissions` a un **Permission Set**
  (default `PC_Demos_Campos`, configurable) que se asigna al usuario que corre. No
  toca perfiles. Si el usuario quiere el efecto "visible para todos", que lo diga
  y se listan los perfiles a incluir (`references/fls-and-layouts.md`).
- **Page layouts**: el asistente tilda todos; acá se replica agregando el campo a
  **todos los layouts del objeto**. Es edición de metadata compartida: se listan
  los layouts afectados y se confirma. El usuario puede pedir un subconjunto, o
  ninguno.
- **Tipos de informe personalizados**: el check "Agregar a tipos de informes" del
  asistente **no tiene equivalente en Metadata API**. Los campos no se suman
  solos a los report types existentes — si hace falta, queda como paso manual
  (se avisa en el reporte final).

Valida contra `references/write-map.md`: cada campo tiene tipo, objeto y todos los
obligatorios técnicos de su tipo. Si falta algo, **no despliegues nada** — pide el
dato o propón un valor y muéstralo para confirmación.

---

## Fase 4 — Generar metadata

Un solo script (`scripts/build_fields.py`, patrón de un shot desde un `spec.json`)
genera:

1. Un `.field-meta.xml` por campo en
   `force-app/main/default/objects/<Objeto>/fields/<ApiName>.field-meta.xml`
   (plantillas por tipo en `references/field-types.md`).
2. El `.permissionset-meta.xml` (default `PC_Demos_Campos`) con un
   `<fieldPermissions>` (`readable=true`, `editable=true`) por cada campo no
   requerido. **Si el Permission Set ya existe** en el org, primero recupéralo
   (`sf project retrieve start -m "PermissionSet:PC_Demos_Campos"`) y pásalo al
   script como base — hace la unión de permisos, no lo reemplaza. Deployar un
   Permission Set pisa el archivo entero (`references/fls-and-layouts.md`).
3. Si los layouts están ON: `sf project retrieve start` de los `Layout` del
   objeto, agrega un `<layoutItems>` por campo en la última sección de cada
   layout, y déjalos listos para el deploy (`references/fls-and-layouts.md`).

---

## Fase 5 — Deploy

1. `sf project deploy start --source-dir force-app --dry-run` primero. Corrige lo
   que falle (`references/sf-cli-patterns.md` sección 4).
2. Deploy real recién con el OK de la Fase 3.
3. Asigna el Permission Set al usuario que corre si no lo tiene:
   `sf org assign permset -n PC_Demos_Campos`.

---

## Fase 6 — Verificación post-write (bloqueante)

- **El campo existe**: `FieldDefinition` por cada API name creado.
- **FLS**: `FieldPermissions` del Permission Set — confirma `PermissionsRead` y
  `PermissionsEdit` en cada campo.
- **Layout**: si aplicaba, confirma que el `layoutItem` quedó.

Si un campo no aparece, o quedó sin FLS, **no lo des por creado** — reporta exacto
qué falló y por qué (error de deploy, validation rule, permiso).

---

## Fase 7 — Reporte

La respuesta final va como **markdown real, directo en el chat**: headers `##` de
verdad, **nunca dentro de un bloque de código con triple backtick** (eso lo
muestra como texto plano en un recuadro gris). Sin texto extra salvo que haya
errores para reportar. Estructura:

1. Header `## Campos creados` y una tabla con columnas **Label · API name · Tipo ·
   Objeto**, una fila por campo.
2. Header `## Setup` y, debajo, un sub-header `### <Objeto> — Campos y relaciones`
   por cada objeto tocado, con su link en la línea siguiente:
   `https://<mydomain>.lightning.force.com/lightning/setup/ObjectManager/<Objeto>/FieldsAndRelationships/view`
3. Header `## Pendientes manuales` con una lista — p. ej. "Agregar los campos a
   los report types existentes" si hacía falta, o un único item "Nada".

Si algún campo falló en la Fase 6, repórtalo **antes** de este bloque, sin
ocultarlo.

---

## Referencias

- `references/write-map.md` — contrato de escritura (Q07): `CustomField`, `PermissionSet`, `Layout`.
- `references/field-types.md` — XML y defaults por tipo de campo (`Text` y `Number` primero).
- `references/api-name-rules.md` — derivación y validación del API name desde el label.
- `references/fls-and-layouts.md` — el hueco del deploy por metadata (FLS y layouts que el asistente resuelve solo) y cómo cubrirlo.
- `references/sf-cli-patterns.md` — `sf` CLI en Windows, consultas de schema livianas, deploy y verificación.

## Salida

La única salida de este skill es el reporte en markdown de la Fase 7, escrito
directo en el chat. No genera archivos de página ni piezas visuales para
publicar, así que no pasa por ninguna política de publicación del catálogo.
