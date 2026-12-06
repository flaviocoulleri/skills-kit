---
name: pc-demos-tableau-cloud
description: >
  Arma una demo completa de Tableau Cloud para un prospecto: investiga al cliente (web + RFP),
  genera un dataset sintético coherente estilo ERP (Dynamics 365 BC, SAP B1, Softland, Odoo…) con
  Ventas, Finanzas real vs presupuesto, Balance, Tesorería CxC/CxP con aging, Flujo de caja
  histórico + proyectado e Inventario; lo convierte a extracts .hyper; genera un libro .twbx con
  dashboards de gestión con la marca del cliente escribiendo el XML (sin Tableau Desktop); lo publica
  en el sitio demo-procontacto (REST API con PAT o subida manual) y lo revisa en el navegador. Usar
  siempre que pidan "demo de Tableau", "armar dashboards en Tableau Cloud para [cliente]", "demo de
  analítica / BI / data warehouse para un RFP", "propuesta de analítica con IA sobre el ERP",
  "dashboards financieros de demo", "conectar Tableau a Dynamics/SAP para una demo", o compartan un
  RFP que pida indicadores de gestión, capa semántica o consultas en lenguaje natural, aunque no digan
  "Tableau". NO es para demos de CRM Analytics/Salesforce Reports (eso es pc-crm-salesforce-demo-sales)
  ni para preguntas puntuales sobre un dashboard existente.
license: MIT
metadata:
  author: ProContacto
  version: "0.2.0"
  domain: analytics
  triggers: demo Tableau, Tableau Cloud, dashboards de demo, RFP analítica, BI demo, data warehouse demo, capa semántica, Tableau Pulse, estado de resultados vs presupuesto, flujo de caja proyectado, aging cuentas por cobrar, Dynamics BC analítica
  role: expert
  scope: implementation
  output-format: execution
  related-skills: pc-demos-tableau-next, pc-meta-presentation-builder, pc-admin-interno-brand-applier, pc-delivery-salesforce-sow-generator
---

<!-- Changelog
0.2.0 (2026-10-09): Validada la subida del .twbx a Tableau Cloud (OXXEAN_Gestion con 6 dashboards) y la
  fase de Pulse: publicación de fuentes desde web authoring, 2 métricas con objetivo y filtros.
0.1.0 (2026-10-08): Primera versión, a partir de la demo OXXEAN (puerto, Chile, Dynamics BC).
  Dataset de 6 tablas + motor twbx_builder.py (42 hojas, 6 dashboards). Validado: generación de datos,
  .hyper y XML bien formado. PENDIENTE de validar: subida completa a Tableau Cloud (el primer intento
  falló por falta de <viewpoints>, ya corregido) y la fase de Pulse. Al confirmar, subir a 1.0.0 y
  anotar en references/twb-xml-gotchas.md cualquier error nuevo.
-->

# Demo de Tableau Cloud para prospectos

El objetivo es llegar a la reunión con dashboards que parezcan hechos sobre los datos del cliente:
su rubro, sus sucursales, sus líneas de negocio, su moneda y 2 a 4 historias que contar. La demo
vende tres ideas: **datos centralizados desde el ERP**, **una sola definición por métrica** y
**preguntas en lenguaje natural** (Pulse / Tableau Agent).

## Entorno

| Dato | Valor |
|---|---|
| Sitio | `https://us-east-1.online.tableau.com/#/site/demo-procontacto/home` |
| Proyecto por defecto | Demo Tableau 2.0 (`/projects/1507968`) |
| Carpeta de trabajo | `~/Documents/demos/<cliente>-tableau/` |
| Librerías | `pip install tableauhyperapi tableauserverclient pandas` |
| Tableau Desktop | No instalado (solo Prep). El .twbx se escribe a mano con `scripts/twbx_builder.py` |

**Acceso:** el usuario inicia sesión en el navegador integrado. Nunca escribas usuario ni contraseña
por él. Si el panel del navegador no se ve, decile que lo abra con el ícono de navegador arriba a la
derecha. La creación de PAT en `demo-procontacto` está **deshabilitada por el admin del sitio** y
Flavio no es admin. Por eso el camino por defecto es la subida manual (fase 5).

