# Tableau Next por API — lo verificado y las trampas

Verificado el 2026-10-08 en `demos2026` (API v67.0, Summer '26) armando la demo OXXEAN.
Todo lo que no está acá **no** se probó: antes de inventar un payload, mirá cómo lo guarda la UI
(armalo a mano en el navegador, guardá y hacé GET) y anotá acá lo que encuentres.

## 1. Cómo entran los datos

| Camino | ¿Por API? | Nota |
|---|---|---|
| Data stream "UploadedFiles" (subir CSV) | **No** | El archivo va a un S3 interno desde la UI. Vitalis se hizo así, a mano. |
| Ingestion API | No probado | Necesita conector + schema YAML + connected app. |
| **Objeto custom CRM → data stream SalesforceDotCom** | **Sí** | Camino por defecto del motor. |

Para el camino por CRM:
- El conector lee con el permset **`sfdc_a360_sfcrm_data_extract`** ("Data Cloud Salesforce
  Connector"). Necesita Read + View All en el objeto y FLS de lectura en cada campo. Sin eso, el
  stream se crea pero no trae filas.
- `POST /ssot/data-streams` con `connectorInfo.connectorType = "SalesforceDotCom"`,
  `connectorDetails = {name: "SalesforceDotCom_Home", sourceObject: "X__c"}`. En el DLO usá
  `category: "Other"` con PK `Id`, `recordModifiedFieldName: "SystemModstamp"` y `sourceFields`
  con la clave **`dataType`** (en el GET aparece como `datatype`). La llamada tarda 20–60 s.
- Los campos del DLO se llaman `Campo_c__c` (con `__c` final, como los devuelve
  `GET /ssot/data-lake-objects/{dlo}`).
- Correr el stream: `POST /ssot/data-streams/{recordId}/actions/run` con body `{}`. Para controlar
  la ingesta: `POST /ssot/query-sql` con `{"sql": "SELECT COUNT(*) FROM \"X_Home__dll\""}`.
- Algunos perfiles devuelven `FIELD_INTEGRITY_EXCEPTION` al dar FLS ("Ver todos los campos"). Es
  esperable e inofensivo.

## 2. Modelo semántico

- `POST /ssot/semantic/models` con `semanticDataObjects[]`, cada uno con `dataObjectType: "Dlo"`,
  `dataObjectName: "X_Home__dll"`, `semanticDimensions[]` y `semanticMeasurements[]`
  (`dataObjectFieldName` = nombre del campo en el DLO).
- `queryUnrelatedDataObjects: "Exception"` va bien si cada viz usa un solo objeto. Para cruzar
  objetos hay que crear `semanticRelationships` (no probado por API; ver el modelo `vitalis_3d6`
  para la forma).
- Medidas calculadas: `POST /ssot/semantic/models/{api}/calculated-measurements` con
  `{apiName, label, expression, dataType: "Number", aggregationType: "UserAgg", decimalPlace}`.
  - Sintaxis Tableau: `SUM(IF [Objeto].[Campo] = 1 THEN [Objeto].[Otro] END)`, `COUNTD`, `AVG`,
    `MIN`, `CONTAINS`, `ABS` y `+` para concatenar texto. Todo verificado.
  - Para cambiar una fórmula ya creada, borrala desde la UI y volvé a correr el paso (el motor
    solo crea las que faltan).

## 3. Workspace

- `POST /tableau/workspaces` con `{name, label, description}`.
- Vincular el modelo: `POST /tableau/workspaces/{name}/assets` con `{assetId: <id 2SM...>,
  assetType: "SemanticModel", assetUsageType: "Referenced"}`. Si ya estaba vinculado devuelve 304.

## 4. Visualizaciones (`/tableau/visualizations`)

- Crear: **POST**. Actualizar: **PATCH /{name}** (PUT da 405). Borrar: DELETE /{name}, devuelve 204.
- Body: `workspace: {name}` (no `workspaceIdOrApiName`) y `dataSource: {name, type: "SemanticModel"}`.
- Campos: `{type: "Field", fieldName, objectName, role: Dimension|Measure, displayCategory, function?}`.
  - Medida de campo: `function: "Sum"`.
  - **Medida calculada:** sin `objectName`, con `function: "UserAgg"`.
  - Fecha agrupada por mes y año: `function: "DateTruncMonth"`. `DatePartMonth` agrupa solo por
    mes del año y mezcla los años.
- **Filtros:** `filter.fields: [{"model": "Objeto.Campo"}]` y `values` **como texto** (`["2026"]`).
  Con `{"expression": "Objeto.Campo"}` la validación pasa, pero la consulta falla con
  "mismatched input '.'". Operadores probados: `In` y `NotIn`.
- KPI: `rows: []`, `columns: []`, `marks.panes.type: "Text"` y el encoding
  `[{fieldKey, type: "Label"}]`.
- Tabla: dimensiones en `rows` (y columnas opcionales) con mark `Text` y la medida como `Label`.
- **Dos medidas en rows/columns:** cada una necesita su entrada en `visualSpecification.marks.fields[Fk]`
  y en `style.marks.fields[Fk]`. Si no, da el error "A marks le falta una entrada para el campo
  continuo".
- Tamaño de fuente: el mensaje de error dice "10–16 px", pero **la API acepta hasta 24 px** (verificado 2026-11-20: 24 se guarda, 26 o más da error). Para KPIs más grandes, `KPI_FONT = 24` en el config (el motor usa 16 por defecto). No se verificó cómo se dibuja en pantalla.
- Formato numérico: `type` acepta `Number`, `NumberShort`, `Currency` y **`Percentage`** (`Percent`
  da error de parseo).
- Leyenda: `legends: {Fk: {isVisible: true, position: "Right", title: {isVisible: true}}}`. Las
  tres claves son obligatorias.
- **Tipos de marca (`marks.panes.type`)** aceptados en v67.0: `Bar`, `Line`, `Text`, `Donut`, `Circle`, `Square`.
  `Area` pide minor ≥ 67.11 (no se puede indicar por API: `sourceVersion` no se acepta en el body).
  `Pie`, `Treemap`, `Map`, `Heatmap` y `Shape` no existen. Recetas:
  - Donut: `rows/columns: []` y encodings `[{Color: dim}, {Angle: medida}]`.
  - Dispersión/burbujas: `Circle` con medida en rows y medida en columns, `Detail` = dimensión (un punto
    por valor) y `Size` opcional.
  - Mapa de calor: `Square` con dimensión en rows y otra en columns, `Color` = medida.
  - Tabla resaltada: `Text` con `Label` = medida y `Color` = la misma medida (o una dimensión semáforo).
- Encoding types: `Color`, `Size`, `Label`, `Detail`, `Angle`, `Tooltip`.
- **Colores** en `style.encodings.fields[Fk]` (requiere también `defaults.format`):
  - Dimensión: `colors: {type: "Discrete", palette: {type: "Custom", colors: ["#hex", ...]}, customColors: [{value, color}]}`.
  - Medida: `colors: {type: "Continuous", palette: {start: "#hex", end: "#hex"}}`.
  - La misma medida no puede ir en el eje **y** en Color con la misma fieldKey ("Se requiere el estilo
    encodings"): duplicá el campo con otra key (F2 eje, F3 color).
- Métricas semánticas: `POST /ssot/semantic/models/{m}/metrics` con `{apiName, label, aggregationType,
  measurementReference: {tableFieldReference: {fieldApiName, tableApiName}}, timeDimensionReference: {...},
  timeGrains}` funciona. El widget de dashboard `type: "metric"` con `source: {name: <metric>}` y
  `parameters.metricOption {layout, sdmApiName, sdmId}` se guarda, pero **no se verificó que renderice**.
- `style.fit: "Entire"` evita que las series de tiempo largas queden cortadas a la derecha.
- Orden: `sortOrders.fields: {dimKey: {byField: measureKey, order: "Descending", type: "Field"}}`.
- Las vizzes con features más nuevas que la API devuelven `DOWNGRADE_VERSION_ERROR` en el GET. Es
  normal en las hechas desde la UI.
- `sf api request rest` sirve para hacer GET rápidos. Para escribir, usá `sfdc.Org.call` (urllib +
  bearer).

## 5. Dashboards (`/tableau/dashboards`)

- Crear: POST con `workspaceIdOrApiName` (acá sí va ese nombre). Actualizar: PATCH /{name}.
- Widgets:
  - `visualization`: `source: {name}`.
  - `text`: `parameters.content` en formato Quill (`[{insert, attributes:{size, bold, color}}, {insert:"\n"}]`).
  - `filter`: `source: {name: <modelo>}` **sin `type`**, más
    `parameters.filterOption {dataType, fieldName, objectName, selectionType}`.
- **No mandar `isLabelHidden`** en filtros: pide la API minor 67.13 y falla.
- Layout: `layouts[0].columnCount = 48`, `rowHeight = 20` y `pages[0].widgets[] = {name, column,
  row, colspan, rowspan}`.
- Los títulos de las vizzes **no se ven** dentro del dashboard. Por eso el motor agrega un widget de
  texto encima de cada una. Un widget de texto **sin `widgetStyle`** queda transparente sobre el lienzo,
  que es como lo usan las plantillas de Salesforce para los encabezados de sección.
- Los filtros del dashboard filtran las vizzes del mismo objeto semántico. Si no hay relaciones, no
  cruzan objetos.

## 6. Ver el resultado

- URLs: `https://<dominio>.lightning.force.com/tableau/dashboard/<name>/view`,
  `/tableau/visualization/<name>/edit` y `/tableau/workspace/<name>/view`.
- Con la ventana de Claude minimizada, Tableau Next no dibuja nada (0 svg en el DOM). Pedile al
  usuario que la traiga al frente antes de revisar.
- En el navegador integrado, Tableau Next solo avanza el render mientras se toman capturas. Hacé un
  `browser_batch` con 2 o 3 capturas separadas por esperas de 3 s. Para ver el error de una viz,
  abrila en `/edit` y hacé clic en "Más información" (muestra la consulta que falló).
