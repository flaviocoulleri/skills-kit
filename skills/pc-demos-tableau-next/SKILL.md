---
name: pc-demos-tableau-next
description: >
  Arma por API una demo completa de Tableau Next (Tableau en Salesforce / Data Cloud) para un
  prospecto: carga un dataset CSV (típicamente el de pc-demos-tableau-cloud, estilo ERP con Ventas,
  Finanzas real vs presupuesto, Tesorería, Flujo de caja, Balance e Inventario) a objetos custom,
  lo lleva a Data Cloud con data streams del CRM, crea el modelo semántico con medidas calculadas,
  el workspace, las visualizaciones (KPIs, barras, líneas, tablas con filtros, leyendas y orden) y
  dashboards con la marca del cliente, y los revisa en el navegador. Todo idempotente, desde un
  archivo de configuración por cliente. Usar cuando pidan "demo de Tableau Next", "pasá la demo de
  Tableau Cloud a Tableau Next", "dashboards en Tableau Next / Tableau Einstein para [cliente]",
  "modelo semántico en Data Cloud con dashboards", "analítica dentro de Salesforce para el RFP", o
  "hacé algo como lo de OXXEAN pero en Tableau Next". NO es para Tableau Cloud / .twbx (eso es
  pc-demos-tableau-cloud), ni para segmentos de Data Cloud (pc-crm-salesforce-demos-segmentos), ni
  para CRM Analytics o reportes clásicos de Salesforce.
license: MIT
metadata:
  author: ProContacto
  version: "1.1.0"
  domain: analytics
  triggers: Tableau Next, Tableau Einstein, modelo semántico, semantic model, Data Cloud dashboards, workspace Tableau, visualización Tableau Next, dashboard Tableau Next, capa semántica Salesforce
  role: expert
  scope: implementation
  output-format: execution
  related-skills: pc-demos-tableau-cloud, pc-crm-salesforce-demos-segmentos, pc-admin-interno-brand-applier
---

<!-- Changelog
1.0.0 (2026-10-08): Primera versión, a partir de la réplica de OXXEAN en demos2026. Validado de
  punta a punta: 6 objetos / 10.742 registros, 6 data streams, modelo con 26 calcs, 43 vizzes y
  6 dashboards; segunda corrida idempotente (salta lo existente, PATCH en vizzes y dashboards).
1.1.0 (2026-10-08): Más variedad y estética. Donut, dispersión (Circle), mapa de calor (Square),
  tablas resaltadas y barras divergentes; paleta de marca y colores fijos por valor (BRAND.palette,
  COLOR_MAP); filas con anchos propios; títulos transparentes y tarjetas redondeadas. OXXEAN pasa a
  48 vizzes.
-->

# Demo de Tableau Next para prospectos

Tableau Next vive dentro de Salesforce y **solo lee de Data Cloud** a través de un modelo
semántico. La demo vende lo mismo que la de Tableau Cloud (datos del ERP centralizados, una sola
definición por métrica, preguntas en lenguaje natural con Agentforce), pero sobre la plataforma de
Salesforce. El trabajo es llevar los datos hasta Data Cloud y declarar las vizzes. Ambas cosas
las hace el motor `scripts/tn_build.py` a partir de un `tn_config.py` por cliente.

## Entorno

| Dato | Valor |
|---|---|
| Org por defecto | `demos2026`. Tiene Tableau Next y Data Cloud. Confirmá antes de usar otra. |
| Carpeta de trabajo | `~/Documents/demos/<cliente>-tableau/tableau-next/` |
| Motor | `~/.claude/skills/pc-demos-tableau-next/scripts/tn_build.py` (+ `tn_engine.py`, `sfdc.py`) |
| Ejemplo completo | `references/ejemplo-oxxean/tn_config.py` |
| Librerías | `pandas`. La autenticación sale del `sf` CLI (`sf org auth show-access-token`). |

Leé `references/api-gotchas.md` antes de tocar el motor o de inventar un tipo de viz nuevo. Ahí
está todo lo verificado y los errores que ya costaron tiempo.

## Flujo

### 0. Contexto
- Renombrá la sesión como "Demo <Cliente>".
- Si ya existe la demo de Tableau Cloud (`~/Documents/demos/<cliente>-tableau/`), reusá sus CSV de
  `data/` y su `spec_twbx.py` como guía de qué hoja va en cada dashboard. Las fórmulas de las
  calculadas salen del `.twb` (`<calculation formula=...>`).
- Si no existe, generá primero el dataset con la fase 2 de `pc-demos-tableau-cloud` (gen_data.py):
  la misma lógica de coherencia aplica acá.

### 1. Confirmar alcance (una sola pregunta con AskUserQuestion)
- **Módulos:** réplica completa (los 6 dashboards), núcleo (Finanzas, Ventas y Tesorería) o un
  solo dashboard ejecutivo.
- **Org:** `demos2026` por defecto.

### 2. Config del cliente
1. Copiá `references/ejemplo-oxxean/tn_config.py` a la carpeta de trabajo.
2. Ajustá estos valores:
   - `PREFIX`: 3 letras del cliente. Es el prefijo de objetos y vizzes.
   - `CSV_DIR`, `WORKSPACE`, `MODEL` y `BRAND`: colores de la web del cliente (cabecera oscura y
     color primario).
   - `SOURCES`: un CSV = un objeto = un objeto semántico.
