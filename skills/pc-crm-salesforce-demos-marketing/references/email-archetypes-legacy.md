# Email archetypes A–D (legacy, opt-in)

Solo usar si el usuario pide explícitamente uno de estos por nombre. El default es Archetype E, renderizado por scripts/build_campaign.py. Estos se arman a mano y se cargan con api-recipes.md §3. Mapeo histórico: A = win-back/loyalty/carrito (retail), B = financiero, C = B2B/post-evento, D = institucional/beneficios.

## Archetype A — Bold/Dark Loyalty & Retail

Dark canvas, rounded card, gradient hero, urgency badge, a rewards/points box, a "what you get"
item list, a two-column "if you don't act / if you act" comparison, a numbered how-to strip,
CTA repeated twice, casual emoji throughout.

```html
<html lang="es"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><meta http-equiv="X-UA-Compatible" content="IE=edge" /><title>{{EMAIL_SUBJECT}}</title></head><body style="background-color:#0a0a0a; margin:0; padding:0;">
<table width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#0a0a0a" style="background-color:#0a0a0a;"><tbody><tr><td align="center" style="padding:30px 16px;">
<table width="600" cellpadding="0" cellspacing="0" border="0" bgcolor="#111111" style="max-width:600px; border-radius:12px; overflow:hidden; background-color:#111111;"><tbody>
<tr><td align="center" style="padding:40px 30px 20px;">
  <p style="font-family:{{FONT_STACK}}; font-size:32px; font-weight:900; text-align:center; margin:0; letter-spacing:-1px;">
    <span style="color:#FFFFFF;">{{BRAND_WORD_PART_1}}</span><span style="color:{{COLOR_ACCENT}};">{{BRAND_WORD_PART_2}}</span>
  </p>
</td></tr>
<tr><td align="center" style="padding:0;">
  <div style="background: linear-gradient(135deg, #1a1a1a 0%, {{COLOR_DARK_ACCENT_BG}} 100%); padding:40px 30px; text-align:center;">
    <p style="font-family:{{FONT_STACK}}; font-size:13px; letter-spacing:3px; color:{{COLOR_ACCENT}}; text-transform:uppercase; margin:0 0 10px; font-weight:700;">{{EYEBROW_LABEL}}</p>
    <h1 style="font-family:{{FONT_STACK}}; font-size:36px; line-height:42px; color:#FFFFFF; margin:0 0 8px; font-weight:900;">{{HEADLINE_LINE_1}}<br />{{HEADLINE_LINE_2_PREFIX}} <span style="color:{{COLOR_HIGHLIGHT}};">{{HEADLINE_LINE_2_HIGHLIGHT}}</span></h1>
    <p style="font-family:{{FONT_STACK}}; font-size:16px; line-height:24px; color:#BBBBBB; margin:0;">{{HERO_SUBCOPY — theme context, from the brief}}</p>
  </div>
</td></tr>
<tr><td align="center" style="padding:30px 30px 12px;">
  <table cellpadding="0" cellspacing="0" border="0" style="border-radius:6px; background-color:{{COLOR_DARK_ACCENT_BG}}; border:1px solid {{COLOR_ACCENT}};"><tbody><tr><td style="padding:8px 18px;">
    <p style="font-family:{{FONT_STACK}}; font-size:13px; font-weight:700; color:{{COLOR_URGENCY_TEXT}}; margin:0;">⏳ {{URGENCY_BADGE_TEXT}}</p>
  </td></tr></tbody></table>
</td></tr>
<tr><td align="center" style="padding:6px 30px 30px;">
  <table width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#1a1a1a" style="border:1px solid #333; border-radius:10px; background-color:#1a1a1a;"><tbody><tr><td align="center" style="padding:24px 20px;">
    <p style="font-family:{{FONT_STACK}}; font-size:13px; color:#999; text-transform:uppercase; letter-spacing:2px; margin:0 0 8px;">{{OFFER_BOX_LABEL}}</p>
    <p style="font-family:{{FONT_STACK}}; font-size:48px; font-weight:900; color:{{COLOR_HIGHLIGHT}}; margin:0 0 4px; line-height:1;">{{OFFER_BOX_BIG_NUMBER}}</p>
    <p style="font-family:{{FONT_STACK}}; font-size:13px; color:{{COLOR_URGENCY_TEXT}}; margin:0; font-weight:700;">{{OFFER_BOX_SUBLABEL — e.g. expiry date}}</p>
  </td></tr></tbody></table>
</td></tr>
<tr><td align="center" style="padding:0 30px 30px;">
  <a href="{{CTA_URL}}" target="_blank" style="display:inline-block; background-color:{{COLOR_HIGHLIGHT}}; color:#0a0a0a; font-family:{{FONT_STACK}}; font-size:18px; font-weight:700; text-decoration:none; padding:16px 48px; border-radius:8px; text-transform:uppercase; letter-spacing:1px;">{{CTA_EMOJI}} {{CTA_TEXT}}</a>
</td></tr>
<tr><td style="padding:0 30px;"><hr style="border:none; border-top:1px solid #222;" /></td></tr>
<tr><td style="padding:30px;">
  <h2 style="font-family:{{FONT_STACK}}; font-size:20px; color:#FFFFFF; text-align:center; margin:0 0 8px;">{{ITEM_LIST_TITLE}}</h2>
  <p style="font-family:{{FONT_STACK}}; font-size:14px; color:#999; text-align:center; margin:0 0 20px;">{{ITEM_LIST_SUBTITLE}}</p>
  <table width="100%" cellpadding="0" cellspacing="0" border="0"><tbody>
  <!-- repeat this row per item (2-4 items), last row without border-bottom -->
  <tr><td style="padding:14px 0; border-bottom:1px solid #1a1a1a;">
    <table width="100%" cellpadding="0" cellspacing="0" border="0"><tbody><tr>
      <td width="48" style="vertical-align:middle; padding-right:14px;"><span style="font-size:32px;">{{ITEM_EMOJI}}</span></td>
      <td style="vertical-align:middle;">
        <p style="font-family:{{FONT_STACK}}; font-size:16px; font-weight:700; color:#FFFFFF; margin:0;">{{ITEM_TITLE}}</p>
        <p style="font-family:{{FONT_STACK}}; font-size:13px; color:#888; margin:4px 0 0;">{{ITEM_SUBTITLE}}</p>
      </td>
      <td width="90" align="right" style="vertical-align:middle;"><p style="font-family:{{FONT_STACK}}; font-size:16px; font-weight:900; color:{{COLOR_HIGHLIGHT}}; margin:0;">{{ITEM_VALUE}}</p></td>
    </tr></tbody></table>
  </td></tr>
  </tbody></table>
</td></tr>
<tr><td style="padding:0 30px;"><hr style="border:none; border-top:1px solid #222;" /></td></tr>
<tr><td style="padding:30px;">
  <h2 style="font-family:{{FONT_STACK}}; font-size:20px; color:#FFFFFF; text-align:center; margin:0 0 20px;">{{COMPARISON_TITLE}}</h2>
  <table width="100%" cellpadding="0" cellspacing="0" border="0"><tbody><tr>
    <td width="50%" style="padding:16px; vertical-align:top; background-color:#1a1a1a; border-radius:8px; border:1px solid {{COLOR_DARK_ACCENT_BG}};">
      <p style="font-family:{{FONT_STACK}}; font-size:13px; font-weight:700; color:{{COLOR_URGENCY_TEXT}}; margin:0 0 6px; text-transform:uppercase; letter-spacing:1px;">{{COMPARISON_NEGATIVE_LABEL}}</p>
      <p style="font-family:{{FONT_STACK}}; font-size:14px; color:#999; margin:0;">{{COMPARISON_NEGATIVE_TEXT}}</p>
    </td>
    <td width="16">&nbsp;</td>
    <td width="50%" style="padding:16px; vertical-align:top; background-color:#1a1a1a; border-radius:8px; border:1px solid {{COLOR_HIGHLIGHT}};">
      <p style="font-family:{{FONT_STACK}}; font-size:13px; font-weight:700; color:{{COLOR_HIGHLIGHT}}; margin:0 0 6px; text-transform:uppercase; letter-spacing:1px;">{{COMPARISON_POSITIVE_LABEL}}</p>
      <p style="font-family:{{FONT_STACK}}; font-size:14px; color:#FFFFFF; margin:0;">{{COMPARISON_POSITIVE_TEXT}}</p>
    </td>
  </tr></tbody></table>
</td></tr>
<tr><td align="center" style="padding:0 30px 10px;">
  <a href="{{CTA_URL}}" target="_blank" style="display:inline-block; background-color:{{COLOR_HIGHLIGHT}}; color:#0a0a0a; font-family:{{FONT_STACK}}; font-size:18px; font-weight:700; text-decoration:none; padding:16px 48px; border-radius:8px; text-transform:uppercase; letter-spacing:1px;">{{CTA_TEXT_SECONDARY}}</a>
</td></tr>
<tr><td align="center" style="padding:0 30px 20px;">
  <p style="font-family:{{FONT_STACK}}; font-size:12px; color:#666; margin:0;">⏳ {{FINE_PRINT — expiry + validity terms}}</p>
</td></tr>
<tr><td style="padding:0 30px;"><hr style="border:none; border-top:1px solid #222;" /></td></tr>
<tr><td align="center" style="padding:30px;">
  <p style="font-family:{{FONT_STACK}}; font-size:11px; color:#666; line-height:18px; margin:0 0 12px;">
    {{ACCOUNT_NAME}} · {{ACCOUNT_DOMAIN}}<br />
    {{WHY_RECEIVING_TEXT}}<br />
    ¿No querés recibir más promos? <a href="#" style="color:{{COLOR_HIGHLIGHT}}; text-decoration:underline;">Unsubscribe</a>
  </p>
</td></tr>
</tbody></table>
</td></tr></tbody></table>
</body></html>
```

