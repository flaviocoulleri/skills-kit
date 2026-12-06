# ProContacto Design System

> Identity & UI guidelines for **ProContacto** — *Aliados en tu transformación.*

ProContacto is a B2B technology services company headquartered in Mexico, operating across LATAM (AR · MX · CO). They are a **Salesforce Partner** that provides **integrated technology solutions** ("Soluciones tecnológicas integrales"): consulting, Salesforce implementation, custom Software Factory, AI integration, and commercial-team enablement, packaged as a single end-to-end engagement rather than a roster of point services.

Their stated competitive advantage: **integrated · personalized · certified · technology-of-first-rank**, executed by a single accountable team.

This repository is the canonical source for ProContacto's brand and product UI: visual foundations, copy doctrine, brand assets, and React UI kits for the marketing site and commercial deck.

---

## Sources

- **`uploads/manual_marca_procontacto_2026.pdf`** — *Manual de Marca ProContacto 2026* (44 pages). The authoritative brand guide. Image-rendered PDF; per-page extracts in `uploads/pages/` (low-res reference).
- **<https://www.procontacto.com.mx/>** — public marketing site (referenced but treated as secondary; manual is canonical).

The manual covers: Logo (primary, isotipo, protection, color variants, misuse) · Color · Typography · Icons · Imagery · Brand Architecture (6 hierarchical elements) · Per-element usage · Per-channel application (web, LinkedIn page, LinkedIn posts, deck, AppExchange, email signature, events) · Common errors · Quick reference.

---

## Index — what's in this folder

```
.
├── README.md                  ← you are here
├── SKILL.md                   ← cross-compatible skill manifest
├── colors_and_type.css        ← all color + type tokens (CSS variables)
├── assets/
│   ├── logo/                  ← logo_white, logo_black, isotipo_white, isotipo_blue, favicon
│   └── brand_reference/       ← annotated reference pages from the manual
├── fonts/                     ← (Open Sans is loaded from Google Fonts; self-host if needed)
├── preview/                   ← Design System tab cards (1 file per concept)
├── ui_kits/
│   └── website/               ← marketing-site UI kit (procontacto.com.mx fidelity)
├── slides/                    ← deck slide templates (Portada, Quiénes somos, etc.)
└── uploads/                   ← raw source files (manual PDF + per-page renders)
```

---

## Brand Architecture — six hierarchical elements

Per the manual, every brand-bearing artifact is composed of (or pulls from) these six elements. **They are NOT interchangeable.** Mixing them — particularly slogan + anclaje on the logo, or using the slogan as an introduction — is the most common brand mistake.

| Element | Content | Function |
|---|---|---|
| **Nombre / Logo** | ProContacto | "Who are we?" — the identity. Appears on absolutely every piece. |
| **Anclaje** | "Soluciones tecnológicas integrales" | "What do we do (in 4 words)?" — sits **directly under the logo**. Tech-agnostic. |
| **Ventaja Competitiva** | "Servicio **integral** de transformación digital, **personalizado** para cada cliente, ejecutado por un equipo **certificado** y respaldado por **tecnología** de primer nivel." | "What makes us different?" — the four bolded pillars. Used internally and in formal proposals. |
| **Propuesta de Valor** | Short: "Diseñamos e implementamos soluciones tecnológicas adaptadas a tu negocio para que tu equipo las adopte y tus resultados sean medibles." Long: a B2B-LATAM-positioned paragraph. | "What does the client get?" — the customer-outcome framing. Used on web, AppExchange, formal proposals. |
| **Slogan Institucional** | **"Aliados en tu transformación."** | "Why pick us?" — the emotional sign-off. Permanent; never changes. **Always closes**, never opens. |
| **Co-branding Salesforce** | "Tecnología de Salesforce. Soluciones de ProContacto." | Reserved exclusively for joint-Salesforce materials. |

### How they read together
- Nombre → ¿Quiénes somos?
- Anclaje → ¿A qué nos dedicamos? (en 4 palabras)
- Ventaja competitiva → ¿Qué nos diferencia del mercado?
- Propuesta de valor → ¿Qué obtiene el cliente?
- Slogan institucional → ¿Por qué elegirnos? (síntesis emocional)

### The four pillars of the Competitive Advantage
1. **Integral** — covers the whole cycle: consulting, implementation, software, AI and commercial. *Un solo socio para todo.*
2. **Personalizado** — no standard package. Every solution is shaped to the client's business, industry and processes.
3. **Certificado** — a team with certifications, regional LATAM experience, proven trajectory on demanding projects.
4. **Tecnología** — tool-agnostic; partners with the best technologies for each client's need.

