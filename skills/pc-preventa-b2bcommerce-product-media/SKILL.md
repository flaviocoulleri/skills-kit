---
name: pc-preventa-b2bcommerce-product-media
description: Pone fotos reales y limpias a todos los productos y categorías de una demo B2B Commerce — busca candidatas por SKU (web del cliente, retail con fondo blanco, Wikimedia), las hace elegir por subagentes en paralelo con hojas de contacto, las recorta y normaliza al tile de la maqueta, las sube como ContentAssets propios de la org (visibles al invitado, sin CSP), repunta el CMS de cada producto/categoría y reindexa. También genera los tiles de categoría sin texto quemado. Activar con "cargale fotos a los productos", "faltan imágenes", "las fotos se ven torcidas/finitas/con fondo", "las tarjetas de categoría se ven mal", "recortá las fotos", o como fase 3 del orquestador.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Fotos de producto y tiles de categoría (fase 3)

Scripts en `scripts/media/`. Config en `.env` (`ASSET_PREFIX`, `CAT_ASSET_PREFIX`, `TILE_BG`, `SITE_URL`).
Ejemplo real completo: `ejemplos/estec/fotos/` (82 fotos + manifiesto con origen y licencia).

## Arquitectura (por qué así)
- Cada producto tiene `ProductMedia` (grupos `productListImage` y `productDetailImage`) →
  `ElectronicMedia` = contenido CMS `sfdc_cms__image` cuyo `contentBody.sfdc_cms:media.source` es una
  **URL** a `<SITE_URL>/sfsites/c/file-asset/<ContentAsset>`. Las variaciones pueden compartir la del padre.
- Se cambia la foto **repuntando esa URL** a un ContentAsset nuevo. No se tocan ProductMedia.
- **Nombre nuevo de asset por cada cambio** (`--suffix v2`): la URL file-asset queda cacheada 24 h en el
  CDN; re-deployar el mismo asset no refresca lo que ve el usuario.
- ContentAsset se crea por **metadata** (`build_assets.py` + deploy), no por REST.
- El **índice guarda la URL de la imagen** → reindexar al final.

## Pipeline

1. **Consultas por SKU** → `work/queries.json` = `{"SKU": ["descripción", ["consulta 1", "consulta 2"]]}`.
   Términos locales y cortos (2–3 palabras). Ejemplo: `ejemplos/estec/fotos/queries.py`.
2. **Candidatas** (por proveedor, se pueden acumular con `--append`):
   ```bash
   python -X utf8 -E -P scripts/media/search_candidates.py work/queries.json work/cands --provider magento --base <web>
   python -X utf8 -E -P scripts/media/search_candidates.py work/queries.json work/cands --provider falabella --base https://www.sodimac.cl/sodimac-cl --only SKU1,SKU2 --append
   python -X utf8 -E -P scripts/media/search_candidates.py work/queries.json work/cands --provider wikimedia --only SKU3 --append
   ```
   Si el catálogo viene del scraper: `--provider site-jsonl --jsonl work/products.jsonl`.
3. **Hojas de contacto** (una por SKU, candidatas numeradas):
   `python -X utf8 -E -P scripts/media/download_and_sheets.py work/cands/<SKU>.json work/img work/sheets <SKU>`
   (o un loop por todos). Bajá a carpeta propia: son archivos no confiables (validá con PIL, nunca ejecutar).
4. **Elección en paralelo** — N subagentes Sonnet, cada uno con un grupo de categorías. Brief:
   ```
   Elegí la mejor foto por SKU mirando <WORK>/sheets/<SKU>.jpg (Read). Criterios en orden:
   1) mismo TIPO de producto que la descripción; 2) foto limpia: fondo blanco/transparente, producto
   entero y centrado, sin collage/banners/texto grande, sin fondo negro; 3) lado menor ≥500px;
   4) no repetir imagen entre SKUs (ojo: mismo modelo de distinto tamaño suele tener la MISMA foto).
   Si nada sirve, re-buscá (search_candidates.py --append) con sinónimos locales; máx. 3 intentos.
   Mirá TODAS las hojas, no elijas por nombre. Salida: <WORK>/picks/<grupo>.json =
   {"SKU": {"idx": n, "file": "<ruta>", "source": "<url>", "name": "...", "brand": "...", "code": "...",
            "confidence": "alta|media|baja", "crop_right": 0.76?, "note": ""}}
   No toques Salesforce ni el navegador compartido.
   ```
5. **Procesar** (recorte de fondo, 900x900, producto al 80%, fondo del tile; `crop_right` para retail
   con columna de íconos; `erase` para tapar badges):
   `python -X utf8 -E -P scripts/media/process.py work/out work/picks/*.json` → revisá `work/out/_qa.jpg` **vos**.
   Rechazá: productos finitos que no llenan el tile, fotos "en contexto" con fondo, recuadros grises,
   duplicadas, texto/etiquetas. Para fondos grises: flood-fill de las esquinas a blanco en la fuente.
6. **Deploy + repunte**:
   ```bash
   python -X utf8 -E -P scripts/media/build_assets.py work/out work/deploy [--suffix v2]
   (cd work/deploy && sf project deploy start -o $SF_ORG -d force-app --wait 20)
   python -X utf8 -E -P scripts/media/repoint_cms.py products work/out [--suffix v2] --code-like '<PFX>%'
   scripts/search/reindex.sh
   ```
7. **Tiles de categoría** (raíz y subcategorías): foto de un producto representativo, SIN texto
   (el componente ya pinta el nombre; un PNG con título se ve duplicado):
   ```bash
   python -X utf8 -E -P scripts/media/cat_tiles.py work/out work/tiles work/tiles_map.json
   python -X utf8 -E -P scripts/media/build_assets.py work/tiles work/deploy_tiles --names-as-is
   (cd work/deploy_tiles && sf project deploy start -o $SF_ORG -d force-app --wait 20)
   python -X utf8 -E -P scripts/media/repoint_cms.py categories work/tiles/mapping.json
   ```
8. **Manifiesto**: CSV con SKU → origen, marca/producto real, licencia, autor, fuente (Wikimedia CC BY/BY-SA
   exige atribución). Guardalo con las fotos finales en la carpeta de la demo (el scratch se borra).

## Verificación
- `scripts/qa/guest_checks.py`: todas las `defaultImage.url` apuntan a `/file-asset/`.
- HEAD (no GET masivo) de cada URL: `curl -sSI <url>` → 200 image/jpeg. Un GET por la URL pública
  calienta el CDN con la versión vigente y prolonga la staleness.
- Mirar 2–3 grillas en el navegador.

Errores típicos: E-10 a E-16 en `errores/ERRORES.md`.
