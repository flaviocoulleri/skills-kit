---
name: pc-preventa-b2bcommerce-storefront-branding
description: Aplica una maqueta o branding de cliente a un storefront B2B Commerce LWR por metadata — paleta y tipografía, header (top bar, buscador ancho, login, carro, barra de categorías), home (hero, carrusel de categorías, marcas, beneficios, banda empresa), footer rico, tarjetas de PLP y PDP — con componentes estándar + CSS, deploy granular, publish y verificación visual. Activar con "aplicá la maqueta", "aplicá el branding de X", "dale vida al footer", "se ve mal / torcido", "el botón no funciona", "hay textos en inglés", o como fase 4 del orquestador. Lo que requiere LWC a medida lo lista sin construirlo.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Branding / maqueta del storefront (fase 4)

Leé `docs/practicas/commerce-b2b-diseno-sitio.md`. Plantilla CSS: `plantillas/css/styles.base.css`.
Ejemplo publicado real: `ejemplos/estec/sitio/` (styles.css, home, themeLayout, checkout).

## Ciclo de trabajo (siempre igual)
```bash
scripts/site/site.sh retrieve work/site              # bundle + git baseline
# editar: sfdc_cms__styles/styles_css/styles.css, sfdc_cms__themeLayout/commerceLayout (header/footer),
#         sfdc_cms__view/home, detail_0ZG (PLP), detail_01t (PDP), current_checkout, brandingSet/*
scripts/site/site.sh deploy work/site <ruta de la vista>   # valida ids/placeholders, commit, deploy granular
scripts/site/site.sh publish                         # espera el BackgroundOperation
scripts/site/site.sh css-version                     # confirmá que subió la versión de styles.css (~5–10 min)
```
Un solo dueño del bundle a la vez. Otros agentes entregan parche (`git diff`).

## Qué se resuelve con estándar + CSS
- **Paleta / tipografía**: tokens en `:root` del CSS + brandingSet (fuente Google vía config nativa del
  branding set; si falla por CSP, stack de sistema).
- **Logo**: ContentAsset propio + CSS `content:url(...)` (el logo nativo del branding set no se ve
  para el invitado).
- **Header**: `layoutHeaderOne` → grid de 3 columnas (logo | buscador | íconos) + fila de categorías.
  **La columna de íconos tiene que ser `max-content`** y el menú de usuario con `z-index`; si no, la caja
  invisible del buscador tapa "Iniciar sesión" (no navega, sin error en consola). Diagnóstico:
  `document.elementFromPoint` en el centro del botón.
- **Top bar**: htmlEditor con dos bloques (beneficios | contacto) en flex `space-between`.
- **Home**: banner como tarjeta (hero), `shopCategory` (carrusel de categorías), quick order compacto,
  bandas con htmlEditor (empresa, marcas, beneficios).
- **Footer**: htmlEditor por columna + iconos por CSS `mask` (el htmlEditor **elimina `<svg>` y `<span>`**;
  deja div/p/a/img/h con style inline).
- **PLP**: tarjeta blanca, tile gris, nombre en 2 líneas (line-clamp), precio tachado `nowrap`, botón
  de ancho completo, grilla 4 columnas, filtros en tarjeta. Escribí el CSS mirando el **DOM real** de la
  tarjeta (light DOM, selectores por clase del componente).
- **PDP**: bloque de compra en tarjeta, "Detalles" expandido, labels en español.
- **Cookies**: el `consentBlanket` trae texto placeholder en inglés en **los 3 themeLayouts**
  (commerce, myAccount, checkout).

## Requiere LWC a medida (listar, no construir sin pedido)
Sidebar de cuenta en home logueado, tabla de productos frecuentes, página de cotización y "Mis
cotizaciones", complementos del carro, grillas "Ofertas" con badge, marca como eyebrow (no hay campo).

## Gotchas que rompen el publish
- Dos ids de componente con los **mismos 8 primeros caracteres** → "@view:home does not compile" en el
  publish aunque el deploy pase. Usar uuid4 completos (`site.sh deploy` lo valida).
- Variantes mobile/tablet de una vista referencian ids: si borrás un componente, limpiá sus variantes.
- `mainAppPage` puede exigir una ruta ausente → `.forceignore` de `sfdc_cms__appPage`.
- Un `scopedBrandingSetId` oscuro pinta la sección de borde a borde (no "tarjeta").
- LWR no pone `comm-page-*`: scoping por `dxpStyle_<id>` de la sección.

## Verificación
Navegador integrado como invitado, 1440 px: home, categoría raíz, hoja, PDP, búsqueda, checkout (logueado).
Buscar placeholders en inglés, imágenes rotas, elementos superpuestos (`elementFromPoint`), consola.
Errores típicos: E-30 a E-39.