---

## CONTENT FUNDAMENTALS — voice, tone & copy doctrine

ProContacto's voice is **Spanish (LATAM business register)**: direct, professional, B2B, never breezy. The language stays close to action verbs and measurable outcomes. The brand is positioned as **the client's ally**, not their vendor — copy reflects that consistently.

### Tone of voice
- **Confident, sober, technical-but-readable.** No buzzwords-for-the-sake-of-it. No emoji. No exclamation marks unless on a deliberate campaign claim.
- **Outcome-led, not feature-led.** Always finishes a thought with a measurable result: *"…para que tu equipo las adopte y tus resultados sean medibles"*, "*más ventas, más visibilidad, más eficiencia*."
- **Tú, not Usted.** Modern, direct, second-person singular. *"tu negocio", "tu equipo", "Hablemos de tu negocio"*.
- **The CTA is conversational, not transactional.** Per the manual: **say "Hablemos de tu negocio"** — never "Contáctanos" or "Más información".
- **Verbs default to first-person plural** ("Diseñamos…", "Implementamos…", "Acompañamos…") — the brand acts *with* the client.
- **In LinkedIn organic posts, the protagonist is the client, never the service.** Headline = the client's *result*, not what ProContacto did.

### Casing
- **Title case** in product nouns: *ProContacto, Manual de Marca, Aliados en tu Transformación.*
- **Sentence case** for body copy and most UI labels.
- **The brand name is always one word, two capitals**: *ProContacto* — never "Pro Contacto" or "PROCONTACTO".

### What we don't do (cf. p. 41 *Errores Frecuentes*)
- ❌ Don't use the slogan as an intro. It's a remate (closer), not an opener — it needs context first (dolor + prueba) to land.
- ❌ Don't cobrand Salesforce on every piece. Salesforce co-branding is reserved for Salesforce-specific materials only — ProContacto has multiple alliances; visually marrying one limits the brand.
- ❌ Don't make ProContacto the protagonist of LinkedIn content. Reframe "Implementamos X" as "El cliente logró Y".
- ❌ Don't use the *Ventaja Competitiva* as ad copy. It's descriptive, not emotional — for paid campaigns, use specific campaign claims instead.
- ❌ Don't merge the anclaje with the slogan in the logo lockup. They have distinct functions; mixing them creates visual noise.

### Voice samples — copy patterns
| Surface | Pattern | Example |
|---|---|---|
| Website hero | `Anclaje + propuesta de valor corta + CTA` | *"Soluciones tecnológicas integrales. Diseñamos e implementamos soluciones adaptadas a tu negocio…  → **Hablemos de tu negocio**"* |
| Deck cover | `Logo + anclaje + slogan` | ProContacto · Soluciones tecnológicas integrales · *Aliados en tu transformación.* |
| LinkedIn post | `Resultado del cliente → contexto → dolor → solución → resultado con número → pregunta → CTA suave: "¿Te suena? Hablemos."` | — |
| Email signature (directors) | `Nombre · Cargo · ProContacto · anclaje · slogan · Linkedin\|Web\|Tel` | — |
| Co-branding line | Static lockup | *"Tecnología de Salesforce. Soluciones de ProContacto."* |

### Slogan activation — three-step sequence
The slogan only lands when delivered after pain + proof:
1. **Show the pain.** *"El 70% de las implementaciones de CRM no generan el retorno esperado porque el equipo no adopta la herramienta."*
2. **Show the proof.** A real case-study result with a measurable number.
3. **Close with the slogan.** *Aliados en tu transformación.*

---

## VISUAL FOUNDATIONS

### The big idea
ProContacto's brand world is **deep dark canvas + electric blue + violet glow**. The dominant impression is a navy-black night-sky surface with a soft blue→violet aurora rising from the bottom edge. Compositions almost always sit on this dark canvas; the blue and violet appear as full-bleed backgrounds for hero/title slides, section dividers and CTAs — never inside the logo or in body type.

