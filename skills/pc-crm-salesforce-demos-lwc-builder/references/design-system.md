# Design system de la familia "Customer 360"

Look nativo de Lightning 2026. **Sin colores de marca del cliente**: el acento es
Salesforce Blue. Si el usuario pide branding del cliente, cambia solo los 3 tokens
`--<p>-brand*` y el `shadow-hover`; todo lo demás queda igual.

## Tokens (`:host`)

| Token | Valor | Uso |
|---|---|---|
| `--<p>-brand` | `#0176D3` | eyebrow, íconos de tiles |
| `--<p>-brand-dark` | `#014486` | iniciales, ícono de header, meta de listas |
| `--<p>-brand-light` | `#EAF5FE` | fondo del avatar |
| `--<p>-ink` | `#181818` | nombre, números, valores |
| `--<p>-ink-weak` | `#5C5C5C` | subtítulo, labels |
| `--<p>-border` | `#E5E5E5` | bordes y separadores |
| `--<p>-surface` / `-alt` | `#FFFFFF` / `#FAFAFA` | card / tiles y listas |
| `--<p>-radius` / `-sm` | `1rem` / `0.5rem` | card / tiles |
| `--<p>-shadow` | `0 1px 2px rgba(0,0,0,.06), 0 1px 12px rgba(0,0,0,.04)` | reposo |
| `--<p>-shadow-hover` | `0 4px 16px rgba(1,118,211,.14)` | hover (+ borde azul 25 %) |

Tipografía: `-apple-system, BlinkMacSystemFont, 'Salesforce Sans', 'Segoe UI', Roboto, sans-serif`.
Escala: nombre `1.3rem/700`, número de tile `1.55rem/700`, valor `0.92rem/600`,
subtítulo `0.86rem`, eyebrow `0.74rem/600 +0.08em`, labels `0.70–0.72rem/600 uppercase +0.05em`.

**Prefijo**: 2–5 letras únicas por componente (`c360n`, `sr360`, `sa360`, `pd360`, `fad`).
Todas las clases y tokens lo llevan — nunca clases genéricas tipo `.card`.

## Paleta de badges (fondo / texto)

Se aplica con `style` sobre `lightning-badge` usando styling hooks:
`--slds-c-badge-color-background:<bg>;--slds-c-badge-text-color:<fg>;`

| Semántica | Fondo | Texto | Ejemplos reales |
|---|---|---|---|
| Éxito / activo / completado | `#EAF5EE` | `#056764` | Completed, Activo, Enterprise, Agent |
| Info / programado | `#E8F4FD` | `#0B5CAB` | Scheduled, Cold, Technician |
| En curso / atención | `#FFF3D6` | `#8C4B00` | In Progress, Approaching, Warm, PyME, Crew |
| Despachado / alternativo | `#F1EAFB` | `#5C2D91` | Dispatched, Travel, Mediana Empresa, Dispatcher |
| Error / cancelado / inactivo | `#FDE9E7` | `#BA0517` | Canceled, Cannot Complete, Hot, Inactivo |
| Neutro / sin estado | `#F3F2F2` | `#514F4D` | None, Asset |

Badge sólido (texto blanco) cuando el estado es crítico y necesita ícono adentro
(patrón `fslAssetDetails` garantía): `success #2E844A`, `error #BA0517`,
`warning #8C4B00`, default `ink-weak`, vía `data-variant`.

## Íconos usados

- Header (cuando no hay foto): `standard:service_appointment`, `standard:product`,
  `standard:work_order`, `standard:case`, `standard:opportunity`… (el `standard:*` del objeto).
- Tiles: `utility:groups` (contactos/técnicos), `utility:opportunity`, `utility:case`,
  `utility:knowledge_base` (habilidades), `utility:map` (territorios), `utility:event`
  (citas), `utility:clock` (duración), `utility:date_input` (fecha), `utility:package`
  (código), `utility:lock` (garantía), `utility:apps` (unidad).
- Estados: `utility:error`, `utility:info`, `utility:success`, `utility:warning`.

## Textos

- UI en **español**, formato `es-MX` (moneda, números, fechas). Default de moneda
  `UserInfo.getDefaultCurrency()`, fallback `MXN`.
- Eyebrow = nombre del objeto en español, singular.
- Vacío = `—` (em dash), nunca "N/A" ni "null".
- Mensaje de error por defecto: "Error al cargar los datos de <el objeto>."
- Tildes y ñ obligatorias ("Teléfono", "Descripción", "Días como Cliente").
