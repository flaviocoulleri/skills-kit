# Escribir un .twbx a mano: lo que Tableau Cloud exige

`scripts/twbx_builder.py` ya resuelve todo lo de abajo. Leé esto si vas a tocar el motor, agregar un
tipo de visual nuevo o si Tableau Cloud rechaza la subida con un error.

## Estructura del paquete

```
Demo.twbx (zip)
├── Demo.twb                      XML del libro
├── Data/Extracts/<TABLA>.hyper   una tabla por fuente, esquema Extract, tabla Extract
└── Image/logo.png                logo de la cabecera (zona bitmap param="Image/logo.png")
```

La conexión de cada fuente es `class="hyper"` con `dbname="Data/Extracts/<TABLA>.hyper"`, dentro de
un `federated`, con `<relation table="[Extract].[Extract]">` y `metadata-records` por columna.

## Errores conocidos y su causa

| Error al subir | Causa | Arreglo (ya en el motor) |
|---|---|---|
| `Dashboard references sheet 'X' which has no visual representation in the workbook` | El `<window class="dashboard">` no lista las hojas que muestra | `<viewpoints><viewpoint name="X"><zoom type="entire-view"/></viewpoint>…` por cada hoja del dashboard |
| Campo calculado vacío o error de campo desconocido | La hoja usa un cálculo pero sus `datasource-dependencies` no declaran los campos base que el cálculo lee | El motor parsea `[Campo]` de cada fórmula y agrega esas columnas a las dependencias |

Cuando aparezca un error nuevo, agregá una fila a esta tabla y arreglá el motor, para que la próxima
demo no lo vuelva a pisar.

## Convenciones del XML que conviene respetar

- **Nombres de instancia:** `[deriv:Campo:sufijo]`. Dimensión de texto `[none:X:nk]`, suma
  `[sum:X:qk]`, cálculo agregado `[usr:Calculation_N:qk]`, mes continuo `[tmn:Fecha:qk]`, año discreto
  `[yr:Fecha:ok]`. Cada instancia usada debe estar en `<column-instance>` de la hoja.
- **Campos calculados:** se definen en la `<datasource>` y se repiten (con su `<calculation>`) en las
  dependencias de cada hoja que los usa. Usá cálculos AGREGADOS (`SUM(IF … END)`) para los KPI: así
  funcionan sin LOD y sin filtros raros.
- **Measure Names / Values:** para tablas tipo estado de resultados (`cols=["MN"]`, `text=["MV"]`) o
  líneas real vs. presupuesto (`rows=["MV"]`, `color="MN"`). Se necesitan el filtro sobre
  `[:Measure Names]` con los miembros y el `manual-sort` para el orden.
- **Filtros compartidos:** el mismo `filter-group` en todas las hojas hace que un solo filtro rápido
  del dashboard las controle. Usá un número distinto por campo y por dashboard.
- **Filtros rápidos en el dashboard:** zona `type-v2="filter"`, `name` = una hoja que tenga ese
  filtro y `param` = la referencia completa del campo. El dashboard además declara `datasources` y
  `datasource-dependencies` de esos campos.
- **Hojas ocultas:** las hojas van con `hidden="true"` en `<windows>`, así en Tableau Cloud solo se
  ven los dashboards como pestañas.
- **Formatos:** `default-format="n#,##0"` (número), `"p0.0%"` (porcentaje) y `"p+0.0%;-0.0%"`
  (variación con signo). Con `locale="es_CL"` los separadores salen en formato chileno.
- **Saltos de línea** en textos: el motor usa el marcador `Æ` y lo reemplaza por `&#10;`.
- **Coordenadas:** las zonas se escriben en unidades de 100000 sobre el lienzo fijo. El motor
  convierte desde píxeles.

## Simplificar desde los datos, no desde el XML

Cada cosa que se pueda precalcular en el dataset ahorra XML frágil:
- Columna `Año` como texto para filtrar por año.
- `Mes Cerrado` (Sí/No) para no comparar meses sin real contra presupuesto.
- Montos en millones (`… MM$`) en vez de formatos con escala.
- Prefijos de orden en categorías (`1. Ingresos…`, `2. Costo…`) en vez de orden manual.
- Banderas `Último Mes`, `Alerta` y `Ventana` en vez de filtros de fecha relativos.
