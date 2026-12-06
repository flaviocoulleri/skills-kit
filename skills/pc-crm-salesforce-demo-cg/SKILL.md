---
name: pc-crm-salesforce-demo-cg
metadata:
  version: 1.18.1
  last_modified: 2026-10-22
description: >
  Crea de cero una demo de Salesforce Consumer Goods Cloud para una marca de
  consumo masivo que le vende a una cadena retail: catálogo CG de la marca
  (Package con UoM y precio, líneas nivel Product), cadena ancla con extensión
  y tienda, Sales (lead, oportunidades, acuerdo, orden, cotización), TPM (5
  promociones, una por mecánica, con táctica, productos, tiendas y Sales Folder
  con imágenes de la marca) y visitas con tareas de precio y frentes. Activar con
  "arma una demo de CG", "demo de Consumer Goods Cloud para [marca]", "demo de
  TPM / trade promotion", "demo de promotoría / retail execution", "armame
  promociones y visitas para la marca X", "pobla cg2 con...", o una demo para un
  fabricante que vende a Walmart, Soriana, Jumbo, Coto, etc. Pide marca y sitio,
  notas y foco; baja productos e imágenes reales del sitio. Resuelve templates,
  record types y validation rules contra la org (default cg2). No rebrandea
  escenarios existentes. ES/EN.
---

