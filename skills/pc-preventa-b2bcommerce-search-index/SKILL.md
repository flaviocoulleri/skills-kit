---
name: pc-preventa-b2bcommerce-search-index
description: Reconstruye y diagnostica el índice de búsqueda de una store B2B Commerce — del que salen las grillas de categoría, la búsqueda, los conteos y las URLs de imagen. Activar con "reindexá", "las categorías salen vacías", "la búsqueda da error 500 / search provider 404", "no aparecen los productos nuevos", "las fotos nuevas no se ven en la grilla", "el contador no coincide", o después de importar productos, cambiar entitlements o repuntar fotos, y siempre antes de una demo.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Índice de búsqueda

```bash
scripts/search/reindex.sh status     # solo lectura
scripts/search/reindex.sh            # dispara Full, espera Completed/Live, re-dispara si se traba
```

## Cuándo reindexar
- Después de: importar/activar productos, cambiar categorías, cambiar entitlements (incluido el
  invitado), repuntar fotos (el índice guarda `defaultImage.url`), cambiar ProductGrouping (el contador).
- Antes de cada demo, si pasó tiempo: el proveedor **descarta índices sin uso** aunque figuren
  `Completed/Live` → `product-search` da 500 "search provider (404 NOT_FOUND)".

## Comportamientos conocidos
- Un build sano tarda ~6–10 min. Si pasa ~15–20 min `InProgress`, disparar otro (reemplaza al trabado).
- Rate limit ~5 min entre builds.
- `SearchIndex` no es consultable por SOQL; el estado sale de
  `GET /commerce/management/webstores/<id>/search/indexes`.
- Cualquier término puede devolver "N resultados" = todo el catálogo (relevancia relajada); los
  relevantes salen primero. Para la demo, usar términos que den buen top 3.

## Verificar
`python -X utf8 -E -P scripts/qa/guest_checks.py` (sin errores por categoría, imágenes `/file-asset/`).
Errores: E-50 a E-53.
