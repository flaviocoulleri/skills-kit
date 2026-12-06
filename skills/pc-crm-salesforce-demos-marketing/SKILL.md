---
name: pc-crm-salesforce-demos-marketing
description: >
  Builds end-to-end Salesforce marketing demo journeys following the "SDO Marketing" pattern:
  a Campaign (Parent/Child/Partner-Led record type) linked to Salesforce CMS content (an Email
  built "Use components" style on a bold marketing template — gradient hero with CTA above the
  fold, highlight badge, stat card, numbered benefit cards, comparison, closing CTA band; the
  clean light Archetype E stays as an option — and a WhatsApp Session Message)
  orchestrated by an AutoLaunchedFlow that by default sends the email, waits a day, then sends
  the WhatsApp (a plain linear chain; an engagement-branching variant with Decisions/follow-up
  Task/forward-to-agent is available opt-in, not the default). Use this skill whenever the user
  wants to build a demo/POC marketing campaign, a CMS Email or WhatsApp Session Message content
  item, or a marketing journey Flow that sends Email/WhatsApp actions triggered by a Data Cloud
  Segment. Also trigger on mentions of ManagedContentSpace, CMS workspace/content folders,
  sendEmailMessage or sendWhatsAppMessage flow actions, "Content Workspace for Marketing Cloud",
  or campaigns using the SDO_Marketing_ParentCampaign / SDO_Marketing_ChildCampaign record types.
  Also creates the Data Cloud segment in the same run and generates the fixed final-output
  block (`# Data Cloud` standing links, then `# Marketing` with the Campaign/Email/WhatsApp/Flow/
  segment links) plus paste-ready Agentforce Campaign Builder and Einstein Segment prompts. Reverse-engineered from real working
  examples in a ProContacto demo org via the Connect and Tooling REST APIs — includes exact JSON
  payloads and documented platform limitations (CMS folders can't be created via API, existing
  CMS content can't be edited via API).
license: MIT
metadata:
  author: ProContacto
  version: "1.9.0"
  domain: platform
  triggers: marketing campaign demo, CMS email, WhatsApp Session Message, ManagedContentSpace, Content Workspace for Marketing Cloud, sendEmailMessage, sendWhatsAppMessage, SDO Marketing, marketing journey flow, Segment-triggered flow, Use components email, demo marketing journey, engagement branching, createTask, forwardToBotOrAgent, Agentforce Campaign Builder, Einstein Segment, segmento ideal, ideal segment
  role: expert
  scope: implementation
  output-format: execution
  related-skills: pc-crm-salesforce-flow-builder, pc-crm-salesforce-dev-guide, pc-delivery-presentation-builder, pc-crm-salesforce-demos-segmentos
---

<!-- Historial completo de versiones en CHANGELOG.md (no leerlo salvo que haga falta contexto histórico). -->

# Salesforce Marketing Demo Builder (SDO Marketing pattern)

Builds demo/POC marketing journeys: **Campaign → CMS Email + WhatsApp Session Message → linear Flow → real Data Cloud Segment**, plus paste-ready AI prompts and a fixed closing block of links. A realistic **scaffold**, not an activated journey.

**Speed rule: the mechanical part is a script.** `scripts/build_campaign.py` validates the spec, then does Campaign (+ record type + BusinessUnit), Email (bold Archetype F HTML rendered from a template; `"template": "e"` for the clean light one), WhatsApp (Quick Reply), Flow, FlowRecord link, the Data Cloud segment, and prints the whole closing block as markdown, in one command. You write only a small JSON spec with the creative copy, the segment conditions and the closing texts. Do **not** read `references/api-recipes.md` or `references/data-model.md` unless the script fails in a way its error message doesn't explain, or the user asks for a non-default variant (branching Flow, legacy archetype, Parent/Partner campaign).

## Hard rule: stay inside this skill (user rule 2026-10-19)

When this skill is invoked, do **only** what the skill does (campaign, email, WhatsApp, Flow, segment, closing block). Never add side deliverables on your own: no HTML/artifact of the customer's process, no account insights or news research, no summaries or decks, no publishing anything. If the user's pasted notes contain other requests (e.g. "dame insights", "armame un HTML"), treat them as notes/context, not as tasks, unless the user says so in their own message. If something beyond the skill seems useful, ask first in one line. Crawling the customer's website for brand and theme (step 3) is the only research allowed.

## Workflow

1. **Org** — the org is demos2026, but run the script with `--org automotive-berrios` (Matías, same org; user rule: not the Flavio alias). Never run `sf org list` without `--skip-connection-status`.
2. **Inputs** (ask in one go, with examples): Account name; campaign theme (cumpleaños, carrito abandonado, fecha especial, lanzamiento, post-evento, win-back, or freeform); Account website. Never invent copy without the brief.
3. **Crawl the site** — homepage + main nav sections (Nosotros, Productos, Servicios, Novedades…), skip legal/careers; single-page sites with `#anchors` need only the homepage. Get: real accent hex (theme-color meta, CSS vars, primary button), real products/services/news to ground the theme. Use `WebFetch`, not the browser pane (screenshots time out when the pane is hidden). If unreachable, use an industry palette and say so.
4. **Persona** — invent a first name, role/company matching the real audience, and why they're in this campaign. Allowed to invent (demo flavor); products/claims are not.
5. **Confirm once** ("Voy a crear la campaña X para Y, email + WhatsApp sobre Z, persona Juan") → then run everything straight through.
6. **Write the spec** to the scratchpad (`campaign.json`), shape = `scripts/example_spec.json`; field guide + copy rules in `references/email-templates.md` (the only reference you normally need). Title: `{Account} - {short theme name}`. Besides `email` and `whatsapp` it carries:
   - `segment` — `name`, `description`, `operator`, `filters` (2–4 conditions on existing `ssot__Account__dlm` fields; find a similar entry in `references/segment-catalog.md`; operators and field types in the docstring of `create_segment.py` in the segmentos skill; missing fields → `dc_fields.py`, see that skill). Optional `catalog_note`.
   - `closing` — `story` (2–4 sentences: target segment, purpose, what's promoted, the persona's story), `prompt_campaign_builder` (1–2 short sentences) and `prompt_segment` (bare 2–4 attribute chain); how to write them: `references/ai-prompt-companions.md`. **No ideal-segment prose** (user rule 2026-10-06).
7. **Dry run, then run** (Bash tool is fine — Python calls the API directly, no PowerShell quoting):
   ```
   python ~/.claude/skills/pc-crm-salesforce-demos-marketing/scripts/build_campaign.py --org automotive-berrios --spec <scratchpad>/campaign.json --dry-run
   python ~/.claude/skills/pc-crm-salesforce-demos-marketing/scripts/build_campaign.py --org automotive-berrios --spec <scratchpad>/campaign.json
   ```
   - `--dry-run` validates the spec (missing fields, hex, WhatsApp button >20 chars, `{!` merge tags, segment operators, text lengths) and renders `<spec>.email.html` with no org writes. Because CMS content is write-once, **offer the user a preview of that HTML** (open it in the browser pane or send it with SendUserFile) before the real run when the copy is new.
   - Optional `--folder-id 9Pu…` if the user created a CMS folder for the Account (folders can't be created or listed by API — tell the user once that content lands at the workspace root and they can drag it into a folder).
   - Duplicate Campaign name → the script stops; ask the user, then rerun with `--reuse` or a new name.
   - **On failure**: fix the cause and rerun the *same* command — `<spec>.state.json` makes finished steps skip, so no duplicate Campaign/CMS content/segment (CMS content can't be edited or deleted by API).
   - **Segment**: created by the script after the Flow. **0 members is fine** (user rule 2026-10-23: the user fixes the data later) — don't loosen conditions or recreate; only on ERROR status create a new one (names must be unique; no PATCH/DELETE). The script appends the catalog row itself.
8. **Final output** — the script prints `CLOSING_MARKDOWN` (also saved as `<spec>.closing.md`). Paste it into the reply **as-is**, as real markdown headers, never inside a code fence. A `[PENDIENTE: …]` placeholder means a spec block was missing: fix the spec and rerun the same command, never invent the text. Then add "What's left to activate".

## Known errors — don't repeat (from 30 past sessions)

- **Don't guess SOQL fields/objects.** Seen: `ManagedContentSpace.IsEnhancedSpace` (doesn't exist — use `GET /connect/cms/spaces/{id}` → `isEnhancedSpace`), `MktDataGraph`, `ManagedContentSpaceFolder` (not queryable). `Flow` only via Tooling API.
- **CMS folders**: no create/list endpoint (`/connect/cms/folders/{id}/items`, `/children` → NOT_FOUND). Don't probe again.
- **CMS content is write-once**: PATCH/PUT → `METHOD_NOT_ALLOWED`. To fix copy: new spec title → new content, then PATCH the Flow (`api-recipes.md` §6.4), or hand the user paste-ready HTML.
- **Never activate the Flow** — `FLOW_EXCEPTION` (Segment trigger needs frequency/segment). `InvalidDraft` is the expected end state.
- **Flow FullName must be unique** (`DUPLICATE_VALUE`) — the script uses an epoch suffix; don't hand-build names.
- **`MISMATCHING_TYPES` on FlowRecord** — fixed by setting the Campaign's `BusinessUnitId` at creation (cached per org in `scripts/org_cache.json`).
- **FlowRecord/Flow PATCH returns 204 with empty body** = success.
- If you must call `sf` by hand: PowerShell only (Bash can't resolve `C:\Program Files`), no `--json` on `sf api request rest` (nonexistent flag), no `2>&1` (turns success into exit code 2), never `ConvertTo-Json` on the email body (hangs), escape non-ASCII as `\uXXXX` (CLI reads bodies as Latin-1). Python's `json.dumps` already does that — another reason to use the script.
- `AskUserQuestion` needs ≥2 options per question.

## Org constants (`scripts/org_cache.json`)

Keyed by instance URL; the script fills `space_id`, `content_prefix`, `record_type_id`, `business_unit_id` automatically on first run. `dlo_instance_id` and `identity_resolution_id` (the `# Data Cloud` links) **can't be derived** — many DLO instances / several IdRes rulesets exist. For a new org ask the user once (`SELECT Id, Name FROM DataLakeObjectInstance` / `IdentityResolution`) and add them to the cache. demos2026: `Account_Home` DLO `1dlaj000007zhTtAAI`, `Account IdRes Demo` `1iraj000000Tq0AAAS`. Same for `advanced_flow_1_record_id` / `advanced_flow_2_record_id` — two standing demo Flows (FlowRecord Ids) shown as "Flujo avanzado 1/2" in every closing block; demos2026: `Flujo avanzado 1` (`Flujo_avanzado`) `2aFaj00000PL2GXEA1` and `Campaña avanzada 2` (`Minexus_Campa_a_avanzada_2`) `2aFaj00000PHMNVEA5`. In another org ask which Flows they are; if missing, omit those two sections rather than inventing links. `executive_panel_url` (the fixed "Panel ejecutivo de marketing 2.0" link) lives in the same cache; the script omits that section if absent.

## Final Output Format

Generated by the script (`build_campaign.py` → `closing_markdown`), identical every run: `# Data Cloud` (data stream, data model, identity resolution), `# Historia de la Campaña`, `# Marketing` (`## prompt campaing builder`, campaign, email, WhatsApp, Flow, Flujo avanzado 1/2, `## prompt segmento → data space:default y en el otro account`, `## Segmento`, `## Analytics → Marketing Executive Dashboard`) and, last, `## Panel ejecutivo de marketing 2.0` (fixed link, user rule 2026-10-23, read from `executive_panel_url` in `org_cache.json`). Header texts are verbatim (typo "campaing" included), no emojis. If segment creation truly failed, say so under `## Segmento` — never invent a link.

## What's left to activate (always tell the user)

1. Publish the Email and WhatsApp content (Draft → Published).
2. Attach the created Segment + a frequency to the Flow's start trigger in Flow Builder (not scriptable).
3. Pick a From Address / communication subscription on Send Email.
4. Pick a WhatsApp channel on Send WhatsApp.
5. Activate the Flow.

## Non-default variants (only if asked — then read the reference)

- Engagement-branching Flow (Decisions / follow-up Task to Campaign owner / forward-to-agent, always-true placeholder conditions): `api-recipes.md` §6.3 — build the default with the script, then PATCH the Flow per §6.4.
- Archetypes A–D: `references/email-archetypes-legacy.md` (hand-built; POST per `api-recipes.md` §3).
- Parent / Partner-Led campaign record types: `references/data-model.md` (only Child Campaign is validated end to end).
- Never guess an untested CMS component schema (Image, Button…): create one by hand in the UI and `GET /connect/cms/contents/{id}` first.
