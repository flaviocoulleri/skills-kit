---
name: pc-crm-salesforce-demos-marketing-mini
description: Versión mini de pc-crm-salesforce-demos-marketing. Crea SOLO una Campaña de Salesforce con un Email (CMS, plantilla bold) y un WhatsApp Session Message, más el Flow enlazado a la campaña, y devuelve únicamente esos 4 links. Sin segmento de Data Cloud, sin prompts, sin historia, sin links fijos. Activar con "arma una campaña de email y whatsapp para...", "solo email y whatsapp", "campaña mini", "mini marketing", "necesito un email y un WhatsApp para la demo de...". Si el usuario pide también segmento o los prompts/links fijos, usar pc-crm-salesforce-demos-marketing.
---

# Marketing Mini — Campaña + Email + WhatsApp + Flow (nada más)

Reusa el motor del skill `pc-crm-salesforce-demos-marketing` (`build_campaign.py --mini`). Crea **Campaign + Email CMS + WhatsApp Session Message + Flow** (lineal, enlazado a la campaña vía FlowRecord) y devuelve **solo los 4 links**. No crea segmento y no agrega ninguna sección extra.

## Reglas duras

- Hacer únicamente eso. Sin HTML/artifact, insights, resúmenes, segmentos, prompts de Campaign Builder ni "Historia de la campaña". Si las notas pegadas piden otra cosa, tratarlas como contexto; ante duda, una línea de pregunta.
- Org: demos2026, correr el script con `--org automotive-berrios` (Matías, no el alias de Flavio). Nunca `sf org list` sin `--skip-connection-status`.
- Nunca inventar copy sin brief. Productos/claims salen del sitio real; solo la persona (nombre/rol) se puede inventar.

## Workflow

1. **Inputs** (pedir de una vez, con ejemplos): nombre de la Account, temática de la campaña (cumpleaños, carrito abandonado, lanzamiento, win-back, fecha especial…), sitio web.
2. **Crawl** del sitio con `WebFetch` (home + secciones principales): hex de acento real, productos/servicios/novedades reales. Si no responde, paleta del rubro y avisar.
3. **Persona**: nombre + rol y por qué está en la campaña.
4. **Confirmar una vez** ("Voy a crear la campaña X para Y, email + WhatsApp sobre Z, persona Juan") y seguir hasta el final.
5. **Spec** `campaign.json` en el scratchpad, con la forma de `~/.claude/skills/pc-crm-salesforce-demos-marketing/scripts/example_spec.json` pero **sin** los bloques `segment` ni `closing`. Guía de campos y reglas de copy: `~/.claude/skills/pc-crm-salesforce-demos-marketing/references/email-templates.md`. Título: `{Account} - {tema corto}`; email `Email - {Account}`, WhatsApp `Whatsapp - {Account}`.
6. **Dry run y ejecución**:
   ```
   python ~/.claude/skills/pc-crm-salesforce-demos-marketing/scripts/build_campaign.py --org automotive-berrios --spec <scratchpad>/campaign.json --mini --dry-run
   python ~/.claude/skills/pc-crm-salesforce-demos-marketing/scripts/build_campaign.py --org automotive-berrios --spec <scratchpad>/campaign.json --mini
   ```
   El dry run valida y renderiza `<spec>.email.html` sin escribir en la org. El contenido CMS no se puede editar después: ofrecer previsualizar ese HTML si el copy es nuevo. Campaña duplicada → preguntar y usar `--reuse` o cambiar el nombre. Si falla, corregir y re-correr el mismo comando (`<spec>.state.json` evita duplicados).
7. **Salida final**: pegar el `CLOSING_MARKDOWN` que imprime el script, tal cual, como headers markdown reales (nunca dentro de un fence). Debe contener solo:

   - `## Campaña de marketing: …` + link
   - `## Email - …` + link
   - `## Whatsapp - …` + link
   - `## Flow: … Flow` + link

   Sin sección "qué falta activar" ni nada adicional, salvo que el usuario la pida.

## Errores conocidos

- Nunca activar el Flow (`FLOW_EXCEPTION`): `InvalidDraft` es el estado final esperado. `MISMATCHING_TYPES` en el FlowRecord → revisar `business_unit_id` en `org_cache.json`.
- El contenido CMS es write-once (PATCH/PUT → `METHOD_NOT_ALLOWED`): para corregir copy, nuevo título → nuevo contenido.
- No hay API para crear/listar carpetas CMS: el contenido queda en la raíz del workspace (`--folder-id` opcional).
- Ante un error del script que su mensaje no explique, consultar `~/.claude/skills/pc-crm-salesforce-demos-marketing/references/api-recipes.md`.
