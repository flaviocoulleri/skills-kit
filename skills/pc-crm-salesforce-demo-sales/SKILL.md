---
name: pc-crm-salesforce-demo-sales
metadata:
  version: 2.2.0
  last_modified: 2026-10-23
description: >
  Crea un dataset completo de demo en Salesforce (Lead, Account, Contactos,
  Opportunities, Órdenes, Casos y Quote) para preparar una reunión comercial.
  Activar cuando el usuario diga "arma una demo de Salesforce", "necesito data
  de demo para la reunión con...", "prepárame un lead y una cuenta para
  mostrarle a...", "crea el escenario de demo", "necesito una oportunidad con
  productos para la demo", "pobláme el org con data de ejemplo", o pida
  construir un Lead, Account, Contact, Opportunity y Quote realistas para
  presentar frente a un cliente. Pide para quién es la demo, notas del
  analista y el link de la cuenta del cliente para inferir la temática; si no
  alcanza, pregunta directamente sobre qué temática construir. Resuelve
  siempre campos custom y picklists contra el schema real del org, nunca los
  inventa. Al finalizar entrega un panel "Sales Cloud" (Home, Lead, Account,
  Opportunity y Quote de la corrida, Forecast y Dashboard) más una sección
  "Cowork" con prompts sugeridos para seguir la gestión. Funciona en español
  e inglés.
---

# SF Demo Creator (Sales)

Arma un escenario de demo completo e interrelacionado sobre una temática, para que un vendedor lo use frente a un cliente. **Todo lo mecánico lo hacen los scripts de `scripts/`**. Claude solo decide la temática y escribe el contenido en un JSON. No escribas Apex anónimo ni hagas describes a mano: si algo falla, arreglalo en el script (una vez) y no en la corrida.

Org por defecto: `demos2026` (alias `automotive-berrios` = misma org). Copia para Cowork: `coworker`. Historial: `CHANGELOG.md`.

## Fase 1 — Contexto y temática

En un solo mensaje pedí: (1) para quién es la demo, (2) notas del analista y (3) el link de la Account del cliente o, si no lo hay, su sitio web.
- **Link de Salesforce:** leé su industria, descripción y tamaño.
- **Sitio web:** WebFetch de la home y después de las secciones del menú que explican el negocio (Nosotros, Productos, Servicios, Industrias, Clientes); no hace falta blog, legal ni careers.
- **Escenario:** el dataset representa una empresa que podría ser cliente del negocio de esa cuenta.
- **País y moneda:** detectalos acá (dominio, dirección, teléfono, notas).
- **Sin información suficiente:** preguntá la temática en lugar de inventarla.

Cerrá con: "Voy a armar el escenario sobre [temática] ([país]). ¿Confirmás?".

## Fase 2 — Schema desde la caché (1 comando)

`python scripts/org_profile.py --org <alias>` imprime en ~25 líneas:
- record types y picklists clave;
- campos custom resueltos por label ("Frecuencia de compra", "Campañas respondidas", "Cantidad total de compras", "Asunto");
- Ids fijos: Pricebook estándar, Campaign "All Email Marketing", User "Flavio Coulleri" y BusinessHours.

Usa la caché `cache/<alias>.json`, que se regenera sola si tiene más de 7 días. Usá `--refresh` si la org cambió o un campo no aparece.

Para elegir productos: `python scripts/org_profile.py --org <alias> --products "palabra1,palabra2"`. Si ninguno encaja con la temática, avisá antes de forzar productos genéricos.

## Fase 2.5 — Montos: siempre USD real

La org es **solo USD**. Pensá cada precio en moneda local y convertilo con el tipo de cambio del día (WebSearch "dólar oficial hoy <país>"). Si no podés buscarlo, usá esta referencia aproximada y avisalo: ARS 1.400 · CLP 950 · MXN 18,5 · GTQ 7,7 · COP 4.000 · PEN 3,7 · UYU 40 · BRL 5,4.

Ejemplo: 1 millón de pesos argentinos son unos USD 700. Hay productos del catálogo con precio cargado en moneda local (por ejemplo 42.500 por una creatina): en ese caso poné `"usd"` en la línea; no se toca el PricebookEntry. El script valida los rangos según `size`.

## Fase 3 — Spec JSON + plan (gate bloqueante)