<!-- Changelog
1.19.1 (2026-12-02): dos bugs de `cg_build.py` vistos con Comestibles Ricos. (1) La tarea "Frentes" del Visit_Job tomaba la última plantilla cuyo nombre empieza con "Frentes", que era "Frentes de góndola <Marca>" (tipo PDV) de otra demo, y las 12 tareas fallaban con "El valor no existe o no coinciden los criterios de filtro"; ahora usa "Frentes (de producto)" y nunca las de góndola. (2) El `Sort` de las preguntas de góndola chocaba con el de otra demo (`crc32 % 40`); ahora parte de máximo existente + 10. Además `--replicate` se omite si el build tuvo errores: usar `--replicate-only <alias>` después. `image_url` acepta `file:///` para imágenes locales. Si la org de Cowork por defecto no existe (coworker4), pasar el alias real (hoy `coworker2`).
1.18.1 (2026-10-23): el LWC de la ficha de Cuenta (`alertasInteligentes<Prospecto>`) es autocontenido y en español: ya no usa `smartAlertList` (compartido y en inglés). "Ver más" despliega el detalle de la alerta con una acción sugerida que navega a la cuenta o a sus promociones, "Ver menos" lo cierra y "Descartar" la oculta. `alerts.json` admite `detail` por alerta. `cg_home.py` es idempotente al volver a correrlo. Aplicado a Starbrands.
1.19.0 (2026-10-26): la app de cada demo muestra la cotización con `SDO_Sales_Quote_Default` (donde está el botón de PDF con marca). `cg_home.py` agrega (o reemplaza) el override View/Quote de la app `<Prospecto>`; antes la ficha de Quote de la app usaba otra página y el botón no aparecía (Pureza). Aplicado a la app Molino Cañuelas.
1.18.0 (2026-10-22): nueva Fase 8 — Marketing al final de cada demo: segmento de cuentas inactivas (sin compras hace más de 2 meses) + email + WhatsApp, con la campaña y el flow de `pc-crm-salesforce-demos-marketing`, en `demos2026`. Incluye los campos de Data Cloud, las 36 cuentas de la ciudad principal, la ingesta del stream, el segmento verificado por SQL y el bloque `# Marketing` al final de la guía. Probado con Kativa.
1.17.1 (2026-10-20): bug del PDF de la cotización: `cg_quote_pdf.py gen` vaciaba el logo y la foto (0 bytes) cuando el origen era el mismo archivo del recurso estático, y el PDF salía con imágenes rotas. `gen` ya no copia sobre sí mismo ni deja archivos vacíos y `deploy` falla si un static resource queda con menos de 1 KB en la org. Regla: después de cada deploy del PDF, generar el PDF de prueba y **mirar la imagen** (logo y hero visibles) antes de entregar. Corregido en Kativa.
1.17.1 (2026-10-20): la org de Cowork por defecto pasa a `coworker4` (flavio.coulleri@demos2026.4.com.mx; la `coworker` vieja se quedó sin tokens). `--replicate` sin valor la usa (`COWORK_ORG`); la guía final y los comandos de `SKILL.md` la nombran.
1.17.0 (2026-10-20): Cowork en una org nueva (aplicado en `flavio.coulleri@demos2026.4.com.mx`, alias `coworker4`). `--replicate-only <alias>` sirve para cualquier org de Cowork. Nuevo `scripts/cg_cowork_prep.py`: crea `Sell_Out_Mensual__c` (createMetadata síncrono) y da permisos de objeto y campo a los perfiles internos (sin FLS los campos no se ven). `cowork_history` y los extras funcionan aunque falte el objeto (sell-in, crédito, inventario y pedido retenido se cargan igual; el sell-out se completa al reintentar). Gotcha: una org recién creada puede tener la cola de despliegues de metadata en `Pending` durante ~20 minutos y bloquear con "admin operation already in progress"; no cancelar despliegues ajenos, esperar.
1.17.0 (2026-10-20): la cotización lleva actividades: 4 tareas (2 completadas: envío y seguimiento; 2 abiertas: negociación y vigencia) y 2 reuniones (una pasada, una futura) con la compradora, creadas en `cg_build.py` (`quote_activities`; override con `sales.quote.activities`). Aplicado a la cotización de Kativa.
1.16.0 (2026-10-20): el forecast avanzado y el dashboard por zona van SIEMPRE (la demo de Kativa se armó con `forecast.enabled: false` y faltaban los links de la guía). El spec lleva `forecast` con `stories` (una `catalog` en la tienda ancla: altas del lanzamiento y una baja; una `credit_block` en la otra tienda) y las tiendas en zonas distintas (`Account.Zona__c`: Centro / Pacifico...) para que el dashboard muestre más de una zona. Nuevo `--forecast-only` para demos ya creadas (reconstruye promociones y líneas desde la org). Bugs corregidos en `forecast()`: el alias en un SELECT sin agregado rompía la copia de dimensión y mediciones (la pantalla de previsión avanzada quedaba plana) y el set de referencia se elegía al azar entre sets de otros tipos (EmissionsActivity); ahora es uno de `AdvAccountForecastFact`. Aplicado a Kativa.
1.15.0 (2026-10-20): extras de la cuenta siempre (activos, casos, invitaciones y respuestas de encuesta) y nombres de producto en el acuerdo de ventas. (1) El spec lleva siempre `extras` con 4 activos de la marca, 4 casos (quiebre de stock, diferencia de precio en factura, cabecera sin material POP, reclamo cerrado; cada uno con un activo propio y contacto de la cadena) y 3 invitaciones (Case_CSAT_NPS_Survey ligada al caso cerrado, Net Promoter Score, Customer Satisfaction). `cg_build.py` ahora crea las invitaciones con `OptionsAllowGuestUserResponse = true` y la skill **responde las 3 en el navegador integrado** (estrellas / NPS / comentario / Finalizar; la de casos tiene página de bienvenida con Siguiente) y verifica con SurveyResponse. (2) Bug: las líneas del acuerdo de ventas se guardaban con la clave del producto (`ker_sh`) como Name; ahora llevan el nombre real del producto. Aplicado a Kativa.
1.14.0 (2026-10-20): la ficha de cuenta sale con todos los campos visibles llenos. Nuevo paso `campos de la cuenta y cuenta principal` en `cg_build.py` (y `--account-fields-only`): teléfono, estado del cliente, prioridad, Perfect Store Score (promedio de PSQ de las visitas completadas), última visita, empleados, ID externo y región en cada tienda, y crea la cuenta principal de cada cadena (p. ej. "Tottus Perú", "Plaza Vea") con extensión, jerarquía comercial y filas aplanadas, de modo que "Cuenta principal" y "Parent Account Name" no salen vacíos. Días desde la última visita es fórmula y se calcula solo. Aplicado a Kativa.
1.13.0 (2026-10-20): preguntas de góndola por PDV, como las de Líder Híper Vespucio. Nuevo paso `preguntas de góndola (PDV)` en `cg_build.py` (y `--visit-questions-only` para demos ya creadas): plantilla de PDV `Gondola <Marca>`, un PDV por tienda, 8 preguntas (Job_Definition_Template tipo Question con medición PDV: exhibidor armado, frentes, % de participación, precio vs. competencia, quiebre de stock, material POP, promoción vigente, foto de góndola), lista `Ejecución en góndola <Marca>` en la plantilla de visita propia y una respuesta por pregunta en cada visita completada. Las respuestas de producto (Precio / Frentes) quedan en 2 por visita para que el panel muestre 2 + 8 como Tucapel. Texto de las preguntas desde la marca y la promoción Consumer vigente; override con `questions` en el spec. Aplicado a Kativa.
1.12.0 (2026-10-20): las visitas completadas salen con datos de verdad. Nuevo paso `datos de visitas completadas` en `cg_build.py` (y `--visit-data-only` para demos ya creadas): llena todos los campos de la ficha (duración efectiva, semana, fecha completado, geolocalización de inicio y fin, estado de ubicación, índices de distribución / OoS / PSQ, nota, inspección de góndola), crea las 6 tareas de evaluación, un pedido estándar activado ligado a "Place Order" (alimenta `lastVisitStorePerformance`), un pedido CG con líneas, hasta 8 respuestas de visita y 3 archivos del producto ligados a las visitas (alimentan `visitRelatedRecordsPanel`). Verificado con Kativa llamando a los dos controladores Apex.
1.11.0 (2026-10-20): la ficha de Cuenta de la app también es propia. `cg_home.py` duplica la FlexiPage `Account` de la org como `<Prospecto>_Account`, reemplaza el LWC "Alertas Inteligentes - Tucapel" (`alertasInteligentesTucapel`, sobre `smartAlertList`) por `alertasInteligentes<Prospecto>` con las mismas 4 alertas del home, y apunta el override de Cuenta de la app a esa página. Probado con Starbrands (Tucapel queda intacta).
1.10.0 (2026-10-20): la app de la demo tiene su propio home. Nuevo `scripts/cg_home.py`: duplica el home de CG (`RCG_IDO_Home_CG_Cloud_App_Home`) como `<Prospecto>_Home`, crea el LWC `aiAlerts<Prospecto>` (tarjeta "Inteligencia de Mercado" como el `aialertstucapel` de Tucapel: imagen de producto, etiqueta, mensaje, ayuda, botón con navegación y Descartar) y apunta la pestaña Inicio de la app al home nuevo. Fase 5c ampliada. Probado con Starbrands.
1.9.1 (2026-10-20): la app duplicada NO lleva logo (lo pone el usuario). `cg_app.py` ya no sube ni asigna logo y la skill pasa el link del App Builder (`<mydomain>/visualEditor/appBuilder.app?id=<Id de la app>`) para que lo cargue él.
1.9.0 (2026-10-20): al invocar la skill se duplica la app Lightning de referencia "Tucapel" con el nombre del prospecto (p. ej. "Starbrands") con `scripts/cg_app.py`: mismas pestañas, páginas y barra de utilidades, color de encabezado y logo de la marca, y visibilidad copiada de la original. Nueva Fase 5c. Probado en cg2 (app Starbrands).
1.8.3 (2026-10-20): nuevo `scripts/cg_compare.py` (compara una cuenta de demo contra la de referencia que funciona, por defecto Líder Híper Vespucio: hijos, extensión, frecuencia de visita, surtido, producto y unidades) y su paso en la Fase 6 ("Crear pedido" / listas en blanco). Con Kativa dejó las diferencias a la vista en un comando.
1.8.2 (2026-10-20): "Crear pedido" en blanco en la app (Kativa). Comparada con Líder Híper Vespucio / "Tucapel / Ventas": la plantilla de visita NO era la causa (la de Tucapel tampoco tiene referencias de tour). Faltaba en la cuenta y el catálogo: extensión con `Order_Role_Orderer_Type = Direct`, `Customer_Role_Price_Type = factory`, roles de entrega y pagador, `Class_Of_Trade = SM` y `Date_Closure`; productos `Commodity` con fechas de entrega; unidades con `Is_Price_Unit` y piezas por unidad padre; `StoreAssortment.EndDate = 2099-12-31`. `extension()` ahora lo crea todo (constante `ORDER_READY_EXT`) y el nuevo `--order-ready-only` lo aplica a una demo vieja (aplicado a Kativa).
1.8.0 (2026-10-20): Fase 1 averigua y dice de qué país es la cuenta (y su ciudad principal). Nuevo paso `cuentas para Maps` en `cg_build.py` (+ `cg_geo.py`): 30-40 cuentas con dirección de envío y facturación y coordenadas repartidas por los distritos de la ciudad principal (PE/Lima, MX, AR, CL, CO) para Salesforce Maps; spec `maps` (giros del rubro, count, city, enabled). Probado en cg2 (30 cuentas creadas y borradas con `cg_cleanup`).
1.7.0 (2026-10-20): Cowork siempre responde las 4 preguntas tipo (crédito/liberar pedido, sin stock, sell-in 6 meses, top 3 vendidos). `cg_build.py` genera sell-out sintético y sell-in de 6 meses aunque no haya forecast (`cowork_history`), inventario con historias, pedido retenido y tareas, todo idempotente; nuevo `--replicate-only coworker` para demos ya creadas (aplicado a Kativa). La Fase 4/5 corren siempre con `--replicate coworker`.
1.6.2 (2026-10-20): jerarquía de la Fase 7: `#` para los títulos (marca y bloques) y `##` para los subtítulos (cada ítem con su link debajo).
1.6.1 (2026-10-20): los títulos y etiquetas de la Fase 7 son literales, idénticos a la guía de Tucapel.
1.6.0 (2026-10-20): Fase 7 reescrita al formato de guía de demo de Flavio (Credenciales, Slides, Maps, Sales, Coworker, CG app offline), con un link por línea y notas de presentador. Las credenciales no se guardan en la skill.
1.5.1 (2026-10-19): `--visit-template-only`: retrofit de la plantilla de visita propia `<Marca> / Ventas` sobre una demo creada antes de la 1.3.0 (Kativa se armó con `Grocery / Sales` y se corrigió así: 6 visitas y 2 frecuencias de visita pasaron a la plantilla propia; la lista de promoción lleva los 12 SKU de la marca). Un build nuevo ya la crea solo; este modo es solo para demos viejas.
1.5.0 (2026-10-19): Aprendido en la demo de Kativa (Starbrands, Perú, Tottus). Nueva Fase 5b: PDF de la cotización con `scripts/cg_quote_pdf.py` (gen + deploy: crea `Quote.PDF__c` por Tooling API, FLS en perfiles internos, deploy por partes, botón con regla de visibilidad y PDF de prueba). `cg_build.py` crea la Quote con validez +30 días y la dirección de la tienda. `spec-format.md`: etapas válidas de Opportunity (`Discovery`/`Negotiation`; no existen `Prospecting` ni `Negotiation/Review`). Fase 1: los nombres de producto pueden venir solo en las imágenes del sitio. Gotchas de ejecución en Windows.
1.3.0 (2026-10-16): Aislamiento de la demo automatizado en `cg_build.py`: plantilla de visita propia `<Marca> / Ventas` con listas de trabajo genéricas y de promoción propias (nunca `Grocery / Sales`), y sin `Account_Org_Unit` compartido salvo `team.share_org_unit: true`. Sin ejecutar de punta a punta todavía: validar en la próxima demo nueva.
1.2.0 (2026-10-16): Aprendido al llevar Tucapel a pedidos en la app. `cg_build.py` ahora crea SKU Package con Product_Type Commodity y fechas de entrega 2000-2099, UoM con precio y piezas por unidad, surtido de venta del cliente (Customer Selling Assortment) para Standard, vigencia de StoreAssortment a 2099 y tipo de precio `factory` en la extensión (evita "No se pudo encontrar el esquema de cálculo"). Aún MANUAL (documentado en cg-write-map, sección "Aislar la demo"): plantilla de visita propia + listas de trabajo genéricas, quitar Account_Org_Unit compartido, plantilla de pedido propia con surtido de documento de ventas, composición de fotos de góndola (`gondola_compose.py`).
1.1.0 (2026-10-14): Aprendido en la demo de Tucapel (arroz, Chile, Líder). `cg_build.py` ahora crea lo que hace falta para que la cuenta aparezca en la app CG Offline (responsables por Username, AccountTeamMember, Account_Org_Unit, estado 010, jerarquía aplanada, frecuencia de visita, surtido por tienda), la dirección de envío con coordenadas, GTIN por país, la jerarquía de criterios 1-6 del producto, historias de forecast (catalogación / crédito bloqueado), su periodo de ajuste y su dashboard propio filtrado por set, y el bloque `extras` (activos, PDV, casos, pedidos CG, invitaciones de encuesta; `--extras-only` sobre una demo ya creada). Las respuestas de encuesta no son creables por API: se envían desde el enlace de la invitación (ver cg-write-map).
1.0.0 (2026-10-05): Primera versión. Armada a partir de la demo de Reynera en cg2 (rebrandeo de Soriana → Home Depot, promociones, Sales Folder y visitas) y validada creando y borrando una promoción Consumer y una Selectable completas (táctica, producto de táctica, tienda), una visita y una tarea de visita. Aprendizajes de esa corrida en `references/cg-write-map.md` y `references/sf-cli-cg-patterns.md`.
-->

