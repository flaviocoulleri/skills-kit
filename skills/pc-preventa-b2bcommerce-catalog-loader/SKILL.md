---
name: pc-preventa-b2bcommerce-catalog-loader
description: Carga el catálogo de una demo B2B Commerce en la org — productos, categorías, precios (venta y tachado), variantes reales (padre + variaciones con atributos), entitlements por buyer group y reindexado — usando el import nativo de Commerce por API (no `sf commerce products import`). Activar con "cargá el catálogo", "importá el CSV de productos", "subí los productos a la store", "armá variantes", "no aparecen los productos en la categoría", o como fase 2 del orquestador. Detalle de modelo de datos en docs/practicas/commerce-b2b-gestion-productos.md.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Carga de catálogo (fase 2)

## 1. CSV
- Generado por `scripts/catalog/to_commerce_csv.py` (o a mano, ver `ejemplos/estec/catalogo/nexus-catalog.csv`).
- Columnas: `Product Name, Product Description, Category ("Raíz/Hoja"), ProductCode, SKU,
  Media Standard Url 1, Media Standard AltText 1, Price (sales) <CUR>, Price (original) <CUR>, Product isActive`.
- Variantes (opcional, para lucir el selector): CSV aparte con `Variation AttributeSet`,
  `Variation Parent (StockKeepingUnit)` (con paréntesis) y `Variation Attribute Name/Value N`
  (ver `ejemplos/estec/variantes/nexwire-variantes.csv`). Los atributos son campos custom de
  `ProductAttribute` (ej. `Categoria_Cable__c`) + un ProductAttributeSet.

## 2. Import
```bash
scripts/catalog/import_commerce_csv.sh work/catalog.csv
```
- `importSettings.webstore.webstoreId` anidado es lo que resuelve los alias de precio.
- Estado final `JobComplete`. Revisar `numberError` y los mensajes.
- Las imágenes del CSV quedan como URL externa: para que se vean para el invitado, sin CSP y sin
  depender de la web del cliente → **pc-preventa-b2bcommerce-product-media** (assets propios).

## 3. Entitlements y listas de precio
- Cada buyer group necesita `CommerceEntitlementProduct` por producto (el del comprador con
  `CanViewPrice=true`; el del invitado según el objetivo).
- Comprador: `BuyerGroupPricebook` → pricebook de la store. Invitado: ver guest-access (el
  `WebStorePricebook` es lo que le da precio al invitado).

## 4. Reindexar (obligatorio)
Las grillas de categoría y la búsqueda salen **del índice**, no de la base:
```bash
scripts/search/reindex.sh
```

## 5. Verificar
- `scripts/qa/guest_checks.py` (todas las categorías con productos; mínimo por raíz).
- SOQL: `SELECT COUNT(Id) FROM ProductCategoryProduct` por categoría; productos activos.

## Variantes: cuidado con el invitado
Una familia de variantes (padre `ProductClass=VariationParent`) da **403 al invitado** en el PDP y,
peor, en **cualquier listado/búsqueda cuya página la incluya** cuando se piden precios. Opciones:
dar al Guest lectura de los campos de atributo (amplía acceso → OK del usuario), sacar la familia de la
policy del invitado y de categorías visibles, o mostrar variantes siempre logueado. Ver errores E-20/E-21.