---

## Archetype B — Corporate/Financial

Light neutral canvas, white card, colored header band, dark navy hero with a serif big-number
offer, a 3-column stat row (bordered mini-cards), one CTA plus a phone fallback, and a dense
regulatory disclaimer footer.

```html
<html lang="es"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><title>{{EMAIL_SUBJECT}}</title></head><body style="margin:0;padding:0;background-color:{{COLOR_PAGE_BG}};font-family:{{FONT_STACK}};">
<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{{COLOR_PAGE_BG}};padding:32px 0;"><tbody><tr><td align="center">
<table width="600" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;background-color:#ffffff;"><tbody>
<tr><td style="background-color:{{COLOR_BRAND}};padding:20px 32px;">
  <table width="100%" cellpadding="0" cellspacing="0" border="0"><tbody><tr>
    <td style="font-size:26px;font-weight:800;color:#ffffff;letter-spacing:-0.5px;font-family:{{FONT_STACK}};">{{BRAND_WORD_PART_1}}<span style="color:{{COLOR_ACCENT}};">{{BRAND_WORD_PART_2}}</span></td>
    <td align="right" style="font-size:10px;color:rgba(255,255,255,0.7);line-height:1.4;font-family:{{FONT_STACK}};">{{ACCOUNT_TAGLINE}}<br />{{ACCOUNT_LOCATION}}</td>
  </tr></tbody></table>
</td></tr>
<tr><td style="background-color:{{COLOR_DARK}};padding:36px 32px 32px;">
  <p style="margin:0 0 12px 0;font-size:10px;font-weight:700;letter-spacing:0.15em;text-transform:uppercase;color:{{COLOR_ACCENT}};font-family:{{FONT_STACK}};">{{EYEBROW_LABEL}}</p>
  <p style="margin:0 0 4px 0;font-size:16px;color:rgba(255,255,255,0.85);font-family:{{SERIF_FONT_STACK}};">{{OFFER_LEAD_IN — "Tu préstamo preaprobado hasta"}}</p>
  <p style="margin:0 0 16px 0;font-size:52px;font-weight:700;color:{{COLOR_ACCENT}};font-family:{{SERIF_FONT_STACK}};letter-spacing:-1px;line-height:1.1;">{{OFFER_BIG_NUMBER}}</p>
  <p style="margin:0;font-size:13px;color:rgba(255,255,255,0.65);line-height:1.6;font-family:{{FONT_STACK}};">{{HERO_SUBCOPY — why they qualify}}</p>
</td></tr>
<tr><td style="padding:28px 32px 0;background-color:{{COLOR_LIGHT_BG}};">
  <p style="margin:0 0 24px 0;font-size:14px;color:#2E2218;line-height:1.65;font-family:{{FONT_STACK}};">Hola <strong style="color:{{COLOR_BRAND}};">{{RECIPIENT_NAME}}</strong>,<br /><br />{{BODY_PARAGRAPH — from the brief}}</p>
</td></tr>
<tr><td style="padding:0 32px 0;background-color:{{COLOR_LIGHT_BG}};">
  <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom:24px;"><tbody><tr>
  <!-- 3 stat cells, adjust widths to 32%/4%/32%/4%/32% -->
    <td width="32%" style="text-align:center;padding:16px 10px;background-color:#ffffff;border:1px solid #E8E3DB;">
      <span style="font-size:24px;display:block;margin-bottom:6px;">{{STAT_1_EMOJI}}</span>
      <span style="font-size:18px;font-weight:700;color:{{COLOR_DARK}};font-family:{{SERIF_FONT_STACK}};display:block;">{{STAT_1_VALUE}}</span>
      <span style="font-size:10px;color:#7A6F62;margin-top:3px;font-family:{{FONT_STACK}};display:block;">{{STAT_1_LABEL}}</span>
    </td>
    <td width="4%">&nbsp;</td>
    <td width="32%" style="text-align:center;padding:16px 10px;background-color:#ffffff;border:1px solid #E8E3DB;">
      <span style="font-size:24px;display:block;margin-bottom:6px;">{{STAT_2_EMOJI}}</span>
      <span style="font-size:18px;font-weight:700;color:{{COLOR_DARK}};font-family:{{SERIF_FONT_STACK}};display:block;">{{STAT_2_VALUE}}</span>
      <span style="font-size:10px;color:#7A6F62;margin-top:3px;font-family:{{FONT_STACK}};display:block;">{{STAT_2_LABEL}}</span>
    </td>
    <td width="4%">&nbsp;</td>
    <td width="32%" style="text-align:center;padding:16px 10px;background-color:#ffffff;border:1px solid #E8E3DB;">
      <span style="font-size:24px;display:block;margin-bottom:6px;">{{STAT_3_EMOJI}}</span>
      <span style="font-size:18px;font-weight:700;color:{{COLOR_DARK}};font-family:{{SERIF_FONT_STACK}};display:block;">{{STAT_3_VALUE}}</span>
      <span style="font-size:10px;color:#7A6F62;margin-top:3px;font-family:{{FONT_STACK}};display:block;">{{STAT_3_LABEL}}</span>
    </td>
  </tr></tbody></table>
</td></tr>
<tr><td style="text-align:center;padding:20px 32px 28px;background-color:{{COLOR_LIGHT_BG}};">
  <a href="{{CTA_URL}}" style="display:inline-block;background-color:{{COLOR_BRAND}};color:#ffffff;text-decoration:none;font-weight:700;font-size:14px;letter-spacing:0.05em;padding:15px 44px;font-family:{{FONT_STACK}};">{{CTA_TEXT}} →</a>
  <p style="margin:12px 0 0;font-size:12px;color:#7A6F62;font-family:{{FONT_STACK}};">O llámanos al <strong style="color:{{COLOR_DARK}};">{{PHONE_NUMBER}}</strong> · {{OPENING_HOURS}}</p>
</td></tr>
<tr><td style="padding:0 32px;"><hr style="border:none;border-top:1px solid #E8E3DB;margin:0;" /></td></tr>
<tr><td style="padding:20px 32px 28px;background-color:{{COLOR_LIGHT_BG}};">
  <p style="margin:0 0 14px 0;font-size:10px;color:#9C8E7E;line-height:1.65;font-family:{{FONT_STACK}};">{{REGULATORY_DISCLAIMER — terms, validity date, regulator name; ask the user if unsure rather than inventing}}</p>
  <p style="margin:0;font-size:10px;font-family:{{FONT_STACK}};"><a href="#" style="color:{{COLOR_BRAND}};text-decoration:none;margin-right:16px;">Cancelar suscripción</a><a href="#" style="color:{{COLOR_BRAND}};text-decoration:none;margin-right:16px;">Política de privacidad</a><a href="{{ACCOUNT_URL}}" style="color:{{COLOR_BRAND}};text-decoration:none;">{{ACCOUNT_DOMAIN}}</a></p>
</td></tr>
</tbody></table>
</td></tr></tbody></table>
</body></html>
```

