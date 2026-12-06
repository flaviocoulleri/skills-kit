---
name: pc-preventa-b2bcommerce-guest-access
description: Define y verifica qué ve el visitante sin login en un storefront B2B Commerce LWR — navegación de catálogo y búsqueda, precio oculto ("Inicia sesión para ver el precio") o visible, PDPs, variantes — y diagnostica los 401/403/500 típicos del invitado. Activar con "el invitado no ve productos", "se ven los precios sin loguearse", "ocultá el precio a invitados", "la categoría da error sin login", "We're Sorry… can't find any products", o como fase 5 del orquestador. Cambios que AMPLÍAN acceso anónimo requieren OK explícito del usuario.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Acceso de invitado (fase 5)

## Modelo
Guest User del sitio → `GuestBuyerProfile` → **Buyer Group propio** → `CommerceEntitlementPolicy`
(`CanViewProduct`, `CanViewPrice`) + `CommerceEntitlementProduct` por producto. Pero OJO:

- **El precio del invitado sale del `WebStorePricebook`** (lista a nivel store), no de su buyer group.
  `CanViewPrice=false` en la policy **no alcanza**: si el WebStorePricebook está activo, el invitado ve
  precio. Para ocultarlo: `WebStorePricebook.IsActive = false` (el comprador sigue con su
  `BuyerGroupPricebook`). Verificar ambos lados por API:
  - invitado: `POST <SITE>/webruntime/api/services/data/vXX/commerce/webstores/<id>/pricing/products?asGuest=true`
    → `PRICE_NOT_FOUND`.
  - comprador: `POST /services/data/vXX/commerce/webstores/<id>/pricing/products?effectiveAccountId=<acc>` → precio.
- Label de "sin precio": atributo `unavailablePriceLabel` de `productPricingDetails` (vistas PLP/PDP).

## Diagnóstico rápido
| Síntoma (como invitado) | Causa | Fix |
|---|---|---|
| Todo 401 salvo `application-context` | "Allow guest users to access public APIs" apagado | Administration → Preferences (UI) |
| `product-search` 500 "search provider (404 NOT_FOUND)" | índice descartado por inactividad | reindex |
| Grilla vacía sin mensaje | índice vacío/viejo | reindex |
| 403 INSUFFICIENT_ACCESS en una categoría/búsqueda | la página incluye un producto **VariationParent** y se piden precios | ver abajo |
| Fotos rotas solo para invitado | asset sin `IsVisibleByExternalUsers` o "view asset files" apagado | assets propios + preferencia |
| Ve precio | WebStorePricebook activo | desactivarlo |

## Variantes y el invitado
PDP del padre y variaciones → 403 al invitado ("CRUD isn't configured correctly"); y cualquier listado
o búsqueda cuya página incluya el padre falla con 403 cuando la grilla pide precios
(`includePrices:false` funciona). Opciones, de más a menos limpia:
1. Dar al Guest lectura de los campos de atributo de variación (`ProductAttribute.<Campo>__c`) vía
   permission set → **amplía acceso anónimo: pedir OK**.
2. Sacar la familia de la policy del invitado (borrar variaciones primero, después el padre) **y** de
   las categorías que el invitado navega (si no, sigue apareciendo en la grilla). Reindexar.
3. Mostrar variantes siempre logueado (documentarlo en el guion).

## Verificación
`python -X utf8 -E -P scripts/qa/guest_checks.py --expect-guest-price no` → sin errores por categoría.
Errores típicos: E-01 a E-09, E-20, E-21.