# Demo de Consumer Goods Cloud

Arma de cero un escenario CG Cloud coherente alrededor de **una marca CPG real** (el prospecto) y **una cadena retail** (su cliente), para mostrarlo en una reunión comercial.

Esta skill **escribe registros en Salesforce**. Respeta el gate pre-write (Fase 4) y la verificación post-write (Fase 6) sin excepciones. Todo template, record type, Sales Org y picklist se resuelve contra la org real (`references/sf-cli-cg-patterns.md` sección 2); los Ids de `references/cg-write-map.md` son solo de `cg2`.

**Nunca mezclar demos.** Cada corrida crea sus propios registros. No reusar ni editar cuentas, productos, promociones o visitas de otras demos (Diana, YPF/Cabrales, Kroger, etc.), ni editar `PricebookEntry` compartidos. Si el usuario quiere rebrandear un escenario existente, esta skill no lo cubre: avisarlo y hacerlo como tarea aparte.

**Camino recomendado: `scripts/cg_build.py`.** Claude escribe solo el contenido creativo en un `spec.json` (formato en `references/spec-format.md`) y el script resuelve Ids, crea todo en orden, deja un manifiesto, audita mezclas y imprime links:

```
python scripts/cg_build.py --org cg2 --spec spec.json --validate-only     # sin escribir: errores + plan
python scripts/cg_build.py --org cg2 --spec spec.json --replicate  # crea todo + copia a Cowork (SIEMPRE con --replicate; sin valor usa la org de Cowork por defecto `coworker4`; tras el OK de la Fase 4)
python scripts/cg_build.py --org cg2 --spec spec.json --replicate-only coworker4 --manifest <manifiesto>   # demo ya creada: copia a Cowork y completa historia, crédito e inventario (idempotente)
python scripts/cg_build.py --org cg2 --spec spec.json --extras-only --manifest <manifiesto>   # solo activos / PDV / casos / pedidos / encuestas sobre una demo ya creada
python scripts/cg_build.py --org cg2 --spec spec.json --forecast-only --manifest <manifiesto>   # retrofit: forecast avanzado (set, partners, facts, historias) + dashboard por zona
python scripts/cg_build.py --org cg2 --spec spec.json --account-fields-only --manifest <manifiesto>   # retrofit: campos visibles de la cuenta + cuenta principal de la cadena
python scripts/cg_build.py --org cg2 --spec spec.json --visit-questions-only --manifest <manifiesto>   # retrofit: preguntas de góndola por PDV + respuestas en las visitas completadas
python scripts/cg_build.py --org cg2 --spec spec.json --visit-data-only --manifest <manifiesto>   # retrofit: campos, tareas, pedidos, respuestas y archivos de las visitas completadas
python scripts/cg_build.py --org cg2 --spec spec.json --order-ready-only --manifest <manifiesto>   # retrofit: deja una demo vieja lista para "Crear pedido" en la app (extensión Direct, productos Commodity, unidades con precio, surtido a 2099)
python scripts/cg_build.py --org cg2 --spec spec.json --visit-template-only --manifest <manifiesto>   # retrofit: plantilla de visita propia "<Marca> / Ventas" + listas sobre una demo ya creada (visitas y frecuencia de visita pasan a usarla)
python scripts/cg_cleanup.py --manifest <manifiesto> [--yes]               # borra exactamente lo de la corrida
```

Las fases de abajo describen lo que hace el script y sirven para revisarlo o hacer un ajuste a mano con los helpers de `scripts/cg_helpers.ps1` (PowerShell; el tool Bash no puede invocar `sf` en esta máquina, pero sí correr `python`).

**Cómo correrlo en esta máquina (verificado con Kativa):**
- Poné el `spec.json` en la carpeta de scratchpad y corré `cg_build.py` con `PYTHONIOENCODING=utf-8` (si no, la consola rompe las tildes de la tabla).
- La corrida completa (~290 registros) tarda **15–20 minutos**: lanzala con `run_in_background` redirigiendo la salida a un log. La salida llega bufferizada, así que para ver el avance leé el manifiesto `cg_manifest_<slug>.json` (cuenta registros por objeto).
- Corré siempre `--validate-only` antes: detecta etapas de Opportunity inexistentes, zonas fuera del picklist, nombres de producto o cuenta duplicados.
- El spec de visitas por persona multiplica: `per_person: 2` con 3 personas = 6 visitas. El forecast va siempre activo (también con foco TPM), porque la guía final lleva sus links; sin `wholesale` si no es el foco.

---

## Fase 1 — Contexto

Pedí en un solo mensaje:

1. **Marca del prospecto y su sitio web** (p. ej. "Reynera, reynera.com.mx").
2. **Notas del analista**: quién va a estar en la reunión, dolores, qué quieren ver.
3. **Cadena ancla**: a qué cadena le vende la marca en la demo (p. ej. Walmart, Soriana, Chedraui, Jumbo, Coto). Si no la dicen, proponé la más relevante del país según las notas.
4. **Org**: por defecto `cg2`. Confirmar si es otra.

Después:

- **Recorré el sitio de la marca** con WebFetch: la home para ver el menú y después las secciones de productos/categorías. Sacá **8 a 12 SKUs reales** (nombre exacto, presentación, precio de lista si aparece) agrupados en **4 a 6 familias**, y las URLs de 6 a 10 imágenes de producto y del logo. Nunca inventar SKUs de otro rubro.
- **Leé el foco en las notas** y clasificalo: KAM/cuentas, TPM/promociones, ejecución/promotoría, mayoreo/prospección, forecast. Afecta qué se arma con más detalle y el guion final:
  - Si el foco es ejecución o promotoría, poné más visitas.
  - Si el foco es TPM, poné más detalle en promociones y Sales Folder.
  - Si las notas dicen que algo queda fuera (por ejemplo precios y costos), no lo pongas en el centro del guion.
