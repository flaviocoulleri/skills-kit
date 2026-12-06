---
name: pc-preventa-b2bcommerce-qa-auditor
description: Audita una demo B2B Commerce LWR antes de mostrarla — datos (productos, media, categorías, índice), comportamiento como invitado por API (categorías, búsqueda, precio oculto, PDP), revisión visual foto↔producto, y recorrido en navegador como invitado y como comprador (Login As, sin contraseñas) contra la maqueta — y devuelve un informe priorizado (bloqueantes / mejoras / OK con números). Activar con "auditá que todo esté ok", "poné un sonnet a revisar", "¿ya anda todo?", "QA de la demo", o como fase 7 del orquestador. Solo lectura: reporta, no arregla.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Auditoría QA (fase 7)

Puede correrla un subagente Sonnet en paralelo a otros trabajos (solo lectura). Si el diseño se está
modificando, separar "roto" de "todavía no aplicado" y anotar la hora de cada captura.

## A. Datos (API admin)
- Productos activos del prefijo de la demo; cada uno con ProductMedia en `productListImage` y
  `productDetailImage`; cada CMS `Published` apuntando a un asset propio; **HEAD** 200 `image/jpeg` de
  cada URL (no GET masivo: calienta el CDN).
- `ProductCategoryMedia` de todas las categorías → asset propio.
- Mínimo de productos con foto por categoría raíz (el del brief).
- Índice `Completed/Live`.

## B. Invitado (API pública, sin cookies)
```bash
python -X utf8 -E -P scripts/qa/guest_checks.py --expect-guest-price no --min-per-root 7
```
Categorías raíz y hoja con productos (sin 403/500), imágenes `/file-asset/`, precio oculto
(`PRICE_NOT_FOUND`), PDPs 200. Familias de variantes: conocidas por dar 403 al invitado (ver guest-access).

## C. Revisión visual de fotos
Hojas de contacto de TODAS las fotos finales con SKU + nombre de la demo; marcar: tipo de producto
equivocado, fondo con recuadro/escena, producto finito que no llena el tile, texto/etiquetas, duplicadas
(mismo MD5 entre SKUs), resolución baja. Comparar contra el manifiesto.

## D. Navegador
- **Invitado** (navegador integrado o incógnito; pestaña propia con `tabs_create`), 1440 px: home,
  categoría raíz, hoja, PDP, búsqueda, página 2 de búsqueda. Buscar: imágenes rotas (`naturalWidth`),
  placeholders en inglés ("Learn More", "Your subheader…", "lives here", "We're Sorry",
  "Price Unavailable"), solapamientos (`document.elementFromPoint` en el centro de cada botón del
  header: el login suele quedar tapado), CTAs que apuntan a páginas rotas, errores de consola.
- **Comprador** sin contraseña: con sesión admin abierta en el navegador,
  `https://<org>.my.salesforce.com/servlet/servlet.su?oid=<OrgId>&sunetworkid=<NetworkId>&sunetworkuserid=<UserId>&retURL=%2F`
  (el `suorgadminid` interno NO sirve para usuarios de comunidad). Después de esto, **todas las
  pestañas de ese navegador** quedan logueadas como el comprador en el dominio del sitio.
  Recorrido: home → PLP con precios → PDP → agregar al carro → carro → checkout (dirección, métodos,
  pago). **No confirmar pedidos** sin OK.
- Comparar contra la maqueta pantalla por pantalla.

## Informe (formato)
1. **Bloqueantes** (roto o feo), cada uno con evidencia (SKU/URL/respuesta API/captura) y fix sugerido.
2. **Mejoras** (fotos dudosas, diferencias con la maqueta, requiere LWC).
3. **OK** con números (88/88 productos con media, 36/36 categorías, índice Live, precio oculto 3/3…).
Guardar capturas y hojas en la carpeta de trabajo y listar las rutas.
