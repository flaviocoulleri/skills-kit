# Formato del plan (`spec.json`) para `cg_build.py`

Claude escribe **solo el contenido creativo** (nombres, SKUs, lemas, notas, personas). El script resuelve Ids, templates, record types, Sales Org, períodos, fechas, dependencias, manifiesto, verificación, auditoría y links. Guardar el archivo en UTF-8 (las tildes van tal cual).

Las fechas relativas se calculan contra el día de la corrida. Montos siempre en **USD** (ver Fase 3 del SKILL).

```json
{
  "slug": "fabuloso-oct26",
  "brand": {
    "name": "Fabuloso",
    "site": "https://www.fabuloso.com.mx",
    "rubro": "Limpieza del hogar",
    "country": "MX",
    "currency": "MXN",
    "fx": 18.5,
    "code_prefix": "FAB"
  },

  "products": [
    {"key": "lav1l", "name": "Fabuloso Lavanda 1 L", "family": "Limpiadores multiusos",
     "price_usd": 2.1, "pack": 12, "image_url": "https://.../lavanda-1l.png"}
  ],

  "chains": [
    {"key": "wmt", "name": "Walmart de México", "domain": "walmart.com.mx", "template": "Customer",
     "stores": [
       {"key": "wmt-mixc", "name": "Walmart Supercenter Mixcoac", "zona": "Centro",
        "street": "Av. Revolución 780", "city": "Ciudad de México", "state": "CDMX",
        "postal": "03730", "lat": 19.37985, "lng": -99.18698}
     ]}
  ],
  "anchor": "wmt-mixc",

  "sales": {
    "contacts": [
      {"FirstName": "Laura", "LastName": "Méndez", "Title": "Compradora de Categoría Limpieza",
       "Email": "laura.mendez@walmart.com.mx", "Phone": "+52 55 4123 8890"}
    ],
    "lead": {"FirstName": "Jorge", "LastName": "Salinas", "Company": "Abarrotes La Central",
             "Title": "Dueño", "Email": "jorge@abarroteslacentral.mx", "Phone": "+52 55 3011 2200",
             "LeadSource": "Partner Referral", "Description": "..."},
    "opportunities": [
      {"Name": "Walmart Mixcoac - Ampliación línea Fabuloso", "StageName": "Negotiation",
       "close_days": 30, "Description": "...", "NextStep": "...",
       "lines": [{"product": "lav1l", "qty": 1200}]},
      {"Name": "...", "StageName": "Discovery", "close_days": 75},
      {"Name": "...", "StageName": "Qualification", "close_days": 120}
    ],
    "agreement": {"Name": "Acuerdo comercial Fabuloso - Walmart Mixcoac", "months": 12,
                  "products": [{"product": "lav1l", "qty": 900}]},
    "contract": {"Name": "Contrato Acuerdo Comercial - Walmart Mixcoac", "months": 12},
    "order": {"Name": "Pedido Fabuloso - Walmart Mixcoac Sep", "days": -20,
              "lines": [{"product": "lav1l", "qty": 600}]},
    "quote": {"Name": "Cotización Fabuloso - Walmart Mixcoac"},
    "events": [{"Subject": "Revisión de anaquel con la compradora", "days": -6}],
    "tasks": [{"Subject": "Enviar propuesta de exhibición de temporada", "days": 4}]
  },

  "wholesale": [
    {"name": "Abarrotes La Central", "giro": "Abarrotero", "formato": "Mayoreo puro",
     "estatus": "Onboarding", "contrato": false, "credito_usd": 6500, "saldo_usd": 0,
     "potencial_usd": 18000, "zona": "Centro", "city": "Ciudad de México", "street": "...",
     "vendedor": "Steve Rep", "falta": "Firma de contrato y alta en SAT"}
  ],

  "promotions": [
    {"template": "Selectable Promotion", "slogan": "Surtido Básico Fabuloso",
     "from_days": -30, "thru_days": 365, "products": "lines", "stores": "all"},
    {"template": "Consumer Promotion", "slogan": "Fabuloso 1 L Precio Especial",
     "from_days": -10, "thru_days": 25, "products": ["lav1l"], "amount": 1200, "stores": ["wmt-mixc"]}
  ],

  "sales_folder": {
    "name": "Promociones Fabuloso Octubre",
    "promotion": 0,
    "sell_sheets": [
      {"name": "Aroma que dura", "note": "Ubicación: cabecera del pasillo de limpieza...", "images": ["lav1l"]}
    ]
  },

  "team": {
    "regional": "Vanessa Central",
    "vendedores": ["Steve Rep", "Joel Smith"],
    "promotores": ["Mario", "Lisa Xin", "Richard Green"]
  },
  "visits": {"days_back": 10, "days_fwd": 7, "per_person": 4, "no_show_rate": 0.15, "seed": 7},

  "forecast": {"enabled": true, "months_back": 6, "months_fwd": 6, "base_units": {"lav1l": 900},
               "stories": [{"type": "catalog", "store": "wmt-mixc", "add": ["lav1l"], "remove": ["lav2l"]},
                           {"type": "credit_block", "store": "wmt-norte"}]},

  "extras": {
    "assets": [{"key": "cab", "name": "Cabecera de góndola 2 m", "serial": "MRC-0001", "price_usd": 380, "install_days": -150, "contact": 1}],
    "pos": [{"description": "Góndola de arroces (6 m)", "template": "Snacks Shelf"}],
    "cases": [{"subject": "Quiebre de stock en góndola", "description": "...", "priority": "High", "origin": "Phone", "status": "New",
               "type": "Product Support", "asset": "cab", "contact": 1}],
    "orders": [{"days": -15, "delivery_days": 3, "phase": "Released", "calc": 1, "visit": 0, "lines": [{"product": "lav1l", "qty": 40}]}],
    "surveys": [{"survey": "Customer Satisfaction", "name": "Satisfacción con la exhibición", "contact": 1, "case": null}],
    "survey_site": "SDO - Consumer"
  },

  "gondola_photo": null
}
```