- **Si el sitio no lista nombres de producto** (por ejemplo, grillas de imágenes en Wix/Squarespace sin texto): descargá las imágenes de producto, armá una hoja de contactos con Pillow (miniaturas numeradas) y mirala con `Read`. Los envases traen el nombre y la línea impresos o como pie de foto. Armá los SKUs con esos nombres y usá cada `image_url` del sitio para el SKU correspondiente. Los precios de lista pueden salir del e-commerce de la cadena (en Perú, Tottus vía Falabella) con una búsqueda; si no, estimalos en USD y avisalo.
- Si el logo de la marca es blanco sobre transparente, se usa sobre un fondo oscuro (ver Fase 5b); no se puede poner directo sobre blanco.
- **País, ciudad principal y moneda**: averiguá de dónde es la cuenta (dominio del sitio, notas, cadena, el link o el texto que pasó el usuario). Si es claro, **decíselo** ("Es de Perú: moneda PEN, ciudad principal Lima"); si hay duda (marca regional, varios países), preguntá. De ahí salen el país del spec, la moneda y la ciudad donde se arman las cuentas de Maps (Fase 5).

Cerrá con una línea: "Armo la demo de **[Marca]** ([rubro]) vendiéndole a **[Cadena]** en [país], con foco en [foco], más 30-40 cuentas en [ciudad principal] para Salesforce Maps. ¿Confirmás?" No avances sin el OK.

---

## Fase 2 — Org y configuración CG (nunca inventada)

Con los helpers cargados (`references/sf-cli-cg-patterns.md` secciones 1–3):

1. Confirmá la org y que tenga el namespace `cgcloud` (si no lo tiene, avisá y frená).
2. Resolvé **por nombre** todo lo de la tabla "Configuración CG" de `references/cg-write-map.md`:
   - Sales Org `0001`, Account Template, Product Template `Product`.
   - Record types `SellablePromotion`, `DisplayPerAbs`, `Editable` y `Customer`.
   - Los 5 Promotion Templates y los Tactic Templates `Display` y `Build Promo`.
   - El Visit Template y los Job Definition Templates `Precio` y `Frentes`.
   - El Sales Folder Template, el Standard Price Book y el usuario visitante.

   Si alguno no existe, mostrá los candidatos activos más parecidos y que el usuario elija.
3. Leé las validation rules activas de `cgcloud__Promotion__c`, `cgcloud__Tactic_Product__c` y `Product2` (sección 3). Si hay reglas distintas a las documentadas en el write-map, contemplalas en el plan.
4. **Chequeá que no exista ya** una Account con el nombre de la cadena + tienda propuesto ni productos con los mismos nombres. Si existen, proponé otro nombre de tienda en vez de pisar.

Guardá todo en variables de la corrida; no vuelvas a describir lo mismo.

---

## Fase 3 — Montos (USD, pensados en moneda local)

La org trabaja en USD. Pensá cada precio en moneda local y convertilo con el tipo de cambio del día (WebSearch "dólar hoy <país>"; si no hay búsqueda, aproximar y avisar: MXN ≈ 18,5 · ARS ≈ 1.400 · CLP ≈ 950 · COP ≈ 4.000 · PEN ≈ 3,7). Un SKU de consumo masivo cuesta entre USD 1 y USD 60. Una oportunidad con una cadena va de USD 20.000 a USD 500.000. En el plan mostrá cada monto como `USD 28 (≈ MXN 520)`.

---

## Fase 4 — Plan de escritura (gate bloqueante)

Antes de escribir nada, mostrá una tabla con todo lo que se va a crear (nombres reales, no placeholders):

| Bloque | Objeto | Cant. | Detalle |
|---|---|---|---|
| Catálogo | Product2 Package | 8–12 | SKUs reales del sitio, con GTIN y precio USD |
| | Unit_of_Measure | 3 por SKU | ConsumerUnit, SalesUnit (pedible), Layer |
| | PricebookEntry | 1–2 por SKU | Standard (y Global si existe) |
| | Product2 nivel Product | 4–6 | "Línea <familia> <Marca>" para la promoción Selectable |
| Cuenta | Account + extensión CG + RetailStore | 1 + 1 + 1 | "<Cadena> <Tienda>", template Customer |
| Maps | Account con dirección de envío y facturación + coordenadas | 30–40 | Puntos de venta (cliente y prospecto) repartidos por los distritos de la ciudad principal del país (Lima en Perú), para Salesforce Maps; direcciones de ejemplo |
| | Logo | 1 | `logo.jpg` de la cadena |
| Sales | Contact / Lead / Opportunity | 3 / 1 / 3 | Lead = prospecto distinto de la cadena |
| | SalesAgreement / Contract / Order / Quote | 1 / 1 / 1 / 1 | Con SKUs de la marca |
| | Event / Task | 3 / 3 | Asuntos con el rubro real |
| TPM | Promotion + Tactic | 5 + 5 | Una por mecánica, con lema y fechas actuales |
| | Tactic_Product | 4–15 por promo | Selectable → líneas Product; resto → Packages |
| | Promotion_Store | 1+ por promo | La cuenta ancla |
| | Sales Folder + Sell Sheets + archivos | 1 + 3 + 6–10 | Imágenes reales de la marca |
| Ejecución | Visit | 3–5 | 2–3 completadas (pasado) + 1–2 planificadas (futuro) |
| | Visit_Job | 2 por visita | Precio y Frentes sobre SKUs de la marca |
| Extras de la cuenta | Asset / PDV (POS) | 4 / 4 | Exhibidores de la marca y puntos de exhibición, con plantilla de PDV existente |
| | Case | 4 | Quiebre de stock, material POP, diferencia de factura, reclamo cerrado; cada uno con un activo **propio** |
| | Pedidos CG (Order + Order_Item) | 4 | Plantilla Direct; 2 liberados ligados a visitas, 2 iniciales; IVA del país |
| | SurveyInvitation + SurveySubject | 3 | Contacto de la cadena; sitio de Experience Cloud activo |
| Catálogo | Jerarquía criterios 1-6 | 1 árbol | Categoría > Subcategoría > Marca > Línea > Variedad > Formato, con códigos de 12 dígitos |
| Forecast | Set + partners + historias + dashboard | 1 set | Catalogación y crédito bloqueado; dashboard y reportes propios filtrados por set |

Validá contra `references/cg-write-map.md` que cada campo T/N tenga valor. **Esperá un "sí" explícito**: son ~100 registros.

---

## Fase 5 — Creación (en este orden)

Cargá los helpers (`. <skill>\scripts\cg_helpers.ps1`, `$global:CgOrg = '<alias>'`). Usá `CgComposite` para lotes y revisá `success` de cada resultado. Ante un error de validación, leé la regla (sección 3 de patterns), corregí y reintentá **solo** lo que falló.

1. **Catálogo**:
   - Insertá los Packages con todos los campos del write-map. `cgcloud__Description_1_Language_1__c` es obligatorio y `cgcloud__Sales_Org__c` no se manda, porque sale del Product Template.
   - Cargá 3 UoM por Package.
   - Cargá los PricebookEntry.
   - Insertá las líneas de nivel Product.
2. **Cuenta**:
   - Insertá la Account con RT `Customer` y su template.
   - Verificá si se creó sola la `cgcloud__Account_Extension__c`; si no, creala con la Sales Org y las fechas de rol del write-map.
   - Insertá el RetailStore.
3. **Logo de la cuenta**: usá `scripts/account_logo.py` de la skill hermana `pc-crm-salesforce-demo-sales`, con `--mode company --name "<Cadena>" --domain <sitio de la cadena>`. Corrélo primero con `--dry-run` y revisá la imagen.
4. **Sales**, en este orden (el detalle de cada objeto está en el write-map):
   1. Contactos.
   2. Lead (un prospecto distinto de la cadena).
   3. 3 oportunidades. A la principal, setearle `Pricebook2Id` y después cargarle las líneas.
   4. SalesAgreement con productos.
   5. Contrato.
   6. Orden: insertarla en Draft, cargar los ítems y recién ahí activarla.
   7. Cotización con sus líneas.
   8. Eventos y tareas.