### Color
- **Primary** — `#0062FF` electric blue. Used for primary CTAs, full-bleed section openers, accent strokes, link/hover.
- **Secondary** — `#8F7AFF` soft violet. Used as a complementary accent and as the second stop of the brand gradient. Never on its own as a UI accent — always paired with blue.
- **Gradient** — `linear-gradient(135deg, #0062FF → #8F7AFF)`. **Backgrounds only.** Never on the logo, never on text. Used full-bleed on covers, large CTA bands, and as a soft glow at the bottom of dark covers.
- **Background canvas** — `#0B0C0E` (deep near-black). All compositions default to a dark surface. Light backgrounds exist (white logo treatments) but are operational, not the brand identity.
- **Semantic** — Success teal (`#009060`), Information cyan-blue (`#0070DD`), Error rose (`#D21E41` on `#FBCCD7`), Warning orange (`#DF4D03` on `#FDCCB9`). Each pair is intentionally muted on a deep tinted background — semantic colors do not compete with the primary blue.
- **Color proportions per the manual**: roughly **60% dark · 25% blue · 10% white · 5% violet** in any composition. Black is the canvas; blue is the protagonist; violet is the accent.

### Typography
- **Family**: **Open Sans** is the only typeface. Weights in use: **Light (300) · Regular (400) · Bold (700) · ExtraBold (800)**.
- **Hierarchy** (per *Tipografía – Usos*):
  - **Título** → ExtraBold 800
  - **Subtítulo** → Light 300 (much larger than body — Light at scale is a brand signature)
  - **Texto** → Regular 400
  - **Destacado** → Bold 700
- The Light/ExtraBold contrast on display headings is one of the most recognizable visual moves in the brand. **Don't substitute** with Inter, Roboto, or other geometric sans.

### Backgrounds
- **Default**: solid `#0B0C0E` near-black canvas.
- **Title/cover slides**: `#0B0C0E` with a **soft blue→violet glow rising from the bottom-center** (`--pc-gradient-glow`). Subtle film grain may be implied by the JPG compression of imagery; we don't add explicit noise overlays.
- **Section divider slides**: full-bleed `#0062FF` blue with a giant ExtraBold title in white.
- **Hero campaign / CTA bands**: full-bleed `--pc-gradient` (blue→violet diagonal).
- **No hand-drawn illustrations.** No repeating textures. No paper or fabric textures. The brand is digital-clean.

### Imagery — two lanes
The manual explicitly defines two complementary types:
1. **Modern / Innovative / Professional** → 3D abstract renders, often white-on-white or pastel renders with electric-blue accents (think isometric server stacks, voxel sculptures, AI-rendered geometric scenes).
2. **Human / Young / Fresh** → real-life photography of people in relaxed work contexts (coffee shops, headsets in modern offices, people with phones in stores). Warm-but-natural color, never saturated; subjects are smiling but not posed.

Both lanes share: 16:9 framing, generous negative space, soft contrast, slight warm-cool color split.

### Iconography
Three explicit icon types (per p. 18 *Iconos*):
1. **Funcionales** — UI/utility icons. Thin stroke, single white color, square hit-area. Used inline in interface.
2. **Referenciales** — small concept icons next to text (clock, target, search, etc.) drawn in light **blue tint** with subtle inner glow.
3. **Imagen** — large 3D-rendered iconographic objects (isometric blue server, voxel cube, etc.) used as hero visuals.

**No emoji.** No Unicode-as-icon. SVG strokes only for functional icons; PNG for image-class icons.

### Animation, hover, press
- **Default easing**: `cubic-bezier(.2,.8,.2,1)` (decelerated out). Movement is calm and confident — no bounces, no springs.
- **Default duration**: `220ms` for state changes, `420ms` for entrances.
- **Hover** on dark surfaces: lift to next elevation token (`#1A1A1E → #21212B`) and gain a 1px `rgba(255,255,255,0.18)` border. Buttons brighten by `+6%` luminance.
- **Press**: `transform: scale(.98)` + slight darken (no shadow change). 100ms.
- **Focus**: 2px outline in `#66A1FF` offset by 3px. Always visible — the brand is professional B2B; don't suppress focus rings.

### Borders, radii, shadows
- **Borders**: 1px, `rgba(255,255,255,0.10)` on dark surfaces; `rgba(0,0,0,0.10)` on light.
- **Radii**: cards 16px, buttons 10px, inputs 10px, pill chips/badges fully rounded. Never sharp 0px corners; never giant >32px on UI components.
- **Shadows**: soft and dark, never colored except for the deliberate `--shadow-glow-blue` on focused primary CTAs. No drop-shadows on text. No emboss/inset shadows on cards.

### Transparency & blur
- Used **sparingly**. Acceptable: a single backdrop-blur on a sticky header (`backdrop-filter: blur(12px); background: rgba(12,12,14,0.72)`).
- The manual specifies that when a logo sits on top of an image, the image must carry a `#000000` opacity overlay so contrast is preserved.

