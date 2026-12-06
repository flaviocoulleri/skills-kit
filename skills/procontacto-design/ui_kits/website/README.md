# ProContacto Website — UI Kit

Pixel-fidelity recreation of `procontacto.com.mx` using the design system foundations.

## Files
- `index.html` — interactive landing page with navigation, contact form submission, scroll-to-contact CTA flow.
- `styles.css` — UI-kit-specific styles (depends on `../../colors_and_type.css` for tokens).
- `components/Chrome.jsx` — `PCNavBar`, `PCFooter`.
- `components/Sections.jsx` — `PCHero`, `PCPillars`, `PCServices`, `PCCases`, `PCCTABand`.
- `components/ContactForm.jsx` — `PCContactForm` (with sent-state).

## Components

| Component | Role |
|---|---|
| `<PCNavBar active onNavigate>` | Sticky blurred header with brand mark + 5 nav items + primary CTA. |
| `<PCFooter>` | Four-column footer with brand block, services, company, offices. |
| `<PCHero onCta>` | Full-bleed dark hero with bottom blue→violet glow, ExtraBold title, Light subtitle, partner logos row. |
| `<PCPillars>` | 4-column pillar cards: Integral, Personalizado, Certificado, Tecnología. |
| `<PCServices>` | 3-column service cards with Lucide icons. |
| `<PCCases>` | 3-column case-study cards with gradient-clip headline numbers. |
| `<PCCTABand onCta>` | Full-bleed gradient CTA band with white-button CTA + giant slogan. |
| `<PCContactForm onSent>` | Stateful form, validates required fields, switches to success state on submit. |

## Verified flows
- Click *Hablemos de tu negocio* → smooth scrolls to contact form.
- Submit contact form → switches to success state with personalized greeting.
- Top-nav items scroll back to top.

## Caveats
- Icon set is **Lucide** (CDN substitution — see `README.md › ICONOGRAPHY`).
- Partner brand marks (Salesforce, AWS, HubSpot, Genesys) shown as text-only chips. Replace with official logos when available.
- Hero "image lane" (3D render) is intentionally omitted — Manual de Marca specifies real 3D renders or stock photography; not auto-generated.
