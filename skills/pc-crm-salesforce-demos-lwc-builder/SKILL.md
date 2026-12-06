---
name: pc-crm-salesforce-demos-lwc-builder
metadata:
  version: 0.1.0
  last_modified: 2026-09-25
description: >
  Construye tarjetas LWC "Customer 360" para la record page de cualquier objeto de
  Salesforce (estándar o custom) con el look nativo de Lightning de la familia ya
  usada en demos2026: header con foto/logo o ícono, badges de estado, 3 stat tiles,
  grilla de detalle a 2 columnas y secciones opcionales, alimentadas por Apex con
  WITH USER_MODE sobre data real del org. Aprendido de accountCustomer3603,
  serviceResourceCustomer360, serviceAppointmentCustomer360, productDetailsCard,
  fslAssetDetails y vehiculo360Related. Activar con "armame un LWC 360 para
  [objeto]", "haz una tarjeta como la de Account para Case", "necesito un
  componente de resumen para la record page de...", "crea el customer 360 de...",
  "quiero una card tipo FSL Asset Details para...", "un LWC que muestre el
  vehículo/cliente/producto relacionado", o cualquier pedido de componente visual
  de resumen de un registro para una demo o POC. Resuelve campos y picklists
  contra el schema real, genera LWC + Apex + test, despliega tras confirmación y
  deja el link a Lightning App Builder. NO es para arquitectura en capas de
  proyectos productivos (pc-crm-salesforce-lwc-builder), botones de PDF de
  cotización (pc-crm-salesforce-quote-pdf-builder) ni wireframes
  (pc-crm-salesforce-wireframe-builder). Por defecto corre contra demos2026.
  Español e inglés.
---

<!-- Changelog
0.1.0 (2026-09-25): Primera versión. Derivado de 7 LWC reales de demos2026 (Account → accountCustomer3603, Vehiculo__c → vehiculo360/vehiculo360Related, WorkOrder/Asset → fslAssetDetails, ServiceAppointment → serviceAppointmentCustomer360, ServiceResource → serviceResourceCustomer360, Product2 → productDetailsCard). Nombre dentro de la familia pc-crm-salesforce-demos-*; "-builder" para no chocar con pc-crm-salesforce-lwc-builder.
-->

# SF Demos — LWC Builder (tarjetas Customer 360)

Genera una tarjeta de resumen para la record page de un objeto, idéntica en
lenguaje visual a las que ya existen en demos2026. El usuario elige el objeto y qué
contar; el skill resuelve el resto contra el org real y despliega.

Archivos del skill:

- `references/gallery.md` — los 7 componentes de referencia, qué aporta cada uno y
  por qué `vehiculo360` es legacy. **Léelo antes de diseñar.**
- `references/design-system.md` — tokens, paleta de badges, íconos y reglas de texto.
- `assets/template/` — plantilla canon: `card.html|js|css|js-meta.xml`,
  `Controller.cls`, `ControllerTest.cls`, `class.cls-meta.xml`, con placeholders
  `__LIKE_THIS__`.

## Reglas duras (salen de la galería)

1. **Data real, nunca mock.** Todo sale del org vía Apex o UI API. Ningún array de
   ejemplo hardcodeado en el JS, ningún default inventado cuando un campo viene vacío
   (se muestra `—`).
2. **Schema real.** Campos, relaciones hijas y valores de picklist se leen con
   `sf sobject describe`. Las keys de los mapas de estilo son los **API values**
   reales del picklist.
3. **`lwc:if` / `lwc:else`**, nunca `if:true`. **`lightning-icon`**, nunca emojis.
4. **Sin marca del cliente en el código** (ni textos tipo "concesionaria Toyota").
   El acento es Salesforce Blue salvo que el usuario pida branding explícito.
5. **Prefijo CSS único** de 2–5 letras en todas las clases y tokens.
6. **Estados loading / error / (empty)** siempre presentes.
7. **Apex**: `with sharing`, `WITH USER_MODE` en cada query, `@AuraEnabled(cacheable=true)`,
   `AuraHandledException` con mensaje legible, counts por `AggregateResult` (un
   `COUNT(Id)` por hijo, no subqueries), counts default `0`.
