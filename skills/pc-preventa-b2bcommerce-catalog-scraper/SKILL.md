---
name: pc-preventa-b2bcommerce-catalog-scraper
description: Scrapea el catálogo de la web del cliente (Shopify, VTEX, WooCommerce, Magento o cualquier sitio con schema.org/JSON-LD) para armar el catálogo de una demo B2B Commerce, repartiendo el trabajo entre N subagentes en paralelo por categoría, y consolida un products.jsonl deduplicado y balanceado (N productos por categoría) con nombre, código, marca, categoría, precio, imágenes y URL. Activar con "scrapeá los productos de <web>", "sacá el catálogo de la web del cliente", "cargá todos los productos de su página", "paralelizá el scraping", o como fase 1 del orquestador. La salida alimenta a pc-preventa-b2bcommerce-catalog-loader y pc-preventa-b2bcommerce-product-media.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Scraping del catálogo del cliente (fase 1)

Script: `scripts/catalog/scrape_site.py` (detecta plataforma; API pública cuando existe, si no sitemap +
JSON-LD). Verificado sobre Magento (búsqueda + imagen original). Shopify/VTEX/Woo usan sus APIs públicas
estándar; si la web bloquea bots (403/429) ver "Plan B".

## 1. Mapear categorías y repartir

```bash
python -X utf8 -E -P scripts/catalog/scrape_site.py detect <web>
python -X utf8 -E -P scripts/catalog/scrape_site.py list-categories <web> > work/categorias.jsonl
```
- Elegí las categorías raíz del brief y, por cada una, 1–3 URLs de categoría o 2–3 términos de búsqueda
  (Magento/Woo/VTEX aceptan `--query`; VTEX también `--category-id`).
- Partí por **categorías completas** entre N agentes (N = el del brief; 3 suele alcanzar para 9 categorías).

## 2. Lanzar N subagentes en paralelo (un mensaje, N llamadas Agent, model sonnet)

Plantilla de brief por agente:

```
Scrapeá productos de <web> para una demo B2B Commerce. Tus categorías: <Cat A>, <Cat B>, <Cat C>.
Kit en <KIT>. Por cada categoría corré:
  python -X utf8 -E -P <KIT>/scripts/catalog/scrape_site.py scrape <web> --platform <plat> \
     --category-url <url>  (o --query "<término>" ...) --category-label "<Raíz>/<Hoja>" \
     --max 60 --delay 0.6 --out <WORK>/scrape/<agente>.jsonl
Objetivo: ≥ <M> productos por categoría hoja, de tipos variados (no 20 variantes del mismo modelo),
con imagen grande. Si una consulta trae basura, probá sinónimos locales (2–3 intentos).
No toques Salesforce ni otros archivos fuera de <WORK>/scrape/. No uses el navegador compartido.
Si el sitio devuelve 403/429: bajá --delay a 2 y avisá; no intentes evadir bloqueos.
Respuesta final: tabla categoría → cantidad, y problemas.
```

## 3. Consolidar y balancear

```bash
cat work/scrape/*.jsonl > work/products.jsonl
python -X utf8 -E -P scripts/catalog/to_commerce_csv.py work/products.jsonl work/catalog.csv \
   --currency <CUR> --per-category <M> --sku-prefix <PFX> [--category-map work/catmap.json] [--brand-map ...]
```
- `catmap.json` alinea las categorías de la web al árbol de la demo ("Raíz/Hoja").
- Si la web no muestra precios (B2B con precio oculto) el conversor genera precios plausibles estables;
  avisalo en la demo.
- Marcas: reales si el cliente es dueño de la web; si la demo usa marcas ficticias, `--brand-map`.
- Revisá el CSV: nombres sin basura HTML, sin duplicados, imagen presente en cada fila.

## Plan B (sitio que bloquea o es 100% JS)
1. Navegador (Claude in Chrome / navegador integrado): abrir la categoría, leer con `get_page_text` o
   `read_page`, y extraer con `javascript_tool` (JSON-LD o `window.__NEXT_DATA__`/`__STATE__`).
2. Retail alternativo con fotos sobre blanco del mismo rubro (ver media `--provider falabella`).
3. Catálogo ficticio representativo (ver `ejemplos/estec/catalogo/nexus-catalog.csv`) + fotos por SKU.

## Legal / ético
Datos públicos de la web del propio cliente para una demo interna. Respetar robots/rate limits, no
loguearse, no evadir protecciones. Fotos de terceros: preferir las del cliente o licencias libres.