5. **TPM**: por cada una de las 5 mecánicas:
   1. Insertá la Promotion con RT `SellablePromotion`, el template, la cuenta ancla, el lema y las fechas. Las fechas de colocación (Placement) y de entrega (Delivery) tienen que caer **dentro** de la vigencia de la promoción. Fase `Planning`.
   2. Insertá su Tactic: RT `DisplayPerAbs`, template, mismas fechas, `LumpSum` y `Deduction`.
   3. Cargá los Tactic_Product. En la Selectable van **solo líneas de nivel Product**; en las demás, Packages. No repetir producto dentro de la misma táctica.
   4. Cargá el Promotion_Store: `cgcloud__Store__c` apunta a la **Account**.
   5. Elegí lemas y fechas según el calendario comercial del país. Una de las promociones tiene que estar vigente hoy.
6. **Sales Folder**:
   1. Creá el folder (sin `cgcloud__Description__c`).
   2. Creá 3 sell sheets con argumentos reales del sitio y su nota de ubicación en tienda.
   3. Vinculalos al folder con orden.
   4. Vinculá la promoción Selectable al folder.
   5. Bajá las imágenes de la marca a la carpeta de scratchpad y subilas con `CgUploadFile`: 1–2 por sell sheet y 4–6 en la promoción Selectable. Si son muchas, corré la subida en background.
7. **Visitas**:
   1. Creá 3–5 Visit: RT `Editable`, Visit Template, `PlaceId` = RetailStore, `AccountId`, Responsible y Accountable.
   2. Completá `cgcloud__Subject__c` con "<Cuenta> | <calle> (<formato>) <Rubro> / Ventas": es el título que muestra la página.
   3. Las completadas llevan fechas `Actual*` en el pasado; las planificadas, solo fechas planificadas a futuro.
   4. Por visita, 2 Visit_Job (Precio y Frentes) sobre SKUs de la marca. En las completadas, con `Value` y `Done`.
   5. Fotos de góndola: solo si el usuario pasa una foto real con productos de la marca.

---

## Fase 5b — PDF de la cotización (si el usuario lo pide)

Es el patrón de `pc-crm-salesforce-quote-pdf-builder` (botón LWC + Visualforce) aplicado a la Quote que creó `cg_build.py`. Se corre **después** del build, porque necesita el Id de la Quote.

1. **Marca**: sacá colores y logo del sitio de la marca (`brand-scraping.md` de la skill hermana). Color primario: el de los envases o el `mask-icon`/`theme-color` del sitio. Logo blanco → compuesto sobre `1A1A1A` con Pillow.
2. **Hero**: una foto de producto real, a ~400×520 con fondo blanco. Si la imagen del sitio trae pies de foto impresos, se ven en el PDF: avisalo.
3. **Preview como Artifact (obligatorio antes de desplegar)**: HTML fiel al PDF con los datos reales de la Quote (consultá `QuoteLineItems` por SOQL), y esperá el OK. Datos de pago, dirección y teléfono de ejemplo se marcan como tales.
4. Escribí `brand.json` (formato en el docstring de `scripts/cg_quote_pdf.py`) y corré:

```
python scripts/cg_quote_pdf.py gen    --brand brand.json --project <SFDX quote-pdf-alfa>
python scripts/cg_quote_pdf.py deploy --org cg2 --brand brand.json --project <SFDX quote-pdf-alfa> --quote <QuoteId> --account <AccId> --pdf prueba.pdf
```

   `deploy` crea `Quote.PDF__c` si falta, da FLS en los perfiles internos, despliega por partes, agrega el botón a "Quote - Default" con la regla `{!Record.PDF__c} = <Sufijo>`, marca la Quote y genera un PDF de prueba.
5. **Revisá el PDF** (convertí la página a PNG con PyMuPDF y mirala con `Read`) y mandalo con `SendUserFile`.

Gotchas verificados en cg2 (2026-10-19):
- `cg2` **no tiene `Quote.PDF__c`**; el deploy de su metadata falló con `UNKNOWN_EXCEPTION`. Por eso se crea por Tooling API (`POST /tooling/sobjects/CustomField`, descripción en ASCII).
- El deploy de todas las clases + página + LWC en un solo `sf project deploy` también falló con `UNKNOWN_EXCEPTION`; por partes (cada componente en su orden de dependencia) anda. Los errores tipo "página no existe" o "variable no existe" al desplegar de a una clase solo indican que falta el orden: page y static resources antes que Service/Controller.
- El perfil "Usuario de Platform estándar" no admite el objeto Quote: el FLS falla ahí y se ignora.
- Los datos que usa el PDF (validez, dirección del cliente) salen de la Quote: `cg_build.py` ya los carga.

---

## Fase 5c — App de la demo (siempre)

Al invocar la skill se **duplica la app Lightning "Tucapel"** (la de referencia de CG: inicio CG, Maps, Visitas, Calendario de promociones, Cuentas, Oportunidades, etc.) con el nombre del **prospecto** (la empresa, no necesariamente la marca: para Kativa se llamó "Starbrands"). La original no se toca.

```
python scripts/cg_app.py --org cg2 --name "<Prospecto>" --color <hex de la marca>
```

- `--color`: el color primario de la marca (el mismo del PDF de la cotización). **No se pone logo**: lo carga el usuario. El script imprime el link del App Builder (`<mydomain>/visualEditor/appBuilder.app?id=<Id de la app>`, con el mydomain `my.salesforce.com` de la org) y la skill lo pasa en el reporte final.
- El script reescribe etiqueta, color y descripción (y quita el logo de Tucapel), despliega solo la app nueva y copia la visibilidad por perfil. Es idempotente.
- Link para la guía final: App Builder (para el logo) y `<mydomain>/lightning/app/c__<NombreSinEspacios>` (p. ej. `.../lightning/app/c__Starbrands`). El ítem "home → app <Prospecto>" de la Fase 7 usa este nombre.
- Si el prospecto no tiene un nombre distinto de la marca, usá el nombre de la marca. Si dudás cuál usar, preguntá en la Fase 1.

**Home propio de la app + alertas inteligentes (siempre).** Después de crear la app, cada demo tiene su home y su tarjeta "Inteligencia de Mercado" (la referencia es el componente `aialertstucapel` del home de Tucapel). Claude escribe `alerts.json` con **4 alertas con datos reales de la demo** (mismo esquema que Tucapel):
1. Promoción en curso: una promo vigente con su fecha de fin real y la tienda ancla; botón "Ver Promociones".
2. Oportunidad de Surtido: un SKU que la tienda no tiene; botón "Ver Cuenta".
3. Alerta de Inventario: el SKU sin stock de los datos de Cowork (el mismo que Cowork reporta); botón "Ver Cuenta".
4. Exhibición Secundaria: dónde ubicar un SKU para compra por impulso; botón "Ver Cuenta".

Cada alerta lleva un `detail` (qué pasa + acción sugerida, 1-2 frases con datos reales) que se despliega al tocar "Ver más", y la imagen del SKU (PNG de ~300×390 con fondo blanco, del sitio de la marca). Después:

```
python scripts/cg_home.py --org cg2 --name "<Prospecto>" --alerts alerts.json --account <Id de la cuenta ancla>
```

