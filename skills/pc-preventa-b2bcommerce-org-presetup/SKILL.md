---
name: pc-preventa-b2bcommerce-org-presetup
description: Deja una org lista para una demo de B2B Commerce LWR antes de cargar el catálogo — idioma/país/moneda, creación del store, acceso de invitado (Guest) completo, comprador de prueba con su permission set, y el Pricing Procedure que si falta rompe precio y carrito. Activar con "prepará la org para commerce", "creá el store", "el invitado no ve el catálogo", "no aparece el precio / no puedo agregar al carro", "Commerce_Default_Pricing_Procedure is invalid", o como fase 0 del orquestador. Detalle completo en docs/practicas/commerce-b2b-demo-presetup.md y commerce-b2b-guest-buyer-pricing-setup.md.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Presetup de org y store (fase 0)

Leé primero `docs/practicas/commerce-b2b-demo-presetup.md` (checklist en orden) y
`docs/practicas/commerce-b2b-guest-buyer-pricing-setup.md` (el porqué de cada paso).

## Checklist (en este orden)

1. **Idioma/país/moneda a nivel org** antes de crear el store (Setup → Company Information,
   State & Country/Territory Picklists, Multi-Currency si no es USD). Un store que nace en un idioma
   raro (pasó: `da`) arrastra la UI del template en inglés y obliga a reindexar por idioma después.
2. **Crear el store**: preferir el wizard "Commerce Setup Assistant" (hace la mitad de lo de abajo).
   Si se crea por CLI/API, asumir que **nada** de lo siguiente está hecho.
3. **Guest (comprador sin login)** — los 7 puntos que el wizard hace solo:
   - `Network.authenticationType = AUTHENTICATED_WITH_PUBLIC_ACCESS_ENABLED`.
   - ObjectPermissions de lectura del perfil Guest **en este orden**: Product2 → ProductCatalog →
     ProductCategory → ProductCategoryProduct (si no, `FIELD_INTEGRITY_EXCEPTION`).
   - Permission set de navegación guest de Commerce asignado al Guest User (en orgs SDO puede llamarse
     `B2B_Commerce_Guest_Browser_Access`; en una org limpia replicar sus ObjectPermissions).
   - Buyer Group **separado** para el Guest, con su `CommerceEntitlementPolicy` y
     `CommerceEntitlementProduct` explícitos.
   - Guest User Sharing Rule sobre ProductCatalog (casi siempre es Private).
   - Preferencias del sitio (Administration → Preferences): **"Allow guest users to access public APIs"**
     (`Network.enableGuestChatter`) y **"Let guest users view asset files and CMS content"**.
     En sitios LWR NO se prende solo. Sin esto todo lo del storefront da 401 al invitado.
   - Cambios que **amplían** acceso anónimo → pedir OK explícito al usuario antes.
4. **Comprador de prueba**: Account + Contact + User de comunidad, `BuyerAccount` activo
   (`BuyerStatus` puede quedar `Pending`), `BuyerGroupMember`, y el permission set de comprador (`B2BBuyer`
   o el de la org). No escribir contraseñas en formularios; para QA usar **Login As** (skill QA).
5. **Pricing Procedure**: si aparece "`Commerce_Default_Pricing_Procedure` is invalid" (precio vacío y
   carrito roto), crear el procedure **desde la plantilla** "Commerce Default Pricing Procedure" en
   Expression Set Templates y activarlo en Salesforce Pricing Setup. Es UI (builder visual), no hay atajo
   por API.
6. **País de envío**: Commerce → Store → **Administration → General Settings → Localization →
   "Supported Ship To Countries"** (solo UI) y después `WebStore.Country`. Detalle en checkout-builder.
7. **Proyecto SFDX** de la demo para versionar lo custom (campos, LWC, Apex) — ver
   `plantillas/credit-line` como estructura.

## Verificación

```bash
python -X utf8 -E -P scripts/qa/guest_checks.py --expect-guest-price no    # categorías, búsqueda, precio, PDP
```
Debe dar 200 en `product-categories/children` como invitado. Si da 401 en todo menos
`application-context` → falta la preferencia "Allow guest users to access public APIs".

## Errores típicos
Ver `errores/ERRORES.md` (sección Presetup y Guest): E-01 a E-09.