## Flujo

### 0. Contexto
- Renombrá la sesión como "Demo <Cliente>".
- Leé la web del cliente: rubro, sucursales o plantas, líneas de negocio, clientes típicos, colores,
  logo (`curl` del HTML y buscá `logo`), y el CSS para sacar los colores de marca.
- Si hay RFP, extraé los módulos pedidos, el ERP de origen y los requisitos de IA, seguridad y
  usuarios. Cada requisito tiene que mapear a algo visible en la demo.

### 1. Confirmar alcance (una sola pregunta con AskUserQuestion)
- **Módulos:** Finanzas, Ventas, Tesorería + Flujo de caja, Balance, Inventario, Pulse.
- **Moneda:** la local por defecto.
- **Publicación:** PAT si existe en `TABLEAU_PAT_NAME` / `TABLEAU_PAT_SECRET` (variables de usuario de
  Windows, leelas con `[Environment]::GetEnvironmentVariable(..., "User")`); si no, subida manual.

### 2. Dataset
Copiá `references/ejemplo-oxxean/gen_data.py` a la carpeta de trabajo y adaptalo: maestros (clientes,
servicios o productos, sucursales, centros de costo, plan de cuentas, proveedores, ítems), magnitudes
reales y las historias. Leé `references/dataset-patterns.md` antes de empezar: ahí están las reglas
de coherencia entre tablas y las columnas auxiliares que simplifican el XML.

Antes de seguir, hacé un control rápido con pandas:
- Estado de resultados por año, real contra presupuesto.
- Ventas por línea.
- Aging de cuentas abiertas.
- Saldo de caja mes a mes (nunca negativo).
- Balance cuadrado.

Si algo no es creíble, corregilo ahora: después cuesta mucho más.

### 3. Extracts
```bash
python ~/.claude/skills/pc-demos-tableau-cloud/scripts/build_hyper.py data/tablas.pkl
```

### 4. Libro .twbx
Copiá `references/ejemplo-oxxean/spec_twbx.py` y adaptalo. Usa el motor
`scripts/twbx_builder.py` (`Workbook`, `DS`, `F`, `Sheet`, `Flt`, `Zone`, `KPI`; ver docstrings).

Plantilla de dashboard (lienzo de 1400 × 900 px):
- **Cabecera** (y 0–64): azul de marca, logo, título y subtítulo con la fuente ("Fuente: <ERP>").
- **Fila de KPI** (y 74–184): 4 tarjetas con el número grande y una línea de "vs presupuesto" o "% del total".
- **Filtros** arriba a la derecha (año, sucursal, segmento), con `filter-group` compartido.
- **Cuerpo** (y 194–884): 2 o 3 visuales (tabla principal, tendencia y ranking o variación).

Si un dashboard queda sobrecargado, partilo en dos: es mejor una pantalla clara por pregunta de
negocio. Corré el spec, que deja el `.twbx` y un `.twb` legible. Validá el XML con
`xml.etree.ElementTree.parse`. Si vas a tocar el motor, leé antes `references/twb-xml-gotchas.md`.

### 5. Publicar
- **Con PAT:** usá `tableauserverclient` para publicar el `.twbx` en el proyecto (modo Overwrite) y
  los `.hyper` como fuentes de datos publicadas (las necesita Pulse).
- **Sin PAT:**
  1. Copiá el `.twbx` a `~/Downloads/`.
  2. Navegá el navegador integrado al proyecto.
  3. Pedile al usuario que haga **Nuevo → Cargar libro de trabajo**, que elija el archivo y que
     marque "mostrar hojas como pestañas".
  4. Si Tableau devuelve un error, buscá la causa en `references/twb-xml-gotchas.md`, corregí el
     motor (no solo el spec), regenerá el archivo y documentá el error nuevo en esa tabla.

### 6. Revisar en el navegador
Abrí cada dashboard en el navegador integrado y revisá:
- Que no haya "No se encontraron datos" ni hojas en blanco.
- Que los KPI muestren números con el formato correcto.
- Que los filtros se apliquen a todas las hojas.
- Que los colores de las categorías sean los de la marca.