## Reglas por bloque

- **slug**: corto, sin espacios. Va en el nombre del manifiesto y del forecast set.
- **products**: 6–12 SKUs reales del sitio. `key` único. `family` agrupa: el script crea una línea de nivel Product por familia ("Línea <family> <brand>") para la promoción Selectable. `image_url` es opcional pero hace falta para sell sheets y la app.
- **chains / stores**: 2–4 cadenas reales del país con 1–3 tiendas cada una, repartidas en las zonas del picklist `Account.Zona__c` (cg2: Centro, Norte, Pacifico, Sureste). `template`: `Customer` para cadenas. `domain` sirve para bajar el logo.
- **postal / lat / lng** de cada tienda: la app CG Offline muestra la dirección de envío (Shipping) y el mapa usa las coordenadas. Poner coordenadas reales aproximadas.
- **anchor**: `key` de la tienda donde se cuelga Sales y el Sales Folder.
- **sales.lead**: un prospecto, **nunca** una cadena ya creada.
- **sales.opportunities**: la primera con `lines` es la principal (cotización y líneas espejo). `StageName` tiene que existir en la org: en cg2 son `Discovery`, `Qualification`, `Proposal/Quote`, `Negotiation`, `Closed Won`, `Closed Lost` (no existen `Prospecting` ni `Negotiation/Review`; `--validate-only` lo detecta).
- **sales.quote**: el script la crea con validez +30 días y la dirección de la tienda ancla (para el PDF).
- **maps** (opcional, por defecto activo): `{"count": 36, "city": "Lima", "giros": ["Bodega", "Minimarket", "Botica", "Salón de belleza"], "customer_ratio": 0.3, "enabled": true}`. Crea 30–40 cuentas simples (sin plantilla CG) con dirección de **envío y facturación** y coordenadas, repartidas por los distritos de la ciudad principal del país (`brand.country`: PE→Lima, MX→CDMX, AR→Buenos Aires, CL→Santiago, CO→Bogotá) para Salesforce Maps. `giros` son los tipos de punto de venta del rubro de la marca (el nombre sale de `<giro> <nombre de fantasía>`). Direcciones y CP de ejemplo. `"enabled": false` lo apaga. Tablas de distritos en `scripts/cg_geo.py`.
- **questions** (opcional): lista de `{"text": "¿...?", "type": "DomBool|DomSmallInteger|DomPercentScore|DomUpMiddleDown", "value": "1", "picture": false}` para reemplazar las 8 preguntas de góndola por defecto (exhibidor, frentes, % de participación, precio vs. competencia, quiebre, material POP, promoción vigente, foto). Valores: DomBool `1`/`0`, DomSmallInteger número, DomPercentScore `3|5|7|9` (se muestra 30/50/70/90 %), DomUpMiddleDown `Up|Middle|Down`.
- **wholesale** (opcional, para foco mayoreo): `estatus` ∈ `Active` (cliente activo), `Onboarding` (falta contrato/alta), `Pending` (prospecto en evaluación). `giro` y `formato` se guardan juntos en `SDO_MAPS_Segment_c__c` ("Abarrotero · Mayoreo puro"). `falta` crea una tarea abierta con ese texto.
- **promotions**: 5, una por template (Selectable, New Item Introduction, Consumer, Customer Promotion (Adv.), Campaign). `products`: `"lines"` (obligatorio para Selectable), `"all"` o lista de keys. `stores`: `"all"` o lista de keys de tiendas. Al menos una vigente hoy (`from_days` ≤ 0 ≤ `thru_days`).
- **sales_folder.promotion**: índice de la promoción a vincular (normalmente la Selectable). `images`: keys de productos con `image_url`.
- **team**: nombres exactos de usuarios activos. Si se omite, el script toma los de perfil `CGCloud_User_Profile` como promotores/vendedores y el primer `SDO-Sales` RVP como regional.
- **visits**: los promotores visitan tiendas de cadena (tareas Precio y Frentes); los vendedores visitan clientes mayoristas (si hay) o la tienda ancla (tarea Precio). Pasado → `Completed` (o `Abandoned` según `no_show_rate`), futuro → `Planned`.
- **forecast** (siempre activo; con `stories` en la tienda ancla y una segunda tienda en otra zona): crea un forecast set propio, un partner por tienda y facts por tienda × producto × mes con objetivo, sell-in, sell-out y uplift en los meses con promoción. `base_units` opcional (unidades/mes por tienda); si falta, se estima por precio.
- **products[].subcategory / variety / grade** (opcionales): arman la jerarquía de criterios 1-6 (`brand.category` = nivel 1; `subcategory` = 2, por defecto la `family`; la marca = 3; `family` = 4; `variety` = 5, por defecto el nombre; `grade` = 6, por defecto "Estándar"). `"hierarchy": false` en la raíz la omite. Los códigos son de 12 dígitos con el prefijo del país y no pueden chocar con otros productos.
- **team.app_viewers**: Usernames (no nombres: en cg2 hay dos "Mario") de quienes tienen que ver las cuentas en la app CG Offline. Por defecto, el set `APP_VIEWERS` del script; el primero queda como responsable principal. `team.vendedores/promotores` también aceptan Username.
- **team.share_org_unit** (opcional, por defecto `false`): asigna la cuenta a la unidad organizativa de los usuarios. Dejarlo en `false`: las carpetas de ventas de otras demos le llegan a toda cuenta de esa unidad.
- **forecast.stories**: `catalog` (productos `add` sin venta hasta el mes pasado y con uplift desde este mes; `remove` con forecast 0 desde el mes que viene, queda brecha) y `credit_block` (mes pasado sin pedidos, este mes con forecast 0). `store` = key de tienda. `"dashboard": false` omite el report type, los reportes y el dashboard propios.
- **extras** (también con `--extras-only` sobre una demo ya creada): `contact` es el índice en `sales.contacts`; `visit` de un pedido es el índice de las visitas completadas de la cuenta ancla (0 = la más antigua); `qty` de las líneas son **cajas** (UoM SalesUnit, precio = price_usd × pack); `case` de una encuesta es el índice en `extras.cases`. Cada caso debe llevar un `asset` propio. Las respuestas de encuesta no se crean por API: ver cg-write-map.
- **gondola_photo**: path local a una foto real de góndola con productos de la marca; se sube a la última visita completada de la tienda ancla. `null` si no hay.
