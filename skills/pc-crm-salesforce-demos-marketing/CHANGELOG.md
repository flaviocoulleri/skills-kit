# Changelog — pc-crm-salesforce-demos-marketing

2026-10-09: build_campaign.py + Archetype E aceptan en `email`: `logo_url` (+`logo_width`) reemplaza el wordmark por el <img> del logo real (regla de memoria), `accent_text` separa el color de texto del acento (marcas amarillas: acento #FFD500 de fondo, texto #1A1A1A) y `unsubscribe_text` para tuteo/voseo según país. Probado con Automóvil Club de Chile.

Historial movido fuera de SKILL.md en 1.8.0 para no cargarlo en cada corrida.

1.8.0 (2026-10-05): Optimización de tokens/velocidad. Nuevo scripts/build_campaign.py que arma toda la cadena (Campaign + BU + Email Archetype E + WhatsApp Quick Reply + Flow lineal + FlowRecord + links) desde un spec JSON chico, con estado re-ejecutable (<spec>.state.json) y constantes por org cacheadas (scripts/org_cache.json). Changelog movido a este archivo; arquetipos A–D movidos a references/email-archetypes-legacy.md; SKILL.md reducido. Agrega sección 'Errores conocidos' a partir del análisis de 30 sesiones previas. Validado en demos2026 con la campaña de prueba 'ZZ Test Skill - Prueba script (borrar)'.
1.8.1 (2026-10-05): Agrega al bloque final "## Flujo avanzado 1" y "## Flujo avanzado 2" — dos Flows de demo fijos por org (FlowRecord Ids en org_cache.json; en demos2026 = "Flujo avanzado 1" y "Campaña avanzada 2" de Minexus, elegido por el usuario). build_campaign.py los devuelve como links.advanced_flow_1/2.


name: pc-crm-salesforce-demos-marketing
description: >
  Builds end-to-end Salesforce marketing demo journeys following the "SDO Marketing" pattern:
  a Campaign (Parent/Child/Partner-Led record type) linked to Salesforce CMS content (an Email
  built "Use components" style on the rich Archetype E template — white/light canvas, hero,
  highlight badge, stat box, items list, comparison section — and a WhatsApp Session Message)
  orchestrated by an AutoLaunchedFlow that by default sends the email, waits a day, then sends
  the WhatsApp (a plain linear chain; an engagement-branching variant with Decisions/follow-up
  Task/forward-to-agent is available opt-in, not the default). Use this skill whenever the user
  wants to build a demo/POC marketing campaign, a CMS Email or WhatsApp Session Message content
  item, or a marketing journey Flow that sends Email/WhatsApp actions triggered by a Data Cloud
  Segment. Also trigger on mentions of ManagedContentSpace, CMS workspace/content folders,
  sendEmailMessage or sendWhatsAppMessage flow actions, "Content Workspace for Marketing Cloud",
  or campaigns using the SDO_Marketing_ParentCampaign / SDO_Marketing_ChildCampaign record types.
  Also produces, as paste-ready text (not API calls), an Agentforce Campaign Builder prompt, an
  Einstein Segment natural-language prompt, and an ideal-segment description for the same
  campaign, plus a fixed final-output block (`# Data Cloud` standing links, then `# Marketing`
  with the Campaign/Email/WhatsApp/Flow/segment links). Reverse-engineered from real working
  examples in a ProContacto demo org via the Connect and Tooling REST APIs — includes exact JSON
  payloads and documented platform limitations (CMS folders can't be created via API, existing
  CMS content can't be edited via API).
license: MIT
metadata:
  author: ProContacto
  version: "1.7.3"
  domain: platform
  triggers: marketing campaign demo, CMS email, WhatsApp Session Message, ManagedContentSpace, Content Workspace for Marketing Cloud, sendEmailMessage, sendWhatsAppMessage, SDO Marketing, marketing journey flow, Segment-triggered flow, Use components email, demo marketing journey, engagement branching, createTask, forwardToBotOrAgent, Agentforce Campaign Builder, Einstein Segment, segmento ideal, ideal segment
  role: expert
  scope: implementation
  output-format: execution
  related-skills: pc-crm-salesforce-flow-builder, pc-crm-salesforce-dev-guide, pc-delivery-presentation-builder, pc-crm-salesforce-demos-segmentos
---

<!-- Changelog
1.7.3 (2026-08-19): Promotes **Quick Reply to the default** WhatsApp message type — user follow-up
right after 1.7.2 landed the variant: "guarda esa mejora de skill. ahora los whatsapp deben tener
quick reply." Every WhatsApp this skill builds now uses a tap-to-respond button by default (the
validated single-button shape from 1.7.2); the plain Text type (`Responde SÍ para...`) is demoted
to an opt-in legacy variant, only built if the user explicitly asks for it. Updates:
`references/api-recipes.md` step 4 (Quick Reply is now the primary template, Text moved to new
§4.2), SKILL.md Core Workflow step 8 and Critical Rules, `references/email-templates.md` WhatsApp
copy pattern's CTA line.
1.7.2 (2026-08-19): Adds the WhatsApp **Quick Reply** variant (`messageType: "QuickReply"`, a
tap-to-respond button instead of "type SÍ"), per the user asking "para el whatsapp puede ser que
en vez de texto sea quick reply?" Per this skill's own "never guess the schema" rule, didn't invent
the shape — found a real pre-existing example already sitting in the org (the oldest
`sfdc_cms__whatsappSession` content, created by hand before this skill existed) via
`GET /connect/cms/contents/{contentKey}`, confirmed its exact structure (`contentBlock.attributes.actions`
→ `sfdc_cms/waSessionInteractiveActions` → a `buttons` array of `sfdc_cms/waSessionInteractiveButton`
blocks, `type: "reply"`), and templated from that. Only a single-button example was found in the
org — documented as validated for exactly one button; 2-3 buttons is a reasonable but **unconfirmed**
generalization of the same shape, flagged as such. New `references/api-recipes.md` §4.1. Fixes copy that read as a neutral corporate announcement instead of marketing
copy — user feedback on the SMS Latam email/WhatsApp: "necesito que el email y el whatsapp sean
BIEN marketinero." The facts (theme, brief, brand) don't change — only how they're framed: headlines,
hero copy, item-list labels, comparison-box labels, and CTA text must all lead with a **benefit to
the reader** and read as persuasive marketing writing, not a factual bulletin ("qué es / dónde se
presentó" is a report; "su negocio ya puede crecer sin fronteras" is marketing). This applies even
to serious B2B/institutional themes — the lever is benefit-driven, confident language and stronger
CTA verbs, not emoji or retail slang, which stay governed by the existing tone-by-industry rule.
See the rewritten "Marketing voice" note in `references/email-templates.md` and the WhatsApp copy
pattern's tone line.
1.7.0 (2026-08-19): Adds a **demo persona** to ground the campaign in a concrete story, per explicit
user request ("dame un resumen y historia de la campaña... si podés inventar una historia mejor,
por ej Juan tiene una minera..."). New Core Workflow step 3.2: invent (or ask for) a fictional
recipient — first name, plausible role/company matching the Account's real target audience from
step 3.1, and a plausible reason they're in this campaign (visited the site, matches the segment
criteria, etc.). Unlike product/service claims, which must stay real (step 3.1's site crawl), the
persona's name and story are **explicitly authorized to invent** — it's demo flavor, not a fact
about the Account. Two consequences: (1) the final output gets a new `# Historia de la Campaña`
section, between `# Data Cloud` and `# Marketing`, summarizing the target segment, the campaign's
purpose, what's being promoted, and the persona's story in prose; (2) the Email and WhatsApp
greetings now use the persona's real first name **hardcoded directly** ("Hola, Juan," not a merge
tag) — this doesn't reopen the unvalidated `$unifiedIndividual.FirstName` merge-field question
from 1.5.3/1.5.4 (still don't invent that tag), it's a different mechanism: the persona is a fixed
named demo character, not a live token resolved per-recipient. Updates: SKILL.md "Final Output
Format" template, `references/email-templates.md` "Personalization" rule and the WhatsApp
greeting line (both now say to use the persona's literal name), Archetype E's greeting slot.
1.6.2 (2026-08-19): Fixes step 3.1 undershooting when the user hands over a bare website instead
of an Account link — the skill was fetching only the homepage, which is often too thin to safely
infer a theme or ground copy without guessing (a homepage rarely lists real products/services in
enough detail; the SMS Latam session needed a separate fetch of a specific news article to find a
real, groundable theme, and that was luck, not the workflow's design). Now requires crawling the
main-nav sections (Nosotros/Quiénes Somos, Productos, Servicios, Industrias, Novedades, etc.), not
just the landing page, before inferring the theme or writing copy — see the rewritten step 3.1.
Single-page sites that expose these as in-page anchors (`#servicios` etc., like SMS Latam's own
site) already get full coverage from one homepage fetch and don't need extra requests; the crawl
only kicks in for real multi-page sites, which is the common case. Brand colors (step 3.1's other
job) still come from the homepage/header, since those rarely vary by page.
1.6.1 (2026-08-19): Replaces the theme→archetype selection logic with a single **universal
default**, on the same SMS Latam session. The user pasted a real working example (Automotriz
Berrios "no-show recovery" campaign) that turned out to be Archetype A verbatim, said the
Archetype C email just built for SMS Latam "es horrible" by comparison, and confirmed via
follow-up that (1) Archetype A's structural richness — hero, highlight badge, big-number stat box,
items list, comparison section, CTA repeated — should be the default for **every** theme, not just
retail/loyalty, replacing the old theme-mapped table; then (2) corrected the canvas: "usa
background blancos, no negros" — Archetype A is always dark by design, so this isn't Archetype A
itself but a new **Archetype E**, the same structural skeleton rebuilt on a white/light canvas
colored from the Account's own real accent (never a fixed dark/orange palette). Rebuilt the SMS
Latam email on Archetype E (new CMS content `MCTM77QY7EVVA3HEBYB7TTWZXLNM`, replacing
`MCT3FRNP2ZMBGX5FFNLMMM2RTT2Y` from earlier in the same session — the old content is orphaned, not
deleted, per the existing "CMS content can't be edited" limitation) and `PATCH`ed the Flow's
`sendEmailMessage` action to the new `contentId` (new Flow Id `301aj00003NU5rVAAT`, same pattern
as `api-recipes.md` §6.4). Also confirms empirically that "highlight badge" / "big-number stat"
slots don't have to carry literal urgency/discount copy — reused for SMS Latam as an event
citation ("Presentado en ENGAGE 2026") and a date ("12 DE JUNIO") since that theme has no
expiry/discount; keep the *structural role*, let the theme's real facts fill it. See
`references/email-templates.md` "Choosing an archetype" (now points to Archetype E by default,
A–D demoted to opt-in legacy) and the new "Archetype E — Rich/Light" section.
1.6.0 (2026-08-19): Reverts the default Flow shape from **engagement-branching** (1.3.0) back to
a **plain linear chain** — `Send Email → Wait 1 Day → Send WhatsApp → end` — no Decisions, no
follow-up Task, no `forwardToBotOrAgent`, and no second Wait. Confirmed by inspecting the actual
Flow the user built on top of this skill's own scaffold on the SMS Latam campaign (same session as
1.5.6/1.5.7): `FlowRecord` `2aFaj00000PbK4bEAF`, `FlowDefinitionId` `300aj00003Iqy2c`, org
`flavio.coulleri@demos2026.com.mx`, fetched via `SELECT ... FROM Flow WHERE DefinitionId = '...'`
→ Tooling API `GET` on the current version (`301aj00003NTnplAAD`) — `Metadata.decisions: []`,
`Metadata.waits` has exactly one entry, `Metadata.actionCalls` has exactly two (`sendEmailMessage`,
`sendWhatsAppMessage`), the WhatsApp action's `connector` is unset (nothing after it). User
instruction: "de ahora en adelante los flow deben tener esa misma estructura" — this is now the
default for every future run, not a one-off. The engagement-branching shape from 1.3.0 is **not
deleted** — kept as a documented optional variant (see "Default Flow shape" below) in case a
future demo specifically asks for branching/Task/forward-to-agent, but it is no longer what this
skill builds unprompted. Updates: SKILL.md "Default Flow shape", Core Workflow step 9 (dropped the
now-unneeded `Campaign.OwnerId` query — nothing consumes it in the linear default), "What's Left
to Activate" (dropped items that only applied to Decisions), `references/api-recipes.md` step 6
(new trimmed `flow_body.json` template), `references/data-model.md` §4.1 (documents both shapes,
linear as current default).
1.5.7 (2026-08-19): Prepends a `# Data Cloud` section, with three links, before the `# Marketing`
block from 1.5.6 — confirmed immediately after, same SMS Latam session. One of the three
(`## Data stream`, the `DataStream` list view) is a generic non-record URL, same for every run in
a given org. The other two (`## Data model`, a `DataLakeObjectInstance` record; `## Identity
resolution`, an `IdentityResolution` record) are **not derivable by query** — checked directly in
the `flavio.coulleri@demos2026.com.mx` org and found genuinely ambiguous: dozens of
`DataLakeObjectInstance` rows exist (one per source object synced into Data Cloud) and two
`IdentityResolution` rulesets exist (`Individual Identity Resolution`, the platform default, and
`Account IdRes Demo`, the one actually referenced). Picking either "the first one" or "the most
recent one" would silently show the wrong object on a re-run or a different org — this skill does
not build Data Cloud objects at all (that's `pc-crm-salesforce-demos-segmentos`'s territory), so
it has no basis to prefer one over another. Treated instead as an **org-level standing constant**:
ask the user once per org which DLO/IdentityResolution these should point to (or reuse if already
known from a prior run against that same org), never guess. The confirmed values for
`pr1782405263810` are documented in "Final Output Format" as the worked reference, the same role
`sdo-alfa` plays for the rest of this skill — not assumed portable to a different org.
1.5.6 (2026-08-19): Rewrites "Final Output Format" again per a new explicit user template, on the
SMS Latam campaign (org `flavio.coulleri@demos2026.com.mx`). Differences from 1.5.4's shape: (1)
the whole block now opens with a single `# Marketing` H1; (2) the Agentforce Campaign Builder
section is now headed `## prompt campaing builder` (verbatim, including the user's own spelling)
and leads with a link to the org's Home page (`/lightning/page/home`) before the prompt text —
there's no deep link into Agentforce Campaign Builder itself, so Home is the standing placeholder;
(3) Email/WhatsApp headers dropped their `Email:`/`WhatsApp:` prefix — just the content title now;
(4) the Flow link changed from the Flow Builder canvas URL (`/builder_flow/flowBuilder.app?flowId=`)
to the `FlowRecord` record view (`/lightning/r/FlowRecord/{flowRecordId}/view`) — the same Id
already resolved in step 10 for the Campaign↔Flow link, so no extra query is needed; (5) the
Einstein Segment section is now headed `## prompt segmento → data space:default y en el otro
account` (verbatim reminder text, not to be reinterpreted or expanded — carry it as-is) and adds a
link to the `MarketSegment` object home (`/lightning/o/MarketSegment/home`) after the prompt, for
jumping straight to where the user builds it; (6) a new empty `## Segmento` section is inserted
before the ideal-segment prose — reserved for the real `MarketSegment` record link once one is
built (e.g. via `pc-crm-salesforce-demos-segmentos`), deliberately blank when this skill runs
standalone; `Segmento ideal:` moves from being its own `##` header to a plain-text line inside
that same `## Segmento` section; (7) a new closing `## Analytics → Marketing Executive Dashboard`
section links to the generic Analytics home (`/lightning/page/analytics`) — there's no known way
to deep-link a specific dashboard without its Id, so this points at the Analytics tab itself. Also
extends the URL formulas table with these three new non-record links (Home, MarketSegment object
home, Analytics home) — none need an Id, so unlike the other four they're the same for every run
against a given org.
1.5.5 (2026-08-12): Fixes a real misunderstanding from 1.4.0, caught by the user mid-build on the
Petenatti Hogar campaign ("el background de fondo, atrás del mail, ya sería background de SF —
dejalo blanco"). The CMS content JSON's top-level `contentBody.backgroundColor` is the Email
Builder's own "Fondo de email" canvas behind the email card in Salesforce's UI — it is NOT part
of the email's own design and has nothing to do with whatever background color the `rawHtml`
itself uses. 1.4.0 wrongly conflated the two and required them to match; this field now defaults
to `#ffffff` regardless of the archetype (a dark Archetype A email keeps its own `#0a0a0a` hero
canvas inside `rawHtml`, untouched). See SKILL.md step 8, `references/email-templates.md`
"Filling these in", `references/api-recipes.md` step 3's template. Also documents a new finding
made while fixing this on a live campaign: unlike CMS content (read-only after creation), an
already-created `Flow` draft CAN be updated via a Tooling API `PATCH` with the full `Metadata`
resent — confirmed working to swap a `sendEmailMessage` action's `contentId` after the fact
without needing to rebuild the Campaign/FlowRecord link. The platform issues a new Flow Id on
each such PATCH (same `VersionNumber`, new row Id) — the `FlowRecord` link survives since it's
keyed by `ApiName`, not the row Id, but the Flow Builder link needs re-deriving. New
`references/api-recipes.md` §6.4.
1.5.4 (2026-08-12): Rewrites "Final Output Format" per explicit user preference — the closing
summary must render as real markdown `##` headers directly in the chat reply, never inside a
triple-backtick code fence (that flattened the headers into literal text and showed a gray box
instead of actual section headers). Also reorders the block: Agentforce Campaign Builder prompt
now goes first, then Campaign → Email → WhatsApp → Flow, then the Einstein Segment prompt, then
the ideal segment description last — previously the three AI Prompt Companions were appended
after all four org records as a separate fenced block.
1.5.3 (2026-08-12): Fixes a real build-time hang, not a doc gap — building `email_body.json` via
PowerShell's `ConvertTo-Json -Depth 20` over the nested ordered-hashtable component tree (step 8)
hung for minutes with climbing CPU and no output, on a payload with nothing unusual (a single
~5KB `rawHtml` string, the same component tree shape used since 1.0.0). Killed and rebuilt via
plain here-string templating with a small JSON-escape helper (`\`, `"`, newlines) substituted
into a pre-written JSON skeleton — ran instantly, byte-identical structure. `ConvertTo-Json` on
deeply nested objects containing one large string is the trigger; ordinary-sized bodies (the WhatsApp
content, the Flow body) were never affected. The "write large JSON bodies to a scratch file" rule
in Critical Rules and step 3 of `references/api-recipes.md` now say to build the file this way,
not via `ConvertTo-Json`, whenever the body embeds `rawHtml` or another multi-KB string. Also
confirms (found while writing personalization copy for a real B2B account) that there is no
validated merge-field syntax for injecting `$unifiedIndividual` fields (e.g. a first name) into
`rawHtml` — despite the contentBody using `{!$brand.*}` merge syntax elsewhere in the same payload,
guessing an analogous `{!$unifiedIndividual.FirstName}` would be inventing untested schema per the
skill's own "never guess" rule. Default to a name-independent greeting ("Hola,") until a real
working example is found; don't invent the merge tag.
1.5.2 (2026-08-12): Recalibrates both prompt shapes in `references/ai-prompt-companions.md`
against real confirmed-style examples the user provided — they were still too long/structured
(a full paragraph with tone/CTA/cadence for Agentforce, a full sentence with "quiero un segmento
de..." framing for Einstein). Agentforce Campaign Builder prompts are now 1-2 short sentences
(type + core idea + channels + one-line why), matching the confirmed example "Campaña interactiva
para clientes para recordarles los días festivos próximos, que tenga un email y un WhatsApp...".
Einstein Segment prompts are now a bare comma/"y"-joined attribute chain capped at 2-4 attributes,
no framing sentence, matching the confirmed example "Cuentas mineras con actividad reciente,
originadas en Apollo y con estado de no afiliado."
1.5.1 (2026-08-12): The Agentforce Campaign Builder and Einstein Segment prompts in
`references/ai-prompt-companions.md` were written as labeled-field templates ("Audiencia
objetivo:", a bulleted criteria list) — not actually natural language, which is the whole point
of those two prompt boxes. Rewrote both as flowing paragraphs a person would type, with an
explicit instruction not to fall back into field-by-field structure.
1.5.0 (2026-08-12): Adds a third deliverable alongside the org records: `references/ai-prompt-companions.md`,
with templates for an Agentforce Campaign Builder prompt, an Einstein Segment natural-language
prompt, and an "ideal segment" prose description — all grounded in the same theme brief and brand
colors already gathered in steps 3/3.1/4, never a second freeform brief. Both Agentforce Campaign
Builder and Einstein Segment are UI prompt boxes, not APIs, so this skill generates their input
text rather than scripting them — explicitly flagged as copy generation, not an empirically
validated recipe like the rest of the skill. The Einstein Segment prompt is deliberately separate
from `pc-crm-salesforce-demos-segmentos` (which builds a real `MarketSegment` via API and needs
exact field names) — if the user wants the segment actually created, point them there instead.
New Core Workflow step 12, extended Final Output Format.
1.4.0 (2026-08-12): Four improvements from a skill self-review. (1) Fixes a real color-mismatch
bug: the CMS content JSON's top-level `contentBody.backgroundColor` was hardcoded to `#f3f3f3`
regardless of the chosen email archetype or the Account's actual brand — visibly wrong for e.g.
Archetype A's dark `#0a0a0a` canvas, and unrelated to the client's real site colors. Adds a
required step 3.1 to fetch the Account's real website before writing the email and derive its
actual brand colors (page background, header/nav background, accent/CTA color) from the page
itself, replacing the old "pull colors if known, otherwise guess" footnote in
`email-templates.md` with a required action; `backgroundColor` must now equal the same
page/canvas color used inside `rawHtml`. (2) Adds `pc-crm-salesforce-demos-segmentos` to
related-skills and to "What's Left to Activate" #2 — that companion skill already advertises
itself as complementary to this one for building the Data Cloud Segment, but this skill never
linked back; the Segment-attachment step can now be offered as a build, not left purely manual.
(3) The "dormant lead" `exitIndividualsFromFlow` branch is no longer documented as impossible to
script — the chicken-and-egg blocker (needing the Flow's own Id) is resolved right after step 6
creates the Flow, so it's now an offered, explicitly-unvalidated follow-up
(`references/api-recipes.md` step 6.6) gated on finding a real `IndividualId` value rather than
reusing the broken placeholder from the one example on file. (4) Adds a duplicate-Campaign check
before step 1's create, so re-running the skill for the same account/theme doesn't silently
clutter the org. See SKILL.md steps 1, 3.1, 6, 8, and "What's Left to Activate" #2/#6;
`references/api-recipes.md` steps 1, 3, 6.6; `references/data-model.md` §4.1;
`references/email-templates.md` "Filling these in".
1.3.0 (2026-08-05): Replaces the linear `Send Email → Wait 1 Day → Send WhatsApp → Wait 1 Day`
Flow with an **engagement-branching** default, reverse-engineered from a real Flow the user
hand-built in Flow Builder on top of this skill's scaffold (Campaign "LEBEN - Bienvenida Nuevo
Lead", org `matias.lopez@demos2026.com.mx`): after each wait, a Decision checks whether the
recipient interacted; "yes" creates a follow-up Task (assigned to the Campaign's `OwnerId`,
confirmed to match the real build) after the email branch, or forwards the conversation to an
agent (`forwardToBotOrAgent`, channel `WhatsApp`) after the WhatsApp branch. The user's own build
also had two placeholder/unfinished pieces — Decision conditions that compared an action to
itself (always `true`) and a "dormant lead" step (`exitIndividualsFromFlow`) pointing at an
unrelated, unconfigured Flow from another campaign — confirmed with the user to be WIP, not
intentional logic; the new default keeps the always-true placeholder condition (validated to be
accepted by the API) so the scaffold stays wireable in Flow Builder, but drops the
`exitIndividualsFromFlow` step entirely (documented instead as a manual-only addition, since it
would need this same Flow's own Id, which doesn't exist yet at creation time). See
`references/data-model.md` §4 and `references/api-recipes.md` step 6.
1.2.1 (2026-07-29): Agrega una sección "Typography system" en `email-templates.md` — dos font stacks seguros (moderno/casual vs. corporativo), regla sobre cuándo usar acento serif, y una escala tipográfica (tamaño/peso/letter-spacing por rol: eyebrow, headline, body, big number, botón, fine print) para que los cuatro arquetipos mantengan jerarquía visual consistente.
1.2.0 (2026-07-29): Corrige un bug real de renderizado en `email-templates.md` — los arquetipos C y D solo declaraban `font-family` en `<body>`, que el bloque `rawHtml` de CMS pierde al no preservar el wrapper `<html>/<body>`, cayendo al serif por default (reportado como "se ve como Times New Roman" en el email de Meximares). Ahora los cuatro arquetipos repiten `font-family` en cada `p`/`span`/`td`/`a`, como ya hacían A y B.
1.1.1 (2026-07-29): Documenta que el contenido CMS existente no se puede editar vía API (PATCH/PUT/POST al recurso `/connect/cms/contents/{id}` devuelven `METHOD_NOT_ALLOWED`) — solo la creación (POST) funciona. Descubierto al intentar aplicar los nuevos arquetipos de email-templates.md a un contenido ya creado (campaña "Naviera Meximares - Recordatorio de Pago 30 Dias" en la org sdo-sales); el fix quedó como texto listo para pegar a mano en la UI.
1.1.0 (2026-07-29): Agrega `references/email-templates.md` — cuatro arquetipos de email HTML (tabla, inline CSS, header/hero/oferta/CTA/footer) genericizados a partir de ejemplos reales del usuario, más el patrón de copy de WhatsApp. Antes el email se generaba como un único párrafo de HTML plano dentro del bloque `lightning/html`; ahora se exige usar uno de los arquetipos.
1.0.0 (2026-07-27): Primera versión. Basada en la exploración e implementación real en la org sdo-alfa (flavio.coulleri.sdo.alfa@procontacto.com.mx), reconstruyendo el patrón a partir de la campaña "Farmacias de Santiago - Producto Geniol" ya existente en la org.
1.9.0 (2026-10-23): Template de email por defecto `email_archetype_f.html` (marketing bold; `"template":"e"` para el claro). build_campaign.py: validación del spec, segmento integrado (bloque `segment`), cierre generado en markdown (bloque `closing`), fix UTF-8 en Windows. SKILL.md: `--org automotive-berrios`, panel fijo en org_cache.json.