3. Corré el paso `spec` para ver los nombres API que genera cada columna. Las fórmulas y las vizzes
   se escriben con esos nombres:
   ```bash
   python ~/.claude/skills/pc-demos-tableau-next/scripts/tn_build.py --config tn_config.py --steps spec
   ```
4. Revisá los tipos. Fechas = columnas `Fecha*`. Números enteros que son dimensión (año, mes, orden)
   → `Number0`. Códigos numéricos (cuenta, RUT) → `Text`. Ambos van en `TYPE_OVERRIDES`. **Fijá los
   tipos antes del primer deploy:** después cambiar el tipo de un campo cuesta.
5. Escribí `CALCS` (`[Objeto].[Campo]`), `visualizations(cfg)` con `Areas` (`A.kpi` / `A.chart`) y
   `DASHBOARDS`. Plantilla de cada dashboard:
   - Cabecera oscura con título y subtítulo (período y moneda), con 1 o 2 filtros a la derecha.
   - Una fila de 4 o 5 KPIs.
   - Dos filas de 2 gráficos. Para fijar el ancho de uno, usá `('Viz', 30)` sobre 48 columnas.
6. **Variedad:** que ningún dashboard repita el mismo tipo de gráfico en todas sus tarjetas. Cada uno
   debería combinar al menos 3 tipos. Tipos disponibles en `A.chart`:

   | Pregunta de negocio | mark | Cómo |
   |---|---|---|
   | Evolución en el tiempo | `Line` | fecha `DateTruncMonth` en cols; color = serie |
   | Composición mensual | `Bar` apilada | fecha en cols, medida en rows, color = dimensión |
   | Ranking | `Bar` horizontal | dim en rows, medida en cols, `sort=(dim, medida)` |
   | Desvío vs ppto | `Bar` divergente | `color` = la medida (otra key) con `continuous(rojo, verde)` |
   | Mix / participación | `Donut` | `color=dim`, `angle=medida`, rows/cols vacíos |
   | Estacionalidad | `Square` (mapa de calor) | dim × mes, `color=medida` |
   | Relación entre 2 medidas | `Circle` | medida × medida, `detail=dim`, `color=dim` |
   | Detalle contable | `Text` | `labels=medida`; con `color=medida` queda tabla resaltada |

7. **Color de marca:** `BRAND['palette']` (8–10 colores, primero el primario) y `COLOR_MAP` para los
   valores con significado (terminales/sucursales, real vs proyectado, semáforo de aging o alertas).

### 3. Datos → Data Cloud
```bash
python .../tn_build.py --config tn_config.py --steps data
```
Este paso hace lo siguiente:
- Despliega los objetos `<PREFIX>_*__c`.
- Da CRUD + FLS a todos los perfiles internos y Read + FLS al conector de Data Cloud.
- Carga los registros con Bulk 2.0 (salta los objetos que ya tienen datos; `--reload` los reemplaza).
- Crea los data streams `<Objeto>_Home`, los corre y espera a que cada DLO tenga las filas del CSV.

Si la ingesta queda en 0, el problema casi siempre son los permisos del permset del conector
(ver gotchas §1).

### 4. Modelo, workspace, vizzes y dashboards
```bash
python .../tn_build.py --config tn_config.py --steps model,viz,dash
```
- Para iterar una sola área: `--steps viz --only FIN_`.
- Si una viz falla, el mensaje de la API suele decir exactamente qué falta. Corregí el config y
  volvé a correr (las vizzes y dashboards existentes se actualizan con PATCH).

### 5. Revisar en el navegador
Abrí cada dashboard en el navegador integrado (el script imprime los links). Tableau Next pinta
solo mientras se toman capturas, así que usá `browser_batch` con espera de 8 s y 3 capturas. Revisá:
- Que no aparezca "No se puede mostrar la visualización". Para el detalle, abrí la viz en `/edit`
  → "Más información".
- Que los KPI tengan números creíbles y crucen con el modelo de datos (por ejemplo, ventas =
  ingresos del mayor).
- Que las leyendas estén visibles, las barras ordenadas y las series de tiempo completas.

### 6. Entrega
Cerrá con encabezados markdown reales (nunca dentro de un bloque de código):

```
## Tableau Next
- Workspace: <link>
- <Dashboard>: <link> (uno por línea)

## Data Cloud
- Modelo semántico: <apiName> (N calcs) · Data streams: <Objeto>_Home ×N

## Guion de la demo
1. <Dashboard> — <historia y dónde se ve> …
```

Avisá las limitaciones visibles:
- Los KPI tienen 16 px como máximo por API (se agrandan a mano desde "Modificar").
- Los filtros del dashboard no cruzan objetos si no hay relaciones en el modelo.

Guardá el `tn_config.py` en la carpeta del cliente y actualizá la memoria del proyecto.

## Por qué así
- **CRM → Data Cloud y no subida de CSV:** el data stream de archivos solo se puede crear desde la
  UI. El camino por objeto custom es 100% API y se repite igual para cualquier cliente.
- **Config declarativo + motor idempotente:** en Tableau Next cada viz es un JSON de ~150 líneas
  con muchas trampas (filtros `model`, `UserAgg`, `marks.fields`, fuentes de 16 px). El motor las
  resuelve una vez. El config por cliente queda en ~150 líneas legibles y se puede volver a correr
  después de cada ajuste sin duplicar nada.
- **Mismos datos que la demo de Tableau Cloud:** si el prospecto ve las dos versiones, los números
  tienen que coincidir. Eso refuerza la idea de la capa semántica única.