Arreglá lo que falle. Los ajustes chicos se pueden hacer en web authoring; los estructurales, en el
spec y volviendo a subir. Sacá una captura por dashboard para el resumen final.

### 7. Pulse (validado en OXXEAN, 2026-10-09)
En `demo-procontacto` Pulse está habilitado (`/pulse/site/demo-procontacto/`) pero **Tableau AI no**:
no hay resúmenes con IA generativa. Lo que sí funciona: insights automáticos, rango esperado,
pronóstico, progreso contra objetivo, principales contribuyentes y preguntas sugeridas
("¿Qué Cliente tuvo una métrica alta?"). Eso alcanza para mostrar análisis en lenguaje natural.

1. **Publicar fuentes** (Pulse no usa datos embebidos). Sin PAT:
   1. Abrí `/t/demo-procontacto/authoring/<Libro>/<Dashboard>`.
   2. Entrá a **Datos → <fuente> → Guardar como fuente de datos publicada**.
   3. En el diálogo, hacé clic en el treeitem del proyecto y presioná Enter. El clic solo deja
      "Se debe seleccionar un proyecto"; en algunos casos el Enter ya publica y en otros después
      hay que tocar Publicar.
   4. Dejá desmarcado "Actualizar libro…" para no tocar el libro. Los cálculos de la fuente se
      publican con ella, así que quedan disponibles en Pulse.
2. **Definición** (`/pulse/site/demo-procontacto/new`):
   - Medida (`… MM$`), Dimensión Tiempo (`Fecha`) y 3 o 4 filtros ajustables (sucursal, línea,
     cliente, segmento).
   - Si la métrica es un subconjunto del mayor, agregá un filtro de definición (por ejemplo,
     Grupo EERR = "1. Ingresos…").
3. **Hora:** con datos mensuales, poné la granularidad mínima en **Mes**.
4. **Objetivo:** fuente de datos objetivo, con un cálculo de presupuesto de la misma fuente (por
   ejemplo "Ingresos Ppto") y etiqueta "Presupuesto". Pulse muestra "Desviado / En curso", el % de
   avance y el pronóstico de cierre de año.
5. **Información:**
   - "El valor ascendente es" → Favorable (o Desfavorable para costos o cartera vencida).
   - "Valores atípicos a nivel de registro" exige un identificador: usá N° Factura o desactivalo
     con "… → Desactivar".
6. **Guardar → Seguir.** Si el período por defecto ("Mes hasta fecha") queda vacío porque los
   datos cortan en el mes anterior, en la métrica usá Filtro → "Último trimestre" o "Año hasta la
   fecha" y aplicá. Eso crea una métrica nueva con otra URL.

El panel del navegador es angosto: usá `find`/refs y `javascript_tool` para leer el estado del
formulario. Con `resize_window` las coordenadas de los clics se desfasan. Si Pulse no está
habilitado, decilo y ofrecé Tableau Agent en web authoring.

### 8. Entrega
Cerrá con encabezados markdown reales (nunca dentro de un bloque de código):

```
## Tableau Cloud
- Libro: <link al workbook>
- Dashboards: <link a cada uno>

## Archivos
- Carpeta: ~/Documents/demos/<cliente>-tableau/ (gen_data.py, spec_twbx.py, data/, .twbx)

## Guion de la demo
1. <Dashboard> — <historia y dónde se ve> …

## Cómo responde al RFP
| Requisito | Dónde se muestra |
```

## Por qué así
- **Datos sintéticos pero coherentes:** el prospecto todavía no dio acceso a su ERP, y un dashboard
  con números que no cuadran entre sí (ventas ≠ ingresos del mayor) mata la idea de capa semántica,
  que es justo lo que se vende.
- **XML generado y no web authoring a mano:** armar 40 hojas arrastrando campos en el navegador es
  lento y frágil. El spec es repetible y se adapta a otro cliente cambiando el dataset y los textos.
- **Historias plantadas:** en una reunión de 30 minutos la gente recuerda un hallazgo (el cliente
  moroso, el sobrecosto de mantención), no 40 gráficos.