---

## Archetype C — Professional/B2B

Light gray canvas, white card, dark minimal header, a numbered/left-accent question box, one
dark CTA button, an alt-contact line, and a named signature block — reads like a real advisor's
follow-up, not a mass blast.

```html
<html lang="es"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><title>{{EMAIL_SUBJECT}}</title></head><body style="margin:0;padding:0;background-color:#f4f4f4;font-family:{{FONT_STACK}};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f4f4f4;padding:24px 0;"><tbody><tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="background-color:#ffffff;max-width:600px;width:100%;"><tbody>
<tr><td style="background-color:#111111;padding:32px 40px;text-align:center;">
  <span style="color:#ffffff;font-size:22px;letter-spacing:3px;font-weight:bold;font-family:{{FONT_STACK}};">{{BRAND_WORD}}</span><br />
  <span style="color:{{COLOR_ACCENT}};font-size:12px;letter-spacing:2px;text-transform:uppercase;font-family:{{FONT_STACK}};">{{ACCOUNT_TAGLINE}}</span>
</td></tr>
<tr><td style="padding:40px;">
  <p style="font-family:{{FONT_STACK}};font-size:15px;color:#333333;line-height:1.6;margin:0 0 20px;">{{GREETING — "Estimado/a" + name/title}},</p>
  <p style="font-family:{{FONT_STACK}};font-size:15px;color:#333333;line-height:1.6;margin:0 0 20px;">{{BODY_PARAGRAPH_1 — context, e.g. thanks for visiting the booth}}</p>
  <p style="font-family:{{FONT_STACK}};font-size:15px;color:#333333;line-height:1.6;margin:0 0 20px;">{{BODY_PARAGRAPH_2 — the ask}}</p>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;"><tbody>
  <!-- repeat per question/point, separated by an 8px spacer row -->
  <tr><td style="font-family:{{FONT_STACK}};padding:12px 16px;background-color:#f8f8f6;border-left:3px solid {{COLOR_ACCENT}};font-size:14px;color:#333333;line-height:1.5;"><strong>1.</strong> {{QUESTION_1}}</td></tr>
  <tr><td style="height:8px;line-height:8px;font-size:0;">&nbsp;</td></tr>
  <tr><td style="font-family:{{FONT_STACK}};padding:12px 16px;background-color:#f8f8f6;border-left:3px solid {{COLOR_ACCENT}};font-size:14px;color:#333333;line-height:1.5;"><strong>2.</strong> {{QUESTION_2}}</td></tr>
  <tr><td style="height:8px;line-height:8px;font-size:0;">&nbsp;</td></tr>
  <tr><td style="font-family:{{FONT_STACK}};padding:12px 16px;background-color:#f8f8f6;border-left:3px solid {{COLOR_ACCENT}};font-size:14px;color:#333333;line-height:1.5;"><strong>3.</strong> {{QUESTION_3}}</td></tr>
  </tbody></table>
  <table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 auto;"><tbody><tr><td align="center" style="border-radius:4px;background-color:#111111;">
    <a href="{{CTA_URL}}" target="_blank" style="display:inline-block;padding:14px 32px;color:#ffffff;text-decoration:none;font-size:14px;letter-spacing:1px;text-transform:uppercase;font-weight:bold;font-family:{{FONT_STACK}};">{{CTA_TEXT}}</a>
  </td></tr></tbody></table>
  <p style="font-family:{{FONT_STACK}};font-size:13px;color:#777777;line-height:1.6;margin:28px 0 0;">{{ALT_CONTACT_LINE — reply or WhatsApp number}}</p>
</td></tr>
<tr><td style="padding:0 40px 40px;">
  <p style="font-family:{{FONT_STACK}};font-size:14px;color:#333333;line-height:1.6;margin:0;">Saludos,<br /><strong>{{SENDER_NAME}}</strong><br />{{SENDER_ROLE}} — {{SENDER_ORG}}</p>
</td></tr>
<tr><td style="background-color:#f4f4f4;padding:24px 40px;text-align:center;border-top:1px solid #e5e5e5;">
  <p style="font-family:{{FONT_STACK}};font-size:11px;color:#999999;line-height:1.5;margin:0;">{{WHY_RECEIVING_TEXT}}</p>
</td></tr>
</tbody></table>
</td></tr></tbody></table>
</body></html>
```