Además deja la ficha de Cotización de la app (override View/Quote) apuntando a `SDO_Sales_Quote_Default`, la página con el botón de PDF de la Fase 5b; sin ese override el botón no aparece en la app. Si el PDF se despliega después, no hace falta repetirlo. El script genera el LWC del home (`aiAlerts<Prospecto>`), el LWC de la ficha de Cuenta (`alertasInteligentes<Prospecto>`, "Alertas Inteligentes - <Prospecto>", sobre el componente compartido `smartAlertList`, con las mismas 4 alertas) y los static resources; duplica el home de CG como `<Prospecto>_Home` (reemplaza `aialertstucapel`) y la ficha de Cuenta (FlexiPage `Account`) como `<Prospecto>_Account` (reemplaza `alertasInteligentesTucapel`), y apunta a ambas los overrides de la app (Inicio y Cuenta). No toca los homes ni fichas de otras apps. Despliega por partes (static resources, LWC, página, app). Imprime el link del Page Builder del home para ajustes. Los botones navegan a la cuenta y a su lista de promociones.

---

## Fase 6 — Verificación (bloqueante)

Con las consultas de `references/sf-cli-cg-patterns.md` sección 6:

- Cada promoción tiene su táctica, sus productos y su tienda.
- En la Selectable, todos los productos son de nivel Product.
- **Ningún producto, tienda, archivo ni visita de la cuenta pertenece a otra marca o demo.** Revisá nombres de productos de táctica, tiendas de promoción, títulos de archivos y el `cgcloud__Subject__c` de cada visita.
- Los textos con tildes quedaron bien. Compará el largo del texto guardado contra el esperado con `CgCheckText`: si el guardado es más largo, se corrompió y hay que reescribirlo escapado.
- Las fechas de las promociones son actuales y una está vigente hoy.
- **"Crear pedido" muestra productos en la app.** Antes de entregar la demo, corré `python scripts/cg_compare.py --org cg2 --account "<tienda ancla>" --product "<un SKU>"`: compara la cuenta contra Líder Híper Vespucio (Tucapel), que funciona. Tienen que coincidir la extensión de cuenta (sin diferencias), el producto (tipo Commodity, fechas de entrega), las unidades (consumo = unidad de precio) y el surtido de tienda (fin 2099). Si algo sale en blanco en la app, este reporte dice qué falta. Si coincide todo y sigue en blanco, los candidatos que la referencia tiene y la demo no son el **historial de pedidos CG** (`cgcloud__Order__c`, 37 en Líder) y el **surtido de venta del cliente** (solo para pedidos tipo Standard). `Direct` no debería necesitarlos.
- **Las visitas completadas tienen datos** (los componentes `visitRelatedRecordsPanel` y `lastVisitStorePerformance` de la ficha de visita no pueden salir vacíos): abrí una completada y comprobá que los campos de la ficha estén llenos, que haya 6 tareas, respuestas de visita, un pedido CG y archivos, y que cada cuenta tenga **al menos 2 visitas completadas** (sin la anterior no hay variación porcentual). Se puede validar sin abrir la app llamando a `StoreVisitPerformanceController.getLastVisitPerformance(<visitId>)` y `VisitRelatedRecordsController.getVisitRelatedRecords(<visitId>)` por Apex anónimo.
- **Las visitas completadas traen las 8 preguntas de góndola** (con PDV, estado Completada y su respuesta: Yes / No, número, 70 %, Middle), además de 2 respuestas de producto (Precio y Frentes). "Ver preguntas" depende de la lista `Ejecución en góndola <Marca>` en la plantilla de visita propia.
- **La ficha de la cuenta no tiene campos visibles vacíos**: teléfono, Customer Status, Priority, Perfect Store Score, Last Visit, Days Since Last Visited (fórmula), Parent Account Name / Cuenta principal, Region, Empleados y External ID. Abrirla o consultar los campos por SOQL antes de entregar.
- **El acuerdo de ventas muestra nombres reales de producto** (no claves como `ker_sh`), y la cuenta tiene casos (con activo propio), invitaciones de encuesta y **respuestas completadas** (`SELECT ... FROM SurveyResponse` con Status = Completed; las respuestas se envían en el navegador desde `InvitationLink`).
- **Forecast**: existe el set `Pronóstico <Marca>` con un partner por tienda y facts por producto × mes; en la tienda ancla la historia de catalogación (altas con uplift, baja con brecha); el dashboard `Pronóstico <Marca> por zona` muestra al menos 2 zonas. Los links de forecast, forecast avanzado y forecast por zonas de la guía final salen de aquí.
- **La cotización tiene actividades** (tareas completadas y abiertas, y reuniones pasada y futura) en la actividad de la ficha de la Quote.
- **La cuenta aparece en la app CG Offline** con el usuario de la app (en cg2: Mario `crep@procontacto.com.mx`, no el otro "Mario" admin): hay Account_Manager, AccountTeamMember, Org Unit, extensión en estado 010 y dirección de envío. Pedirle al usuario que sincronice y confirme.
- Los casos no heredaron un activo de otra demo (una automatización de cg2 completa "Starter Kit" de Omega, Inc. si el caso se guarda sin activo): todos llevan un activo propio.
- El forecast deja editar medidas (existe el periodo de ajuste para el perfil) y su dashboard solo suma el set de la demo.
- **Respuestas de encuesta**: `SurveyResponse` / `SurveyQuestionResponse` no son creables por API. Con `OptionsAllowGuestUserResponse = true` en la invitación, se responden abriendo `InvitationLink` en el navegador (clic en la etiqueta de la estrella, a veces hay que repetirlo; luego Finalizar) y se comprueba con `SELECT ... FROM SurveyResponse`.

Si algo falló o quedó a medias, corregilo o reportalo explícitamente. Nunca lo des por bueno en silencio.

---

## Fase 7 — Reporte final

El output es **la guía de la demo**, en markdown real y **sin fence** (`#` por título de bloque y `##` por subtítulo de cada ítem; cada ítem es una línea "qué mostrar → para qué" y, debajo, su link solo en una línea; mydomain real de la org; sin prosa de relleno antes). Es el formato que Flavio usa para presentar (validado con Tucapel). Empieza con el nombre de la marca y sigue este orden; si un bloque no se armó en la corrida, se omite entero:

```
# <Marca>

# Credenciales
<usuario de la org> / <contraseña>      (los de esa org que el usuario ya usa; nunca inventarlos ni escribirlos en la skill: si no los tenés, dejá el campo para que los complete)

# slides
<link del deck, si el usuario lo pasó; si no, omitir el bloque>

# Maps
## Buscar para prospeccion mercado
Salesforce maps personal → <país> → activar todo (las 30-40 cuentas de <ciudad principal> aparecen por su dirección de envío)
<mydomain>/lightning/n/maps__Maps
## Plazos de visita compartidos ventanas horarias
<mydomain>/lightning/n/maps__AdvRouteVisitWindows
## Maps advanced visit plans
<mydomain>/lightning/n/maps__AdvRouteTemplateBuilder
## Maps advanced route
<mydomain>/lightning/n/maps__AdvRoute
## Vista de visitas avanzada
<mydomain>/lightning/o/Visit/list?filterName=Avanzada
## Visita completa
<mydomain>/lightning/r/Visit/<Id de la completada más completa>/view
## Calendar
<mydomain>/lightning/o/Event/home?startDate=<AAAA-MM-01>&view=month

# Sales
<usuario> / <contraseña>
## home → app <Prospecto>
<mydomain>/lightning/page/home
app: <mydomain>/lightning/app/c__<Prospecto>
## Sales Representative Summary - Panel → como performan mis vendedores para medirlos
<mydomain>/analytics/dashboard/<Id del dashboard en la org>
## lead
<link del Lead>
## Cuenta + sales agreements en la cuenta canal moderno
<link de la Account>
Sales agreements esta en las ultimas tabs
Assortments esta dentro de store 360 → diseño de la tienda
## Oportunidad
<link de la Opportunity>
## Quote → descarga con branding
<link de la Quote>
## forecast
<link de la página de forecasting: tipo y owner reales de la org>
## forecast avanzado
* <tienda con el ajuste por catalogación>: <link del AdvAcctForecastSetPartner>
## Forecast por zonas
Dashboard "Pronóstico <Marca> por zona"
<link del Dashboard>
## Promocion avanzada
<link de la promoción Selectable>

# Coworker
https://pr1792509988154.my.salesforce.com   (org de Cowork actual: coworker4)
flavio.coulleri@demos2026.4.com.mx / <contraseña>
## Preguntas para Cowork
* cuál es la situación de crédito de <tienda ancla>? Puedo liberarle el pedido de <mes siguiente>?
* qué productos se están quedando sin stock en la tienda?
* compará el sell-in de los últimos 6 meses por producto
* cuáles son los 3 productos más vendidos de <Marca> en <tienda ancla>?

# CG app offline canal moderno
<usuario de la app (en cg2: Mario crep@procontacto.com.mx)> / <contraseña>
tomar orden como → direct order

# Marketing
## Campaña de marketing: <Prospecto> <Marca> - Reactivación de cuentas inactivas
<link de la Campaign en demos2026>
## Email - <Prospecto> <Marca> Reactivación
<link del contenido CMS del email>
## Whatsapp - <Prospecto> <Marca> Reactivación
<link del contenido CMS del WhatsApp>
## Flow: <nombre del flow>
<link del FlowRecord>
## Segmento
<link del MarketSegment>
```