1. Escribí el spec en el scratchpad siguiendo `references/spec-format.md`. Contenido mínimo:
   - Account con todos los campos de negocio y `_logo`. En B2B, además una `parent_account` (holding o casa matriz real o verosímil).
   - Lead con Status "New" y los campos de calificación (LEAD SCORING del `org_profile.py`) completos: es el lead ICP ideal.
   - 4-6 `extra_leads` de **otras** empresas del mismo mercado, con calificación variada: 1-2 ideales, 2 medios y 1-2 fuera de ICP.
   - Comité de compra: 4-5 Contacts en B2B (el primero con `_from_lead`), con Department, TitleType, DepartmentGroup, `label:Influencia`, `_reports_to` y `_acr_roles`. En Person Account sigue siendo `[]`.
   - 3-4 Opportunities:
     - 1 `_chosen` con ≥3 `_lines`, Description, NextStep, ≥3 `_roles` (incluido Decision Maker o Economic Buyer) y `_competitors`.
     - 1 `_risk`: cierre este mes, un solo contacto sin rol de decisión, NextStep "esperando…" y `_activities` de hace más de 21 días.
     - 1 Closed Lost con motivo y competidor.
   - 7 Orders (6 genéricas + 1 `_linked`).
   - 3 Cases.
   - 3 Visits (2 Completed + 1 Planned).
   - 1 Quote, con `"PDF__c": "<Cliente>"` (ver Fase 4.5).
   - 6 actividades por cada destino (account, lead, opportunity, quote), con variedad de Type. En la oportunidad elegida, al menos 1 Event pasado con `_summary` (resumen, decisiones, próximos pasos y riesgos de la reunión).
   - Archivos: 2 "Facturación …" en la account, 1 en la order ligada y 1 "Cotización …" en la quote.
   - 1 `account_plan` (B2B) con FODA de la relación, 2-3 objetivos y medidas con `_related` a la oportunidad elegida, la order ligada y la cuenta matriz.

   Todo coherente con la temática, sin placeholders. Estos datos alimentan Pipeline Forecasting (riesgo y señales del deal), el mapa de relaciones, Account Planning y los agentes de prospección y calificación. Los `warn` del validador indican qué parte de la demo va a quedar flaca.
2. `python scripts/build_demo.py --org <alias> --spec <file> --validate-only`. No escribe nada: imprime la tabla del plan (montos en USD ≈ moneda local) y la lista de errores. Corregí el spec hasta que diga `VALID`.
3. Mostrá la tabla al usuario y **esperá un "sí" explícito** antes de escribir.

## Fase 4 — Creación + verificación + Cowork (1 comando)

`python scripts/build_demo.py --org <alias> --spec <file> --replicate coworker`

En ~2 minutos crea todo en orden, en lotes, con los gotchas resueltos en código:
- Orders en Draft y después al status final.
- `Product2Id` en las QuoteLineItem.
- BusinessHours, RetailStore/PlaceId y VisitorId.
- Campaign en la oportunidad elegida.
- Bypass de duplicados para el Contact homónimo.
- Jerarquía de cuentas, ReportsTo de los contactos, roles de compra (Account y Opportunity), competidores y el Account Plan completo con sus vínculos.

También sube `logo.jpg` (`account_logo.py`), verifica los montos y el logo, copia todo a coworker (`replicate_to_coworker.py`) e imprime un JSON con `errors`, `warnings`, `counts`, `links`, `coworker` y `logo.preview`. El resultado queda en `runs/<AccountId>.json`.
- Abrí `logo.preview` (Read) para revisar que la imagen tenga sentido. Si no, volvé a subirla con `python scripts/account_logo.py ... --query/--url` (la más nueva es la que se ve).
- Si `errors` no está vacío, reportalo tal cual. Si es un problema nuevo del script, arreglá el script y anotá el caso en `CHANGELOG.md`.

## Fase 4.5 — PDF Quote Builder (siempre, sin que lo pidan)

Toda demo de Sales lleva su botón de cotización en PDF con la marca del cliente. En Quote hay un campo de texto `PDF__c`: cada cliente tiene su botón en la página de Quote, visible solo cuando `PDF__c` es igual a su nombre. Así nunca hay que agregar el botón a mano.

1. **Nombre del cliente (`<Cliente>`):** el sufijo PascalCase corto de la empresa para la que es la demo (Fase 1), sin espacios ni tildes; por ejemplo `Hunter` o `Vitalis`. Es a la vez el sufijo del LWC (`quotePdfDownloadButton<Cliente>`) y el valor de `PDF__c`. Ponelo en el spec como `"PDF__c": "<Cliente>"` dentro de `quote` desde la Fase 3, así la Quote nace marcada.
2. **Botón con la marca:** si `quotePdfDownloadButton<Cliente>` ya existe en la org (corrida anterior del mismo cliente), reusalo. Si no, seguí la skill `pc-crm-salesforce-quote-pdf-builder` con estos datos ya resueltos, sin volver a preguntarlos:
   - proyecto base `C:\Users\Flavio\sf-demo-build\quote-pdf-alfa`;
   - la org de la corrida y el sufijo `<Cliente>`;
   - el sitio web de la Fase 1;
   - la Quote recién creada como ejemplo.

   El gate de marca de esa skill sigue vigente: mostrá el preview como Artifact y esperá el ok antes de desplegar.
