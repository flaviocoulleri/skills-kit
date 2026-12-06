---
name: pc-crm-salesforce-demo-referral
description: >
  Crea un escenario de demo de Referral Marketing ("Invitá a un amigo") en Salesforce Loyalty
  Management, todo por API: programa de fidelización con la marca del cliente (monedas canjeable y
  de nivel, niveles), programa de referidos, promoción "Refer Friends" con sus 5 etapas, voucher de
  bienvenida para el amigo, productos, socios (Person Accounts + LoyaltyProgramMember con código de
  referido), amigos invitados como Leads, Referrals en distintas etapas del embudo, compras y
  recompensas (TransactionJournal + Ledger) y saldos/niveles coherentes. Entrega los links con el
  formato de las demás demos. Activar con "armame una demo de referidos", "referral marketing para
  [cliente]", "programa de referidos", "refer a friend", "invitá a un amigo", "member get member",
  "demo de Loyalty con referidos", "recomendá y ganá", o cuando se pregunte cómo mostrar referidos
  en Salesforce para un prospecto B2C. Para referidos de partners B2B (deal registration) NO aplica:
  eso es Experience Cloud/PRM. Por defecto corre contra demos2026. Español e inglés.
license: MIT
metadata:
  author: ProContacto
  version: "1.0.0"
  domain: loyalty
  triggers: referral marketing, referidos, programa de referidos, refer a friend, invitá a un amigo, member get member, recomendá y ganá, Loyalty Management, LoyaltyProgram, Referral, PromotionStage, código de referido
  role: expert
  scope: implementation
  output-format: execution
  related-skills: pc-crm-salesforce-demo-sales, pc-crm-salesforce-demos-marketing, pc-crm-salesforce-demos-segmentos, pc-crm-salesforce-demo-agentes-builder
---

<!-- Changelog
1.0.0 (2026-10-08): Primera versión, extraída de la demo Andrómaco / Club Dermaglós en demos2026
  (102 registros). Script genérico scripts/build_referral.py + rollback.py; gotchas en
  references/loyalty-referral-api.md.
-->

# Demo de Referral Marketing (Loyalty Management)

Arma por API la historia **socio comparte su código → amigo se registra → amigo compra → socio
gana puntos**, sobre un programa de Loyalty con la marca del cliente. Org por defecto: `demos2026`.

Archivos:
- `scripts/build_referral.py` — carga todo a partir de un JSON de escenario. Preflight incluido.
- `scripts/rollback.py` — borra lo creado (usa el `_ids.json` que el build guarda registro a registro).
- `references/scenario-example.json` — escenario completo de Andrómaco; es la plantilla a copiar.
- `references/loyalty-referral-api.md` — modelo de datos y gotchas verificados. Leerlo antes de tocar el script.

## Fase 1 — Cliente y org

1. Si el usuario nombra al cliente, renombrar la sesión "Demo <Cliente>" sin preguntar.
2. Investigar al cliente (web search): marcas, productos estrella, canales de venta, países. El
   escenario tiene que sonar a ellos (nombres de productos reales, puntos de venta reales).
3. Preflight contra la org:
   `python -I -u scripts/build_referral.py <escenario>.json --preflight`
   Verifica que existan los objetos de Loyalty/Referral, los JournalSubTypes de Referral, Person
   Accounts, y que no haya un programa con el mismo nombre. Si Loyalty no está, frenar y avisar.

## Fase 2 — Definir el escenario (una sola pregunta)

4. Preguntar con AskUserQuestion solo lo que cambia la construcción:
   - **Quién refiere**: consumidores (recomendado, es el caso nativo) / otro. En pharma/salud, si
     proponen que refieran médicos, advertir que incentivar profesionales es terreno regulado y
     mostrarlo como recomendación sin premio al médico.
   - **Programa**: nuevo con la marca del cliente (recomendado) / reusar uno existente (ej. Cirrus
     Loyalty del SDO — implica que aparece esa marca).
5. Copiar `references/scenario-example.json` al scratchpad y adaptarlo:
   - Nombre del programa con la marca ("Club <Marca>"), monedas ("Puntos <Marca>" + "Puntos Nivel"),
     3 niveles con beneficios propios del rubro.
   - 4-6 productos reales del cliente con **precio en USD** (pensar en moneda local y convertir; ver
     memoria de montos USD). Reusa productos si el `ProductCode` ya existe.
   - 1 socio protagonista (`hero`) con ~8 compras en el año y 4 referidos: 1 completado, 1 registrado
     sin compra, 2 invitados como Lead (uno New, uno In Review). 2 socios más con 1 referido cada uno
     para que la lista no se vea vacía.
   - Recompensa del socio (ej. 1.500 pts) y bono de registro del amigo (ej. 200 pts); voucher del
     amigo (ej. 20%). Calibrar `points_per_usd` para que el protagonista quede en el nivel medio.
   - Nombres, teléfonos, ciudades y canal (`Source`, `locations`) del país del cliente. Emails
     `@demo-<cliente>.com`. Membership numbers con prefijo de la marca.
   - Los `members` van en orden: referentes primero (el `referred_by` tiene que existir antes).

## Fase 3 — Carga

6. Correr en background (≈100 registros, ~10 min):
   `cd <scratchpad> && PYTHONIOENCODING=utf-8 python -I -u <skill>/scripts/build_referral.py <escenario>.json > build.log 2>&1`
   Avisar al usuario que está corriendo; el log se ve en vivo.
7. Si falla: leer el ERROR del log, corregir el JSON o el script (anotar el gotcha nuevo en
   `references/loyalty-referral-api.md`), `python -I rollback.py <escenario>_ids.json` y relanzar.
   Nunca dejar registros a medias en la org.
8. Verificar con SOQL (no con el log, la consola de Windows rompe los acentos):
   saldos en `LoyaltyMemberCurrency`, nivel en `LoyaltyMemberTier`, y `Referral` con
   `CurrentPromotionStage.Name` y `Status`.

## Fase 4 — Entrega

9. Guardar una memoria `project_<cliente>_demo.md` con los Ids principales y sumarla a MEMORY.md.
10. Responder con un resumen corto de la historia (protagonista, sus referidos y en qué etapa está
    cada uno) y los links que imprime el script, **cada uno como `## Label` real con la URL en la
    línea de abajo, nunca dentro de un bloque de código**:

## Programa Club <Marca>
<url>

## Programa de referidos
<url>

## Promoción "Invitá a un amigo"
<url>

## Socio/a: <Nombre> (cuenta)
<url>

## Socio/a: <Nombre> (miembro del programa)
<url>

## Referido completado (<amigo>)
<url>

## Amigo/a invitado/a (Lead <nombre>)
<url>

## Voucher de bienvenida <n>%
<url>

## Todos los referidos
<url>

11. Aclarar una limitación: los puntos y journals se cargan ya procesados; los procesos del
    programa no están configurados, así que una compra nueva en vivo no acredita puntos sola.
12. Ofrecer siguientes pasos: campaña de invitación a socios promotores
    (pc-crm-salesforce-demos-marketing + segmento con pc-crm-salesforce-demos-segmentos) o un agente
    que pida referidos al cerrar la conversación (pc-crm-salesforce-demo-agentes-builder).

## Reglas

- Nada de datos inventados sobre el cliente que se puedan contradecir: productos y marcas, de su web.
- Montos en USD realistas para el país.
- No tocar programas, promociones ni monedas existentes de otros clientes o del SDO.
- Toda escritura en la org va por el script (queda registrada en `_ids.json` para rollback).
