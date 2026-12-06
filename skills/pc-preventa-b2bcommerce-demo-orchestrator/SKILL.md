---
name: pc-preventa-b2bcommerce-demo-orchestrator
description: Orquesta de punta a punta la construcción de una demo de Salesforce B2B Commerce (LWR) a partir del brief aprobado en pc-preventa-b2bcommerce-demo-intake. Decide el orden de fases, qué se paraleliza con subagentes (Sonnet) y qué no, coordina para que dos agentes nunca editen el mismo bundle del sitio, verifica cada entrega y lleva la bitácora. Activar con "seguí con la demo", "construí la tienda", "orquestá", "paralelizá con agentes", o después de que el usuario apruebe el preview del intake. No reemplaza a las skills de cada fase: las invoca en orden.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Orquestador de demo B2B Commerce

Precondición: existe `brief.md` aprobado (si no, correr **pc-preventa-b2bcommerce-demo-intake**).
Config: copiar `CONFIG.example.env` a `.env` en la raíz del kit y completarlo (org, store, site).

## Mapa de fases y dependencias

```
0 presetup ──► 2 carga catálogo ──► 3 fotos/tiles ──► 9 reindex ──► 7 QA
     │              ▲                      ▲
     └──► 1 scraping (∥ N agentes) ────────┘
     └──► 4 branding (1 agente, ∥ con 1-3) ──► publish
     └──► 5 guest access ──► 6 checkout (parche del bundle lo aplica quien tenga el bundle)
```

| Fase | Skill | ¿Paralelizable? |
|---|---|---|
| 0 | pc-preventa-b2bcommerce-org-presetup | no (es la base) |
| 1 | pc-preventa-b2bcommerce-catalog-scraper | **sí**: 1 agente por grupo de categorías |
| 2 | pc-preventa-b2bcommerce-catalog-loader | no (un import por vez) |
| 3 | pc-preventa-b2bcommerce-product-media | **sí**: selección de fotos por grupo; el deploy/repunte lo hace uno |
| 4 | pc-preventa-b2bcommerce-storefront-branding | 1 agente dueño del bundle; corre ∥ con 1–3 |
| 5 | pc-preventa-b2bcommerce-guest-access | no |
| 6 | pc-preventa-b2bcommerce-checkout-builder | 1 agente; **no** deploya el bundle si otro lo está editando → deja parche |
| 7 | pc-preventa-b2bcommerce-qa-auditor | 1 agente solo lectura (puede correr mientras se arregla otra cosa) |
| — | pc-preventa-b2bcommerce-search-index | después de 2, 3 y 5 (y antes de la demo) |

## Cómo delegar a subagentes (patrón probado)

- Un mensaje con **N llamadas Agent en paralelo**, `model: sonnet`, `subagent_type: general-purpose`.
- Cada brief incluye: objetivo, rutas absolutas, comandos exactos, criterios de aceptación, **restricciones**
  (qué no tocar), formato de salida (archivo JSON/MD en una ruta fija) y "respuesta final: tabla corta".
- Partición por **categorías completas** (ej. 9 categorías → 3 agentes × 3). Nunca dos agentes sobre los
  mismos archivos.
- Restricciones que siempre van: no tocar la org salvo lo de su fase; no usar el navegador compartido
  (o usar una pestaña propia con `tabs_create` y pasar siempre `tabId`); no escribir contraseñas; no
  deployar el bundle del sitio si no es el dueño.
- Al volver: **verificar** (hoja de QA visual, SOQL, HEAD de URLs). Los agentes a veces eligen "por
  nombre" sin mirar la imagen o reportan cosas no verificadas: tomalo como reporte, no como prueba.
- Si un agente se corta por límite de uso: retomarlo con SendMessage ("seguí desde donde quedaste…")
  en vez de lanzar uno nuevo.
- Mensajes del usuario con feedback visual durante la corrida → reenviarlos al agente dueño de esa
  parte (SendMessage) en vez de pisarle el trabajo.

## Reglas de coordinación

1. **Un dueño por bundle del sitio.** Otros agentes preparan parches (`git diff` + JSON final) y el dueño
   (o vos, cuando el dueño terminó) los aplica con deploy granular de la vista.
2. Antes de aplicar un parche: retrieve fresco + `git apply --check`.
3. Toda acción sobre acceso de invitado (Guest) o permisos que **amplía** acceso → confirmar con el usuario.
   Las que **restringen** (ocultar precio, quitar entitlements) se documentan y se pueden revertir.
4. Cada cambio en la org: anotar Ids para poder revertir (bitácora).
5. Publicar el sitio después de cambios de bundle y de contenido; esperar el `BackgroundOperation`.

## Bitácora

Mantené `bitacora.md` en la carpeta de la demo: qué se hizo, Ids creados, gotchas nuevos, pendientes.
Al cerrar, resumen para el usuario: qué anda (verificado), qué no se probó, problemas conocidos,
qué necesita LWC a medida, decisiones pendientes del usuario. Ver `docs/bitacora/bitacora-demo-estec.md`
como ejemplo real (larga, pero con todos los gotchas).