3. **Página de Quote + filtro:** `python scripts/quote_pdf_page.py --org <alias> --component quotePdfDownloadButton<Cliente> --value <Cliente> --account <AccountId>`.
   - Agrega el LWC a la página "Quote - Default" (`SDO_Sales_Quote_Default`, la de Sales Console), arriba del sidebar junto a los otros botones de PDF, con el filtro de visibilidad `{!Record.PDF__c} = <Cliente>`.
   - Si el botón ya estaba en la página, solo reescribe su filtro; nunca lo duplica.
   - Despliega la página y marca `PDF__c = <Cliente>` en todas las Quotes de la Account.
   - Si devuelve `errors`, reportalos tal cual.

En coworker no se hace: la página y los LWC viven solo en la org de la demo.

## Fase 5 — Reporte final

Abrí con un resumen narrativo de 3-5 oraciones con los datos reales:
- quién es la persona del Lead y por qué se interesó (según su LeadSource);
- cómo llegó a la oportunidad elegida (monto en USD);
- en qué quedó (la quote y el próximo paso).

Después, markdown real (**nunca dentro de un bloque de código**):

## Sales Cloud
### Home
https://pr1782405263810.lightning.force.com/lightning/page/home
### Lead / ### Cuenta / ### Oportunidad / ### Quote
(los `links` del JSON, cada uno bajo su `###`; la Quote ya muestra el botón de PDF del cliente)
### Cuenta matriz / ### Plan de cuenta / ### Oportunidad en riesgo / ### Leads
(solo los `links` que no vengan en `null`)
### Forecast
https://pr1782405263810.lightning.force.com/lightning/page/forecasting?c__forecastingTypeId=0Dbaj000009xD7JCAU&c__forecastingOwnerId=005aj00000Y5ysnAAB&c__forecastingTerritoryId=000000000000000
### Dashboard
https://pr1782405263810.lightning.force.com/lightning/r/Dashboard/01Zaj000008MhlfEAC/view?queryScope=userFolders

## Cowork
### Cuenta (coworker) / ### Oportunidad (coworker)
(los links de `coworker` del JSON)

Después van 5 prompts en texto plano, adaptados a los datos reales:
1. Pipeline de la Account: "Qué oportunidades tengo abiertas con [Account]…".
2. Cómo avanzar la oportunidad elegida, usando su NextStep y el comité de compra (quién decide y quién falta involucrar).
3. Qué hacer con la oportunidad en riesgo: por qué está trabada y cómo reactivarla.
4. Si hay Visit Planned a futuro, preparar esa visita; si no, proponer una.
5. Reporte de pipeline en el rango real de CloseDate.

Home, Forecast y Dashboard son links fijos de demos2026. Si la corrida se hizo en otra org, avisá.

## Fase 6 — Contexto reutilizable (para otra skill)

Cerrá con un bloque copiable que incluya:
- org, temática y país;
- cuenta matriz, Account, Lead, leads extra y Contacts (con sus roles);
- la oportunidad elegida (Id, etapa, USD) y la oportunidad en riesgo;
- el Account Plan (Id y objetivos);
- productos, Quote y Orders;
- el botón de PDF (`quotePdfDownloadButton<Cliente>`) y el valor de `PDF__c`;
- los Ids de coworker;
- los datos fijos (Campaign "All Email Marketing" y visitante Flavio Coulleri).

Solo valores reales, nada de `<...>`.

## Referencias

- `references/spec-format.md`: formato del spec (lo único que hay que leer en una corrida normal).
- `references/write-map.md`, `references/sf-cli-patterns.md`, `references/duplicate-workaround.md`: contrato de campos e historial de gotchas. **Solo para depurar** un fallo nuevo; sus reglas ya están implementadas en `build_demo.py`.
- Scripts: `org_profile.py` (caché), `build_demo.py` (validar/crear), `account_logo.py` (foto), `replicate_to_coworker.py` (copia a Cowork, también usable sola con `--account`), `quote_pdf_page.py` (botón de PDF en la página de Quote con filtro por `PDF__c`).