8. **Imagen del header** = archivo `logo.jpg` (o `photo.jpg` para personas) adjunto
   al registro → `/sfc/servlet.shepherd/version/download/<VersionId>`; si no hay,
   iniciales. Validar la URL con `SAFE_URL_PATTERN` en el JS.
9. **UI en español, formato `es-MX`**, tildes y ñ correctas; strings no-ASCII que
   viajen en JSON por sf CLI van escapados `\uXXXX`.
10. **Encapsulado**: se crean bundles y clases nuevas. No se edita metadata
    compartida (FlexiPages activas, overrides de acciones, componentes de otro
    cliente) sin pedido explícito.

---

## Fase 0 — Org y objeto

- Org por defecto: **demos2026**. Si el pedido es de automotriz, preguntar si va a
  `automotive2026`. Para listar orgs: `sf org list --skip-connection-status`.
- Pedir: **objeto** (label o API name) y, si lo hay, qué quiere destacar ("que se
  vea cuántos casos abiertos tiene", "la garantía", "el técnico asignado").
- Si pide varios objetos, se hace un componente por objeto (o uno multi-objeto
  estilo `fslAssetDetails` si comparten la misma entidad de fondo).

## Fase 1 — Descubrimiento contra el org

```bash
sf sobject describe -o <org> -s <Object> --json > <scratch>/<Object>.json
sf data query --use-tooling-api -o <org> -q "SELECT DeveloperName, MasterLabel FROM LightningComponentBundle WHERE NamespacePrefix = null" --result-format csv
```

Del describe sacar:

- Campo nombre (`nameField`), campos de estado/tipo (picklists + valores activos),
  fechas, montos, lookups relevantes (Account, Contact, Owner, Product2…).
- `childRelationships` candidatos a tiles (Contacts, Cases, WorkOrders,
  AssignedResources, ServiceResourceSkills…). Verificar que el objeto hijo sea
  consultable y el campo lookup exista.
- Nombres de bundle ya usados → elegir uno libre (`<object>Customer360`, si existe
  `<object>Customer3602`…).
- Si el pedido se parece a un componente de `references/gallery.md`, **bajarlo** y
  partir de él.

Tomar **un registro real** con data (`sf data query ... LIMIT 5`) para validar el
diseño y para el preview.

## Fase 2 — Diseño (confirmar con el usuario)

Presentar una ficha corta y esperar OK:

| Bloque | Propuesta |
|---|---|
| Bundle / Label / prefijo | `caseCustomer360` / Case Customer 360 / `cs360` |
| Header | modo `file` (logo/foto → iniciales) o `icon` (`standard:case`) · eyebrow "Caso" · título · subtítulo `A · B` |
| Badges | Status (mapa por valor real) · Priority |
| Tiles (3) | ícono + label + fuente (`COUNT` de hijo, campo número, o texto con `_small`) |
| Detalle (2 col) | 4–6 campos; cuáles siempre visibles (`—`) y cuáles con `lwc:if` |
| Secciones opcionales | foto grande · lista de relacionados · descripción · alertas calculadas |
| Estrategia de datos | ver abajo |

**Estrategia de datos** (elegir la más simple que alcance):

- **A — Controller único con DTO interno** (default; Account/SR/SA). Una llamada
  imperativa en `connectedCallback`. Sirve casi siempre.
- **B — Híbrido `getRecord` + Apex** (productDetailsCard): campos del propio registro
  por UI API (se refrescan solos al editar) + Apex solo para archivos/relacionados.
- **C — En capas Controller → Service → DAO → DTO** (fslAssetDetails): cuando el
  componente vive en **más de un objeto** o resuelve el registro a través de un
  lookup. Seguir el estándar de `pc-crm-salesforce-lwc-builder` para las capas.
- **D — Wrapper "relacionar"** (vehiculo360Related): si la tarjeta muestra un
  registro vinculado por lookup editable → picker cuando está vacío, tarjeta hija +
  "Cambiar"/"Quitar" cuando no.

**Preview**: antes del deploy, componer un HTML fiel (mismos tokens/CSS, data del
registro real de Fase 1) y publicarlo como Artifact para que el usuario lo vea.

## Fase 3 — Generación

Proyecto SFDX en el scratchpad (`sfdx-project.json` + `force-app/` creados antes del
primer retrieve/deploy). Copiar las plantillas y reemplazar placeholders:

| Placeholder | Ejemplo |
|---|---|
| `__PREFIX__` | `cs360` |
| `__BUNDLE__` / `__CLASS__` | `caseCustomer360` / `CaseCustomer360` |
| `__LABEL__` / `__DESCRIPTION__` | Case Customer 360 / Vista 360 del caso — UI nativa Lightning… |
| `__OBJECT__` | `Case` |
| `__NAME_FIELD__` | campo título real del describe: `Name` (Account, Product2, ServiceResource, Asset), `Subject` (Case, ServiceAppointment, WorkOrder), `CaseNumber`… **No asumir `Name`**: Case/WorkOrder/ServiceAppointment no lo tienen |
| `__CONTROLLER__` / `__DTO__` / `__METHOD__` / `__ID_PARAM__` | `CaseCustomer360Controller` / `Case360Data` / `getCase360Data` / `caseId` |
| `__EYEBROW__` / `__EMPTY_MESSAGE__` / `__ERROR_MESSAGE__` | Caso / … / Error al cargar los datos del caso. |
| `__IMAGE_FILE__` | `logo` (empresas/productos) o `photo` (personas) |
| `__TILEn_ICON__` / `__TILEn_LABEL__` / `__DETAIL1_LABEL__` / `__LIST_LABEL__` | de la ficha de Fase 2 |
| `__CHILD1__` / `__CHILD1_LOOKUP__` | `CaseComment` / `ParentId` |

Luego **renombrar los campos genéricos del DTO** (`tile1Value`, `detail1`,
`subtitleA`…) a nombres de negocio (`openCaseCount`, `accountNumber`, `industry`) en
Apex, JS y HTML — la plantilla es un esqueleto, el resultado debe leerse como los
de la galería. Borrar bloques opcionales, formatters y CSS que no se usen. En modo
`icon`, reemplazar el avatar por el `lightning-icon` y quitar `imageUrl` del Apex.

Test: `@TestSetup` con data realista, casos positivo, con archivo de imagen, Id
nulo, Id de otro objeto; y bulk (200) si hay DAO. Cobertura objetivo ≥ 90 %.

Verificar que no queden placeholders: `grep -rn "__[A-Z0-9_]*__" force-app` → vacío.

## Fase 4 — Gate y deploy

Mostrar la lista de archivos a crear y el org destino; **esperar confirmación**.

```bash
sf project deploy start -o <org> -d force-app --test-level RunSpecifiedTests --tests <Controller>Test --wait 20
```

El deploy con tests tarda ~7 min en demos2026: correrlo en background.

Si falla: leer el error, corregir (típicos: campo sin FLS en `USER_MODE`, valor de
picklist inexistente en el test, objeto FSL que exige campos obligatorios) y
reintentar. Tras 3 intentos fallidos, frenar y mostrar el error al usuario.

## Fase 5 — Ubicación en la página

Por defecto **no** se edita ninguna FlexiPage (es metadata compartida). Entregar:

- Link a un registro real: `<instanceUrl>/lightning/r/<Object>/<Id>/view`.
- Instrucción: *Editar página → buscar "<Label>" en Custom → arrastrar a la columna
  lateral → Guardar*.

Si el usuario pide que quede puesto: retrieve de la FlexiPage asignada, agregar el
`componentInstance` del bundle en la región indicada, mostrar el diff, confirmar y
desplegar solo esa FlexiPage.

Si hay browser disponible, abrir el registro y sacar screenshot de la tarjeta
renderizada como prueba.

## Fase 6 — Salida final

Con headers markdown reales (no dentro de un bloque de código):

## Componente
- Bundle, label, objeto(s), prefijo, estrategia de datos.

## Archivos desplegados
- LWC + clases Apex, resultado de tests y cobertura.

## Links
- Registro de ejemplo · Lightning App Builder · Artifact del preview.

## Próximos pasos sugeridos
- Adjuntar `logo.jpg`/`photo.jpg` a registros de la demo, sumar el componente a
  otras páginas, variante para otro objeto.