Reglas del formato:
- Cada link es el de un registro **real** de la corrida (Ids del manifiesto) o de la org (dashboards, páginas); nunca un placeholder.
- **Los títulos y las etiquetas van exactamente como en el bloque de arriba** (mismas palabras, mayúsculas y orden: `slides` en minúscula, `CG app offline canal moderno`, `Preguntas para Cowork`, etc.); solo se reemplazan los `<...>`. Cada etiqueta es una nota de presentador corta, no una descripción larga.
- El bloque `# Coworker` va **siempre** (la demo siempre se replica a la org de Cowork `coworker4`) con las 4 preguntas textuales; solo cambian los nombres de la tienda ancla, la marca y el mes. Lo demás que no se armó (forecast, PDF) se omite.
- El bloque `# Marketing` va **siempre al final** de la guía (Fase 8), con los links reales de la campaña, el email, el WhatsApp, el flow y el segmento; el segmento va solo con su link (sin prosa de "segmento ideal"). Se aclara en una línea que el contador del segmento puede mostrar 0 hasta el próximo refresh de Data Cloud.
- Después de la guía, una línea: "Logo de la app (lo ponés vos): <link del App Builder>".
- Una línea final de aviso con lo que conviene **no** mostrar según el foco de la Fase 1 (por ejemplo, precios si los pidieron para otra sesión).

Cerrá con un bloque de contexto reutilizable para otras skills (por ejemplo `pc-crm-salesforce-demo-agentes-builder` para el agente de la marca, o `pc-crm-salesforce-demos-lwc-builder` para una tarjeta 360). Usá valores reales, sin placeholders:

```
--- Contexto de la demo CG (para reusar en otra skill) ---
Org: <alias> (<mydomain>)
Marca: <Marca> (<sitio>) — rubro <rubro>, país <país>
Cadena ancla: <Cuenta> (<Id>) — RetailStore <Id>
SKUs (Package): <lista corta con Ids>
Líneas (Product): <lista>
Promociones: <número — lema — mecánica — vigencia>
Sales Folder: <Nombre> (<Id>)
Visitas: <n completadas / n planificadas, fechas>
Foco de la reunión: <foco>
```

---

## Fase 8 — Marketing (siempre, al final)

Última fase de cada demo: **un segmento de cuentas inactivas (sin compras hace más de 2 meses) más el email y el WhatsApp de reactivación**, con la campaña y el flow que arma la skill `pc-crm-salesforce-demos-marketing` (andamiaje sin activar). Vive en **`demos2026`** (usar el alias `automotive-berrios`, Matías López), porque Data Cloud y el marketing solo están configurados ahí; las cuentas CG viven en `cg2` y no se usan para el segmento. Se hace **después** de la Fase 7 y se agrega al final de la guía. Orden (verificado con Kativa, 2026-10-21):

1. **Campos en Data Cloud**: `Marca_Principal` (Text) en Account, y se reutiliza la fecha de última compra que ya existe (`Fecha_Ultima_Compra__c`; en el DMO está mapeada como `Fecha_Ultima_Compra_c__c`). Se crean y mapean con `python ~/.claude/skills/pc-crm-salesforce-demos-segmentos/scripts/dc_fields.py --org automotive-berrios --fields fields.json` (tarda unos minutos: correr en background). Si Data Cloud no está configurado, frenar y avisar.
2. **36 cuentas de la ciudad principal** (reusar `scripts/cg_geo.py`; las mismas direcciones de ejemplo de Maps): `Marca_Principal__c` = la marca, `Fecha_Ultima_Compra__c` = la mitad hace 68-210 días (inactivas) y la otra mitad hace 4-50 días (activas). Record type por defecto del usuario (el RT `Business_Account` no está disponible para Matías). Sin RT explícito.
3. **Ingesta**: volver a correr el stream (`dc_fields.py ... --skip-deploy`, o `POST /ssot/data-streams/<id>/actions/run`) y esperar hasta que `SELECT COUNT(*) FROM ssot__Account__dlm WHERE Marca_Principal__c = '<Marca>'` devuelva las 36 (puede tardar 10-15 minutos; si el segmento se crea antes, queda con 0 miembros y no se puede borrar ni editar).
4. **Segmento** con `create_segment.py`: `Marca_Principal__c equal <Marca>` y `Fecha_Ultima_Compra_c__c before <hoy - 60 días>`; nombre "Cuentas <Marca> inactivas: sin compras hace más de 2 meses". Verificar los miembros por SQL (`/ssot/query-sql`): deben ser 18. El contador del segmento puede mostrar 0 hasta el próximo refresh; publicar con `POST /ssot/segments/<id>/actions/publish`.
5. **Campaña + email + WhatsApp + flow** con `build_campaign.py --org automotive-berrios --spec campaign.json` (spec con copy real de la marca y la promoción vigente de la demo; persona: dueño de un punto de venta; botón del WhatsApp "Quiero mi pedido"). Título: `<Prospecto> <Marca> - Reactivación de cuentas inactivas`.
6. **Cierre**: bloque `# Marketing` de la guía (Fase 7) y, en una línea, lo que falta para activar (publicar email y WhatsApp, adjuntar segmento y frecuencia al flow, elegir remitente y canal de WhatsApp, activar el flow: nada de eso es scriptable). Sin prompts de Einstein ni flujos avanzados salvo que el usuario los pida.

Reglas de la skill de marketing que siguen valiendo: nunca inventar claims ni descuentos fuera de las promociones de la demo; no agregar entregables extra (HTML, insights).

---

## Réplica para Cowork (org actual `coworker4` = flavio.coulleri@demos2026.4.com.mx; antes `coworker` = demos2026.3, sin tokens desde 2026-10-20)

**Org de Cowork:** una sola constante, `COWORK_ORG` en `scripts/cg_build.py`, y el alias del CLI (`sf alias set coworker4=flavio.coulleri@demos2026.4.com.mx`). Si hay que cambiarla, se cambia ahí y en este título. Una org nueva necesita antes `python scripts/cg_cowork_prep.py <alias>` (objeto de sell-out + permisos).

Si la cuenta ancla también se va a consultar desde Cowork (org `coworker`), Cowork **solo responde con lo que está en esos objetos**; sin datos dice "no hay registros". Antes de dar la demo por lista, cargar sobre la cuenta ancla de `coworker` (patrón de Zorro Abarrotero / Reynera):

