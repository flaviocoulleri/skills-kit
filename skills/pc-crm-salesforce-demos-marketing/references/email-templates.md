# Email & WhatsApp copy guide

The HTML is **not written by hand anymore**: `scripts/build_campaign.py` renders Archetype E
(`scripts/email_archetype_e.html` — table layout, inline CSS, `font-family` repeated on every
element, white canvas, accent from the brand) from the `email` block of the spec. Your job is only
the copy and the brand values. Archetypes A–D (dark retail, financial serif, minimal B2B,
institutional band) live in `email-archetypes-legacy.md` — only if the user names one.

## Templates (`email.template`)

- **`f` (default, "bold marketing")** — `scripts/email_archetype_f.html`: accent→dark gradient hero with pill eyebrow, marker-highlighted headline and CTA above the fold, hidden preheader, dark stat card, numbered benefit cards, ✕/✓ comparison, gradient closing CTA band, dark footer. Auto-picks dark or light text from the accent's luminance (yellow brands work). Optional `hero_image_url` adds a full-width image under the hero.
- **`e` ("clean light")** — the original white/light Archetype E. Use `"template": "e"` when the brand is very conservative.

Both take the same fields below; no spec change needed. Preview with `--dry-run` and open `<spec>.email.html`.

## Spec `email` fields → Archetype E slots

| Field | Slot / guidance |
|---|---|
| `title`, `subject` | CMS title (`Email - {Account}`) and subject line — subject with the persona's name + benefit |
| `font` | `corporate` (Arial — B2B, finance, health, institutional) or `modern` (system sans — retail, food, consumer) |
| `accent` | Real brand accent hex from the site (step 3.1). Tints are auto-derived; override with `tint_light`/`tint` only if needed |
| `brand_part1`, `brand_part2` | Wordmark split in two; part 2 is painted in the accent |
| `eyebrow` | 1–4 words, uppercase label (e.g. "Nuevo servicio", "Solo por 48 horas") |
| `headline1` / `headline2_prefix` / `headline2_highlight` | Two-line headline; the highlight is accented. Benefit-led |
| `hero` | 1–2 lines of supporting copy grounded in the brief |
| `persona_line` | Continues "Hola, **{persona_name}** — …": why they're getting this (step 3.2 story) |
| `badge` | Short highlight callout: urgency if the theme has a deadline, otherwise a real fact (event, novelty) |
| `stat_label` / `stat_value` / `stat_sublabel` | One big key fact: number, %, date. Never invent a discount the theme lacks |
| `cta_url`, `cta`, `cta2` | Real-looking URL on the account's domain with `?ref=`; two strong CTA verbs ("Quiero conocer más", "Hablemos de tu expansión") |
| `items_title`, `items_subtitle`, `items` | 2–4 `[title, subtitle]` pairs — benefits, not features |
| `cmp_title`, `cmp_neg_label`, `cmp_neg`, `cmp_pos_label`, `cmp_pos` | Before/after or without/with comparison |
| `alt_contact`, `domain`, `why` | Footer: alternate contact line, site domain, why they receive this |

Values may contain simple inline HTML (`<strong>`, `<br />`). Run with `--dry-run` first if you
want to look at the rendered `<spec>.email.html`; the script fails fast listing any missing field.

## Copy rules (apply to email and WhatsApp)

- **Marketing voice**: every headline, label and CTA leads with a benefit to the reader — persuasive, not a neutral bulletin ("Su negocio ya puede crecer sin fronteras", not "Qué es / Dónde se presentó"). Serious B2B themes too: confident language, strong CTA verbs — not emoji or slang.
- **Never invent claims**: products, prices, dates, legal terms come from the brief / site crawl. Reframe real facts, don't add new ones.
- **Persona**: greet the step 3.2 persona by first name as literal text ("Hola, Juan,"). Never write a `{!$unifiedIndividual.FirstName}` merge tag — that syntax is unvalidated.
- **Emoji**: fine for retail/consumer, sparing-to-none for finance/health/institutional.
- **Regulated industries**: add a disclaimer line in `why` (validity, "sujeto a evaluación"); don't invent a law citation — ask if unsure.
- The CMS `backgroundColor` ("Fondo de email" in the builder) is always `#ffffff` — the script already does that; it's Salesforce UI chrome, unrelated to the email design.

## WhatsApp (`whatsapp` block of the spec)

`title` = `Whatsapp - {Account}`; `button` = Quick Reply label (≤20 chars, 2–4 words, e.g. "Sí, hablemos").
Only one button is validated in the org; a list of 2–3 works structurally but is unconfirmed — say so.
Omit `button` only if the user explicitly wants plain Text (then end the body with "Responde SÍ para…").

`body` structure (plain text, `\n` line breaks, blank lines between blocks, ≤1 emoji per line):

```
Hola {persona} 👋 {optional: Soy de {Account}.}

{context line — why now, benefit-led}

{key fact on its own line}

{optional 2–4 bullets, one emoji each}

{urgency line, only if the theme has a deadline}

Tocá el botón de abajo para {action}.

{optional disclaimer for regulated offers}
```