### Layout rules
- **Wide left margin, content right-aligned to a 60–66% column** is the defining layout move on most reference pages: section title in top-left, content in a tabular grid on the right two-thirds.
- Section openers reverse this: full-bleed blue, single ExtraBold word top-left.
- Page footer always shows `ProContacto | Manual de Marca` bottom-left, page number bottom-right.
- 12-column grid on web; 8pt spacing scale (`s-1` … `s-10`).

### Cards, surfaces & elevation
- **Card on dark canvas** = `#21212B` fill, `1px rgba(255,255,255,.10)` border, `--r-lg` (16px), `--shadow-md` for floating cards, no shadow for embedded.
- **Card on blue canvas** = white fill, `--r-lg`, no border, `--shadow-md`.
- **No "rounded card with colored left border"** pattern (this is a brand-disallowed AI-slop trope; not in the manual).

### Logo
- Lockup direction: isotipo (4-arrow rhombus) → wordmark (`Pro` ExtraBold + `Contacto` Light). Color of "Pro" matches the isotipo; "Contacto" is always slightly lighter.
- Minimum sizes: full lockup `≥ 92px wide × 16px tall`, isotipo alone `≥ 16×16px`.
- Allowed treatments: color logo on white · white logo on black · white logo on blue · white logo on gradient · black logo on white · white logo on image (image must have a black opacity overlay).
- **Forbidden**: stretching, color-changing, drop shadows or effects, rotating, swapping the type, outlining, cropping, scaling parts independently.

### Co-branding (Salesforce)
- Lockup is `[ProContacto logo] [vertical divider] [Salesforce Partner badge]`, with the line *"Tecnología de Salesforce · Soluciones de ProContacto"* below.
- Used **only** on Salesforce-ecosystem materials. Never on the standard deck cover, never on the website homepage, never on non-Salesforce proposals.

---

## ICONOGRAPHY

ProContacto's manual defines three icon classes (Funcionales / Referenciales / Imagen) but does not ship a packaged icon font. Our approach:

- **Functional icons** — we use **[Lucide](https://lucide.dev/) (CDN)** as the closest match: thin 1.5–2px stroke, single color, square hit-area, calm geometric tone. Line up perfectly with the ProContacto reference set on p. 18 (arrows, hamburger, home, ellipsis, grid). Loaded via `<script src="https://unpkg.com/lucide@latest"></script>` in UI kits.
- **Referenciales** — same Lucide icons rendered at `--accent` blue with `opacity: 0.85` and an optional 1px inner stroke.
- **Imagen** (3D iconographic visuals) — supplied as **PNG** placeholders only. The brand uses 3D-rendered objects (isometric blue server, voxel cube). We have **not** redrawn these as SVG. When you need one, drop a real render into `assets/imagery/`. Marked with an explicit placeholder card in the design system.
- **Logo / isotipo** — `assets/logo/*.png` (white, black, blue variants). The 4-pointed-arrow isotipo is hand-cropped from the brand manual at 4K.
- **Emoji** — not used. Not in marketing, not in product, not in copy.
- **Unicode-as-icon** — not used.

**Substitution flag** ⚑: Lucide is a substitute for an unspecified ProContacto icon font. Stroke weight, fill style and feel match the reference. If the brand team has a sealed icon library, swap by replacing the `<i data-lucide>` initializer in `ui_kits/website/components/Icon.jsx`.

---

## CAVEATS & ASKS (status)

- **Source font files**: Open Sans is **self-hosted** from `fonts/` as a variable font (`OpenSans-VariableFont_wdth_wght.ttf` + italic). Weights 300–800 + width 75–100% are available via `font-variation-settings`. No external font CDN dependency.
- **Logo files**: I extracted the wordmark and isotipo from the manual at 4K and made transparent PNGs (white / black / blue variants). **An official vector SVG/AI/EPS would be much better** — please attach if available.
- **3D imagery**: the manual's hero 3D renders (server / voxel cube) are referenced as placeholders. I did not regenerate them with AI — please provide the original assets or approve the placeholders.
- **Salesforce Partner badge** is referenced but not bundled (third-party brand asset). Used as a placeholder lockup.
- **Color palette decimals**: the manual prints individual swatch hex values. Where the swatch had borderline-readable digits in the scan I rounded to the nearest standard — please review `colors_and_type.css` against the printed manual values.
- **Iconography**: substituted Lucide for an unspecified internal icon set. Flagged above.
