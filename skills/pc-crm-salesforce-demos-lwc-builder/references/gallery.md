# Galería de referencia — los LWC de los que aprendió este skill

Todos viven en el org **demos2026**. Cuando un pedido se parezca a uno de estos,
**bájalo y úsalo como punto de partida** en vez de arrancar de la plantilla vacía:

```bash
sf project retrieve start -o demos2026 -m "LightningComponentBundle:<bundle>" "ApexClass:<Controller>" "ApexClass:<Controller>Test"
```

| Objeto (página) | Bundle | Etiqueta | Prefijo CSS | Datos | Header | Estado |
|---|---|---|---|---|---|---|
| Account | `accountCustomer3603` | Account Customer 360 3 | `c360n` | Apex `AccountCustomer360V3Controller.getAccount360Data(accountId)` | Archivo `logo.jpg` → iniciales | ✅ Canon |
| ServiceResource | `serviceResourceCustomer360` | Service Resource Customer 360 | `sr360` | Apex `ServiceResourceCustomer360Controller.getServiceResource360Data(serviceResourceId)` | Archivo `photo.jpg`/`logo.jpg` → iniciales | ✅ Canon |
| ServiceAppointment | `serviceAppointmentCustomer360` | Service Appointment Customer 360 | `sa360` | Apex `ServiceAppointmentCustomer360Controller.getServiceAppointment360Data(serviceAppointmentId)` | Ícono fijo `standard:service_appointment` | ✅ Canon |
| Product2 | `productDetailsCard` | productDetailsCard | `pd360` | `getRecord` (campos) + 2 Apex `ProductDetailsController.getProductLogoUrl` / `getKitComponents` | Logo → iniciales + sección Foto + lista de kit | ✅ Canon (variante híbrida) |
| WorkOrder + Asset | `fslAssetDetails` | FSL Asset Details | `fad` | `@wire` Apex en capas `AssetDetailsController → Service → DAO → DTO` | Ícono `standard:product`, nombre clickeable (NavigationMixin) | ✅ Canon (variante en capas) |
| Vehiculo__c / Account | `vehiculo360` | vehiculo360 | `v360` / `mb-*` | `getRecord` con 19 campos | Hero oscuro con foto + patente | ⚠️ Legacy — no copiar el estilo |
| Opportunity / Account | `vehiculo360Related` | vehiculo360Related | `v360r` | `getRecord` + `updateRecord` + `lightning-record-picker` | Wrapper que embebe `c-vehiculo360` | ✅ Patrón "relacionar registro" |

## Anatomía común de las 5 tarjetas canon

De arriba hacia abajo, siempre en este orden:

1. **Loading** — `lightning-spinner` centrado, `min-height: 200px`.
2. **Error** — caja roja suave con `utility:error`, `role="alert"`, mensaje del `error.body.message`.
3. **Empty** (solo si el registro puede "no resolver" nada, ej. WorkOrder sin Asset) — caja gris con `utility:info`.
4. **Header** — avatar circular 72px (56px si es ícono) + eyebrow en mayúsculas azul (el nombre del objeto en español: "Cuenta", "Recurso de Servicio", "Cita de Servicio", "Producto") + nombre `h2` con ellipsis + subtítulo `A · B`.
5. **Badges** — `lightning-badge` pill (`radius 999px`), coloreados vía `style` con un mapa JS keyed por el valor de picklist.
6. **3 stat tiles** — ícono `utility:*` azul + número grande + label en mayúsculas. Si el valor es texto (código, "En 3 días", unidad) se suma `*-tile-num_small`.
7. **Detail grid** — 2 columnas, separada por `border-top`. Label en mayúsculas gris, valor en negrita. Campos siempre-presentes muestran `—`; opcionales se ocultan con `lwc:if`. Texto largo → `*-detail_full`.
8. **Secciones opcionales** — foto grande, lista de relacionados (kit), descripción. Cada una con `border-top`.

## Qué aporta cada una

- **accountCustomer3603**: el patrón base completo. Aggregates con un `SELECT COUNT(Id)` por objeto hijo (no subqueries). `readCustomField` para campos custom opcionales (`Segment__c`). `isAccessible()` sobre campos numéricos sensibles. Formato `Intl.NumberFormat('es-MX', currency)` con `UserInfo.getDefaultCurrency()`. `wonOppsLabel` = "3 ($1,200,000)".
- **serviceResourceCustomer360**: mapa de códigos → label (`ResourceType` `T` → "Technician") y badge Activo/Inactivo a partir de un booleano. Foto acepta `photo` o `logo`.
- **serviceAppointmentCustomer360**: header con ícono (no es persona). Mapa de estilos por cada valor del picklist `Status`. Dirección compuesta. `Intl.DateTimeFormat` fechas. Tile relativo "Hoy / En N días / Hace N días".
- **productDetailsCard**: se puede mezclar `getRecord` (campos simples, se refresca solo al editar) con Apex para lo que UI API no da (archivos, relacionados). `getFieldValue` helper propio. Lista de kit con `x{qty}`.
- **fslAssetDetails**: sirve para **dos objetos** (lo detecta en Apex con `recordId.getSObjectType()`), estado *empty*, `SAFE_URL_PATTERN` para imágenes, `NavigationMixin` para ir al registro. Imagen: archivo `logo.jpg` del registro, si no la del Product2 (`purl__c`). Service mapea el estado de garantía a ícono + variante, así el LWC no hace `if` sobre picklists.
- **vehiculo360Related**: cuando la tarjeta muestra un registro *relacionado* por lookup: si el lookup está vacío muestra `lightning-record-picker`; si no, embebe la tarjeta hija con botones "Cambiar" / "Quitar" (`updateRecord` + toast).

## Por qué `vehiculo360` es legacy

- Usa `if:true`/`if:false` (deprecados) en vez de `lwc:if`/`lwc:else`.
- Paleta propia oscura (`--mb-*`, hero `#0f172a`) — rompe la familia visual nativa.
- Emojis como íconos (📷 🔧 🛡) en vez de `lightning-icon`.
- Textos de marca **hardcodeados** en la lógica ("concesionaria Toyota", "Garantía Extendida Toyota") y `toLocaleString('es-AR')` mezclado con `es-MX`.
- Sin estados de loading/error; el `@wire` ignora `error`.
- Default inventado (`garantiaMeses: 36`) cuando el campo viene vacío.

Lo rescatable: la **idea** de alertas calculadas (service próximo por km, garantía por vencer) y la ficha técnica como lista `{label, valor}`. Si se pide algo así, rehacerlo con la anatomía canon: alertas como sección opcional con `lightning-icon` y textos parametrizados, sin marca fija.