---

## Archetype D — Institutional/Benefits

Light blue-gray canvas, rounded white card, navy header band, a colored hero band whose color
signals the journey purpose (purple/urgent = renewal or cross-sell, green = welcome/good news,
amber = general reminder), an info/offer box of label→value rows, one CTA, an alt-contact line,
and a data-protection footer.

```html
<html lang="es"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><title>{{EMAIL_SUBJECT}}</title></head><body style="margin:0; padding:0; background-color:{{COLOR_PAGE_BG}}; font-family:{{FONT_STACK}};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:{{COLOR_PAGE_BG}}; padding:24px 0;"><tbody><tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="background-color:#FFFFFF; border-radius:8px; overflow:hidden; max-width:600px; width:100%;"><tbody>
<tr><td style="background-color:{{COLOR_BRAND_DARK}}; padding:24px 32px;" align="left">
  <span style="color:#FFFFFF; font-size:22px; font-weight:bold; letter-spacing:1px; font-family:{{FONT_STACK}};">{{BRAND_WORD}}</span>
  <span style="color:{{COLOR_ACCENT}}; font-size:13px; font-weight:bold; display:block; margin-top:2px; font-family:{{FONT_STACK}};">{{ACCOUNT_TAGLINE}}</span>
</td></tr>
<tr><td style="background-color:{{COLOR_HERO_BAND — purple/green/amber per journey purpose}}; padding:28px 32px;">
  <p style="color:#FFFFFF; font-size:24px; font-weight:bold; margin:0 0 8px 0; line-height:1.3; font-family:{{FONT_STACK}};">{{HEADLINE}}</p>
  <p style="color:{{COLOR_HERO_SUBTEXT}}; font-size:16px; margin:0; line-height:1.5; font-family:{{FONT_STACK}};">{{HERO_SUBCOPY}}</p>
</td></tr>
<tr><td style="padding:32px;">
  <p style="color:#1A1A1A; font-size:16px; line-height:1.6; margin:0 0 16px 0; font-family:{{FONT_STACK}};">Hola <strong>{{RECIPIENT_NAME}}</strong>,</p>
  <p style="color:#1A1A1A; font-size:16px; line-height:1.6; margin:0 0 16px 0; font-family:{{FONT_STACK}};">{{BODY_PARAGRAPH_1}}</p>
  <p style="color:#1A1A1A; font-size:16px; line-height:1.6; margin:0 0 24px 0; font-family:{{FONT_STACK}};">{{BODY_PARAGRAPH_2}}</p>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:{{COLOR_INFO_BOX_BG}}; border-left:4px solid {{COLOR_HERO_BAND}}; border-radius:6px; margin-bottom:24px;"><tbody><tr><td style="padding:20px 24px;">
    <p style="color:{{COLOR_HERO_BAND}}; font-size:14px; font-weight:bold; margin:0 0 12px 0; text-transform:uppercase; letter-spacing:0.5px; font-family:{{FONT_STACK}};">{{INFO_BOX_TITLE}}</p>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tbody>
    <!-- repeat per fact, 3-5 rows -->
    <tr><td style="color:#4A4A4A; font-size:14px; padding:4px 0; font-family:{{FONT_STACK}};">{{FACT_1_LABEL}}</td><td style="color:#1A1A1A; font-size:14px; font-weight:bold; padding:4px 0; font-family:{{FONT_STACK}};" align="right">{{FACT_1_VALUE}}</td></tr>
    <tr><td style="color:#4A4A4A; font-size:14px; padding:4px 0; font-family:{{FONT_STACK}};">{{FACT_2_LABEL}}</td><td style="color:#1A1A1A; font-size:14px; font-weight:bold; padding:4px 0; font-family:{{FONT_STACK}};" align="right">{{FACT_2_VALUE}}</td></tr>
    <tr><td style="color:#4A4A4A; font-size:14px; padding:4px 0; font-family:{{FONT_STACK}};">{{FACT_3_LABEL}}</td><td style="color:#1A1A1A; font-size:14px; font-weight:bold; padding:4px 0; font-family:{{FONT_STACK}};" align="right">{{FACT_3_VALUE}}</td></tr>
    </tbody></table>
  </td></tr></tbody></table>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tbody><tr><td align="center" style="padding:8px 0 24px 0;">
    <a href="{{CTA_URL}}" style="background-color:{{COLOR_HERO_BAND}}; color:#FFFFFF; font-size:16px; font-weight:bold; text-decoration:none; padding:14px 32px; border-radius:6px; display:inline-block; font-family:{{FONT_STACK}};">{{CTA_TEXT}}</a>
  </td></tr></tbody></table>
  <p style="color:#4A4A4A; font-size:13px; line-height:1.5; margin:0; font-family:{{FONT_STACK}};">{{ALT_CONTACT_LINE}}</p>
</td></tr>
<tr><td style="padding:0 32px;"><hr style="border:none; border-top:1px solid #E3E8ED; margin:0;" /></td></tr>
<tr><td style="padding:24px 32px;">
  <p style="color:#8A8A8A; font-size:12px; line-height:1.6; margin:0 0 8px 0; font-family:{{FONT_STACK}};">{{ACCOUNT_NAME}} — {{ACCOUNT_TAGLINE}} · {{ACCOUNT_LOCATION}}<br />{{DATA_PROTECTION_DISCLAIMER — cite the real applicable law only if known; otherwise ask}}</p>
  <p style="color:#8A8A8A; font-size:12px; margin:0; font-family:{{FONT_STACK}};"><a href="#" style="color:{{COLOR_BRAND_DARK}}; text-decoration:underline;">Cancelar suscripción</a> · <a href="#" style="color:{{COLOR_BRAND_DARK}}; text-decoration:underline;">Política de privacidad</a></p>
</td></tr>
</tbody></table>
</td></tr></tbody></table>
</body></html>
```

---

