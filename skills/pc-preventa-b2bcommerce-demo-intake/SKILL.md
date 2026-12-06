---
name: pc-preventa-b2bcommerce-demo-intake
description: Punto de partida para armar una demo de Salesforce B2B Commerce (LWR) para un cliente. Pide los datos de la cuenta (marca, web, objetivo, país, moneda, maqueta/branding, org destino, cuántos agentes paralelos), inspecciona la web del cliente, y devuelve un PREVIEW del plan (qué se va a construir, cuántos productos/categorías, qué agentes corren en paralelo, riesgos y tiempos) para aprobar ANTES de tocar la org. Activar con "armá una demo de commerce para X", "quiero una tienda B2B de demo", "demo B2B commerce", "arrancá la demo de <cliente>", "scrapeá la web de X para la demo", o cuando el usuario pase una web de cliente + una org para montar un storefront. Después del OK, delega en pc-preventa-b2bcommerce-demo-orchestrator.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Intake de demo B2B Commerce

Objetivo: en **una sola ronda** juntar todo lo que hace falta, mirar la web del cliente y devolver un
**preview** del plan. Nada se crea en la org en esta etapa.

## 1. Preguntar (una sola ronda, con AskUserQuestion o en un mensaje)

Agrupá las preguntas; ofrecé defaults y no preguntes lo que ya esté en la conversación o en archivos.

| Dato | Para qué | Default si no responden |
|---|---|---|
| **Cliente / marca** (nombre comercial) | naming, textos, logo | — (obligatorio) |
| **Web del cliente** (URL de la tienda o catálogo) | scraping de productos, fotos, sucursales, branding | — (obligatorio) |
| **Objetivo de la demo** (qué tiene que "vender": precio oculto a invitados, compra con crédito, cotizaciones, retiro en sucursal, variantes, búsqueda, agente IA…) | priorizar fases | catálogo + precio oculto + checkout simple |
| **Audiencia y fecha** de la demo | cuánto pulido / qué se deja fuera | — |
| **País / idioma / moneda** | ship-to countries, idioma del store, moneda del pricebook | país de la web, es, moneda local |
| **Maqueta o branding** (PDF/Figma/capturas, paleta, logo) | storefront-branding | inferir de la web |
| **Marcas en la demo**: reales (las de la web) o ficticias | nombres y fotos | reales si el cliente es el dueño de la web |
| **Alcance de catálogo**: categorías raíz y mínimo de productos por categoría | scraping y balanceo | todas las raíz de la web, 7–9 por categoría |
| **Org destino** (alias sf CLI) y si ya tiene **WebStore** creado | presetup | pedir alias; si no hay store, se crea |
| **Comprador de prueba** (nombre empresa/contacto) y condiciones (línea de crédito, condición de pago) | buyer + checkout | "Empresa Demo SpA", crédito 1.000.000 a 30 días |
| **Sucursales / bodegas** (retiro en tienda) | checkout | scrapear de la web (página "sucursales"/"contacto") |
| **Paralelismo**: cuántos agentes en paralelo (y modelo) | scraping, selección de fotos, QA | 3 agentes Sonnet (≈ 1 por 3 categorías) |

Reglas:
- **No pidas contraseñas.** Para QA logueado se usa "Login As" desde la sesión admin del usuario.
- Si el usuario pasa una maqueta, leela (PDF por páginas) y listá pantallas: home invitado, home logueado,
  PLP, PDP, carro, checkout, cotización, mi cuenta.

## 2. Reconocimiento rápido (solo lectura, ~2 min)

```bash
python -X utf8 -E -P scripts/catalog/scrape_site.py detect <web>            # shopify | vtex | woo | magento | jsonld
python -X utf8 -E -P scripts/catalog/scrape_site.py list-categories <web>   # árbol / links de categorías
python -X utf8 -E -P scripts/catalog/scrape_site.py scrape <web> --query "<término típico>" --max 5 --out /tmp/muestra.jsonl
```
- Contá categorías raíz y estimá productos por categoría.
- Mirá 3–5 productos de muestra: ¿traen marca, código, precio, imagen grande sobre blanco?
- Si la web responde 403/429 o es 100% JS: anotarlo → plan B con navegador (Claude in Chrome) y JSON-LD.
- Buscá páginas de **sucursales**, **medios de pago**, **despacho** (para checkout) y el **logo**.
- Org: `sf org display -o <alias>`; si hay store: `sf data query -q "SELECT Id, Name, Country, DefaultLanguage FROM WebStore"`.

## 3. Devolver el PREVIEW (y esperar OK)

Formato (corto, en tabla), por ejemplo:

```
DEMO B2B COMMERCE — <Marca>      Org: <alias> · Store: <nuevo|existente> · País/moneda: CL/CLP
Objetivo: <1 línea>
Web: <url> (plataforma: magento) · 9 categorías raíz · ~1.400 productos en la web → demo: 9×9 = 81 SKUs
Marcas: reales · Fotos: de la web del cliente (fallback: retail con fondo blanco / Wikimedia)
Maqueta: 11 pantallas → estándar: home, PLP, PDP, carro, checkout · a medida (LWC): cotización, mi cuenta

Fase                          Skill                                   Agentes        Tiempo aprox.
0 Presetup org/store/guest    pc-preventa-b2bcommerce-org-presetup    1 (vos)        30–60 min
1 Scraping catálogo           pc-preventa-b2bcommerce-catalog-scraper 3 Sonnet ∥     15–30 min
2 Carga catálogo + índice     pc-preventa-b2bcommerce-catalog-loader  1              15 min
3 Fotos + tiles categoría     pc-preventa-b2bcommerce-product-media   3 Sonnet ∥     30–45 min
4 Branding / maqueta          pc-preventa-b2bcommerce-storefront-branding 1 Sonnet (∥ con 3)  1–2 h
5 Acceso invitado / precios   pc-preventa-b2bcommerce-guest-access    1              15 min
6 Checkout (crédito, retiro)  pc-preventa-b2bcommerce-checkout-builder 1 Sonnet      1 h
7 Auditoría QA                pc-preventa-b2bcommerce-qa-auditor      1 Sonnet       15 min
Riesgos: <ej. web bloquea bots; moneda USD vs CLP; variantes rompen listados de invitado>
Necesito de vos: <ej. sesión admin abierta en Chrome para Login As y ship-to countries>
¿Arranco?
```

Reglas del preview:
- Decí qué **NO** se puede hacer con componentes estándar (requiere LWC) y qué queda fuera.
- Marcá las dependencias: el scraping y la selección de fotos se paralelizan; **un solo agente** edita el
  bundle del sitio a la vez (otro que necesite tocarlo deja un parche).
- Estimá costo: N agentes × fases. Si el usuario tiene límites de uso, sugerí menos agentes.

## 4. Guardar el brief

Escribí `brief.md` en la carpeta de trabajo de la demo con las respuestas y el plan aprobado (ver
`ejemplos/estec/brief.md`). Todas las skills siguientes leen ese brief. Luego invocá
**pc-preventa-b2bcommerce-demo-orchestrator**.