- **Crédito:** `Account.CreditLimit__c` y `Credit_Balance__c` (el disponible `Credit_Remaining__c` se calcula). Un **pedido del mes siguiente en Draft** cuyo total excede el disponible, con la descripción "RETENIDO por crédito…", más 2 tareas (cobranza de la factura vencida y ampliación de línea). Sin esto, "¿puedo liberar el pedido?" responde "no hay límite".
- **Sell-in:** 6 meses de pedidos Activated (uno por mes, fecha día 5) con los mismos SKUs y precios del pricebook. Se crean en Draft con `sf data import tree` (Order + OrderItems anidados) y **después** se pasan a Activated con un update.
- **Sell-out:** `Sell_Out_Mensual__c` (Cuenta, Producto, Mes, Piezas, Venta, `Inventario_Tienda__c`, Fuente) por SKU × mes, con historias: un SKU en quiebre (sell-out > sell-in, inventario 0), uno bajo y 2–3 con sobreinventario (sell-out en baja).
- **Inventario:** `Product_Inventory__c` con `Location__c` = la tienda (Status `In Stock`/`Low Stock`/`No Stock` y `Message__c`). Es lo que responde "qué se queda sin stock / qué sobra".
- Los Casos de la tienda ya vienen de `--extras-only`, pero Cowork no los conecta solo con inventario: los datos de arriba son necesarios.
- Verificar con las 3 preguntas tipo: crédito/liberar pedido, qué productos sin stock/sobre inventario, sell-in vs sell-out por producto.

**Cowork siempre responde las 4 preguntas tipo (regla fija desde 1.7.0).** Toda demo de CG se corre con `--replicate` (org de Cowork por defecto: `coworker4`) y, sin forecast o con él, deja en `coworker` los datos para que Cowork conteste estas preguntas **con el texto idéntico**; solo cambian los nombres de la tienda ancla y de la marca (y el mes siguiente):

1. ¿Cuál es la situación de crédito de `<tienda ancla>`? ¿Puedo liberarle el pedido de `<mes siguiente>`? → `CreditLimit__c` / `Credit_Balance__c` y un pedido Draft del mes siguiente "RETENIDO por crédito" que excede el disponible, más 2 tareas (cobranza y ampliación de línea).
2. ¿Qué productos se están quedando sin stock en la tienda? → `Product_Inventory__c` por SKU: 1 sin stock, 1 con stock bajo, 2 con sobreinventario (cobertura > 6 meses).
3. Compará el sell-in de los últimos 6 meses por producto → 6 pedidos Activated (día 5 de cada mes, mismos SKU y precios del pricebook).
4. ¿Cuáles son los 3 productos más vendidos de `<Marca>` en `<tienda ancla>`? → `Sell_Out_Mensual__c` de 6 meses por SKU, con un ranking claro (el orden del spec es el ranking de ventas: poné los más vendidos primero).

`cg_build.py` lo hace solo (`cowork_history` + `replicate_cowork_extras`): sin forecast genera el sell-out sintético por SKU; con forecast usa el del forecast. Es idempotente: si la cuenta ya existe en coworker, no la copia de nuevo y completa lo que falte. Valores de crédito: spec `cowork.credito_usd` / `saldo_usd` (por defecto 60.000 / 91 %). Después de correrlo, verificá las 4 preguntas por consulta (crédito y pedido retenido, inventario por estado, pedidos Activated por mes, top 3 por suma de piezas) o preguntándole a Cowork.

Gotchas de CLI en esta máquina: correr `sf` desde PowerShell (desde Bash falla con "C:\Program"); texto ASCII sin acentos en `-v` y en JSON de import (el CLI lo lee como Latin-1); `sf data import tree` es mucho más rápido que un `create record` por fila (cada llamada tarda segundos).

---

## Pedidos de seguimiento sobre una demo ya armada (aprendido con Tucapel, 2026-10-16)

**Cuentas hijas (jerarquía de cuenta).** Para colgar sucursales de la cuenta ancla, insertá
Accounts con `ParentId` = ancla, RT `Customer`, y **`cgcloud__Account_Template__c` igual al del
padre**. Sin eso falla con "El Cliente principal y la Plantilla de clientes deben tener la misma
Organización de ventas". Copiá también Type, Industry, Website y dueño del padre, y un
`AccountNumber` correlativo (ej. LDER-0003…). Las direcciones son de ejemplo: avisalo.

**Actividades en Opportunity, Lead y Quote.** Tasks y Events se insertan con Apex. `WhatId` sirve
para Opportunity y Quote; para el Lead va `WhoId`. El Lead suele pertenecer a una cola, que no
admite tareas: poné `OwnerId` = el usuario. Mezclá completadas (pasadas), abiertas con
prioridad (futuras) y un Event por registro, con texto del negocio real. Fechas en torno a hoy.

**Visita completada con datos de verdad (si no, el LWC `lastVisitStorePerformance` sale vacío).**
Cada Visit completada necesita sus `AssessmentTask` (Facing, Share of Shelf, Out of Stock,
Promotion, Inventory, Place Order) y un `Order` activado con productos de la marca enlazado con
`AssessmentTaskOrder` a la tarea Place Order. Sin eso todo queda en 0.

**Preguntas de visita (botón "Ver preguntas" = página CG `CallQuestions`).** Salen de registros CG,
no de tareas. Orden: `cgcloud__POS_Template__c` temático → `cgcloud__POS__c` de la tienda con esa
plantilla → `cgcloud__Job_Definition_Template__c` tipo Question → `cgcloud__Job_Definition_List__c`
con sus `cgcloud__Job_DL_Job_Definition_Template__c` → `cgcloud__Visit_Job__c` por visita (POS,
definición y valor). Gotchas verificados:
- `cgcloud__Sort__c` es único por Job Template: usar rangos altos (9100+).
- Pregunta con medición PDV: la plantilla de PDV va en la entrada, no `POS_Type`; no llenar ambos.
- La entrada necesita `Sales_Org__c`, igual al de la pregunta.
- La plantilla de un POS no se cambia después de creado: crear un POS nuevo.
- Crear `cgcloud__Job_List__c` con esa lista falló por un filtro de lookup.
- Los `.apex` van en UTF-8 sin BOM; en PowerShell, un archivo temporal por script.
- Receta que funcionó en cg2 (Tucapel / Líder): preguntas con `Job_Template` Question (Sales Org 0001), `Measure_Type__c='POS'` (etiqueta "PDV"), `Active=true`; lista con RT `JDL`, `Job_Definition_List_Template__c` "*Standard (No Customer, No Products)", Visit Template de la marca, vigencia 2099; valores de Visit_Job: DomBool `1`/`0`, DomSmallInteger número, DomPercentScore `3|5|7|9`, DomUpMiddleDown `Up|Middle|Down`.
- Aún no se confirmó en pantalla que CallQuestions las muestre (solo por datos); abrir "Ver preguntas" para validar.

---

## Referencias

- `references/cg-write-map.md` — campos obligatorios por objeto, configuración CG a resolver, validation rules y gotchas verificados en cg2.
- `references/spec-format.md` — formato del `spec.json` que consume `cg_build.py` (incluye `extras`, `forecast.stories`, jerarquía y usuarios de la app).
- `references/sf-cli-cg-patterns.md` — uso de los helpers, resolución por nombre, consultas de verificación y formato de links.
- `scripts/cg_cowork_prep.py` — prepara una org nueva para Cowork (objeto de sell-out + permisos) antes de `--replicate-only <alias>`.
- `scripts/cg_home.py` — home y ficha de Cuenta propios de la app + LWC de alertas ("Inteligencia de Mercado" en el home y "Alertas Inteligentes" en la cuenta) (Fase 5c).
- `scripts/cg_app.py` — duplica la app Lightning "Tucapel" con el nombre del prospecto (Fase 5c).
- `scripts/cg_compare.py` — compara una cuenta de demo contra una de referencia que funciona (diagnóstico de pantallas en blanco de la app).
- `scripts/cg_quote_pdf.py` — PDF de la cotización de la marca: genera los archivos, crea `Quote.PDF__c`, FLS, deploy por partes, botón con regla de visibilidad y PDF de prueba (Fase 5b).
- `scripts/cg_helpers.ps1` — funciones PowerShell probadas: query, insert, composite, delete, subida de archivos y escape de tildes.
