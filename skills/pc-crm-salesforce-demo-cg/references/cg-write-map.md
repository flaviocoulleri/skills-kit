# Mapa de escritura — Consumer Goods Cloud (org de referencia `cg2`)

Verificado contra `cg2` (`flavio.coulleri.cg2@procontacto.com.mx`, mydomain `pr1773313732746`) el 2026-10-05, creando y borrando registros de prueba. Los **Ids** de abajo son de `cg2`: en otra org se re-resuelven **por nombre** (Fase 2), nunca se copian.

Convenciones: **T** = obligatorio técnico (el insert falla sin él). **N** = obligatorio de negocio (la demo se ve mal sin él).

---

## Configuración CG a resolver por nombre (Fase 2)

| Qué | Cómo resolverlo | Valor en cg2 |
|---|---|---|
| Sales Org | `cgcloud__Sales_Organization__c` por `Name` | `0001` (Id `aBMHs000000Y59yOAC`). Las 0002/0003 son Canadá: no usarlas |
| Account Template | `cgcloud__Account_Template__c` por `Name` y `Sales_Org__c='0001'` | `Customer` `a8tHs000001xu4uIAA` (cadenas), `Wholesaler` `a8tHs000001xu4xIAA` (mayoristas), `Distributor` `a8tHs000001xu4sIAA` |
| Account RecordType | `DeveloperName='Customer'` (label "Cliente") | — |
| Product Template | `Name='Product'`, Sales Org 0001 | `aAsHs0000004RA2KAM` (da la Sales Org al producto) |
| Promotion RecordType | `DeveloperName='SellablePromotion'` | `012Hs000001xMHJIA2`. **No** usar `Promotion`: falla con "No tiene el permiso requerido para utilizar esta función" |
| Promotion Templates | por `Name` | Selectable Promotion `aB7Hs000000K1JuKAK` · New Item Introduction `aB7Hs000000K1JxKAK` · Consumer Promotion `aB7Hs000000K1JqKAK` · Customer Promotion (Adv.) `aB7Hs000000K1JwKAK` · Campaign Promotion `aB7Hs000000K1JrKAK`. Las "(Set)" y Special Order anclan a un Customer Set, no a una cuenta: no usarlas |
| Tactic Templates | por `Name` | Display `aBkHs000000oqzIKAQ` (Selectable y NII) · Build Promo `aBkHs000000oqzJKAQ` (Consumer, Customer Adv., Campaign) |
| Tactic RecordType | `DeveloperName='DisplayPerAbs'` | `012Hs000001xMIcIAM` |
| Visit RecordType | `DeveloperName='Editable'` | `012Hs000001xMHNIA2` (las existentes están en `Read_Only`, no usar para crear) |
| Visit Template | `cgcloud__Visit_Template__c` activo, Sales Org 0001 | `Grocery / Sales` `aCEHs000000YCe4OAG` (vendedor) · `On Premise / Sales` · `Delivery Visit`. Evitar "Alimentos / Merchandising" si el rubro no es alimentos |
| Job Definition Templates | `cgcloud__Job_Definition_Template__c` por `cgcloud__Description_Language_1__c` | `Precio` (53002) `aA7Hs00000091MaKAI` · `Frentes (de producto)` (53001) `aA7Hs00000091MbKAI` |
| Sales Folder Template | por `Name` | Customer Sales Folder `aBJHs000000YPb0OAG` · Regional `aBJHs000000YPb1OAG` · National `aBJHs000000YPb2OAG` |
| Pricebook | `Pricebook2 WHERE IsStandard=true` | Standard Price Book |
| Usuario visitante | `User` por Username del usuario conectado | `flavio.coulleri.cg2@procontacto.com.mx` |

---

## Catálogo

### Product2 — nivel Package (SKU vendible, pedidos y visitas)
| Campo | T/N | Nota |
|---|---|---|
| `Name` | T | Nombre real del SKU, tal como figura en el sitio de la marca |
| `IsActive` | N | `true` |
| `RecordTypeId` | N | RT `Product` |
| `Family` | N | `Product` |
| `cgcloud__Product_Level__c` | N | `Package` |
| `cgcloud__State__c` | N | `4` (Activo). Sin esto no se puede agregar en la app offline |
| `cgcloud__Product_Template__c` | N | Template `Product`. **La Sales Org (`cgcloud__Sales_Org__c`) sale del template: el campo no es editable** |
| `cgcloud__Description_1_Language_1__c` | **T** | Obligatorio si el producto se usa en CG ("La Descripción del producto no puede estar vacía…") |
| `cgcloud__Short_Description_Language_1__c` | N | = Name |
| `cgcloud__Consumer_Goods_Product_Code__c` | N | Código tipo `MARCA-001` |
| `cgcloud__GTIN__c` | N | 13 dígitos; la app offline escanea contra este campo |
| `cgcloud__Field_Valid_From__c`/`Thru__c`, `cgcloud__KAM_Valid_From__c`/`Thru__c` | N | `2000-01-01` / `2099-12-31` |
| `cgcloud__Category__c` | — | Texto libre. Poner el rubro real (p. ej. "Limpieza"); nunca dejar "Snacks" heredado |

### cgcloud__Unit_of_Measure__c — 3 por cada Package (como Gira Mop en cg2)
| `cgcloud__Unit_Type__c` | `Order_Ability__c` | `Is_Order_Unit__c` | `Is_Consumer_Unit__c` | `Pieces_per_Smallest_Unit__c` | `Sort__c` |
|---|---|---|---|---|---|
| ConsumerUnit | false | false | true | 1 | 1 |
| SalesUnit | **true** | true | false | piezas por caja (p. ej. 6) | 2 |
| Layer | false | false | false | p. ej. 144 | 3 |
`cgcloud__Product__c` = el Package. Sin una UoM con `Order_Ability__c = true` el producto no se puede pedir.

### PricebookEntry
Standard Price Book, `UnitPrice` en USD (Fase 2.5), `IsActive = true`. Si el org tiene "Global Price Book*", crear también ahí con el mismo precio.

### Criterios 1–6 del producto (jerarquía)
`cgcloud__Criterion_N_Product__c` son lookups a Product2; los campos `..._Product_Code__c` / `..._Product_Description__c` son fórmulas (salen del `cgcloud__Consumer_Goods_Product_Code__c` y la descripción del nodo). Hay una regla que fija el nivel de cada criterio: **1 Category, 2 SubCategory, 3 Brand, 4 Flavor ("Toque"), 5 Package, 6 Product**. Los nodos se crean como Product2 con template, State 4 y código CG único (12 dígitos, p. ej. prefijo de país 78… para Chile), cada nodo con los criterios de sus ancestros, y se enlazan con `cgcloud__Product_Hierarchy__c` (Parent, Child, `Structure_Type__c = Sales`, 2000-01-01/2099-12-31). Las "Línea … <Marca>" de la Selectable son nivel Product y NO sirven como criterio 4. Hecho a mano en Tucapel (2026-10-08); todavía no está en cg_build.py.

### Product2 — nivel Product (línea de producto, para tácticas de promociones Selectable)
Mismos campos que el Package, salvo `cgcloud__Product_Level__c = 'Product'` y sin UoM ni GTIN. Nombre tipo `Línea <familia> <Marca>` (p. ej. "Línea Gira Mop Reynera"). Hace falta por la validation rule `product_level_should_be_product` (ver TPM).

---

## Cuenta ancla (cadena retail) y tienda

### Account
| Campo | T/N | Nota |
|---|---|---|
| `Name` | T | Cadena + tienda: "Walmart Supercenter Mixcoac" |
| `RecordTypeId` | N | RT `Customer` |
| `cgcloud__Account_Template__c` | N | `Customer` (cadena) o `Wholesaler` (mayorista) |
| `Type`, `Industry` | N | `Enterprise` / `Retail` |
| `AccountNumber` | N | Prefijo de la cadena (`WMT-MIXC-0472`). Nunca el de otra cadena |
| `Website`, `Description`, `BillingStreet/City/State/Country` | N | De la cadena real y su formato (no copiar la descripción de otra cadena) |

### cgcloud__Account_Extension__c
Después del insert, comprobar si se creó sola (`SELECT Id FROM cgcloud__Account_Extension__c WHERE cgcloud__Account__c=...`). Si no existe, crearla:
`cgcloud__Account__c` (T), `cgcloud__Sales_Organization__c` = Id de la Sales Org 0001, `cgcloud__Company_Type__c` = `Retailer` (o `Wholesaler`), y `cgcloud__Customer_Role_Valid_From/Thru__c`, `cgcloud__Promotion_Valid_From/Thru__c`, `cgcloud__Store_Role_Valid_From/Thru__c`, `cgcloud__Order_Role_Valid_From/Thru__c` = `2000-01-01` / `2099-12-31`.

### cgcloud__Account_Manager__c (sin esto la cuenta NO aparece en la app offline)
Uno por usuario que tiene que ver la cuenta en CG Offline (equipo de la demo + Mario, Lisa Xin, Tour Driver, J. Durbin): `cgcloud__Account__c`, `cgcloud__User__c`, `cgcloud__Management_Type__c = Sales`, `cgcloud__Valid_From/Thru__c` = `2000-01-01`/`2099-12-31`, `cgcloud__Active__c = true`, `cgcloud__Main__c` = true para el responsable principal y `cgcloud__Org_Unit__c` = el que ya usa ese usuario (en cg2, SouthEast `aAWHs0000004lXWOAY`). Además: `cgcloud__Account_Extension__c.cgcloud__State__c = '010'` (activo; todas las cuentas visibles lo tienen) y un `cgcloud__Account_Org_Unit__c` (cuenta + Org Unit SouthEast, Active, 2000-01-01/2099-12-31). Y lo que más pesa: **`AccountTeamMember`** por usuario (rol `AccountManager`, Account Edit), `cgcloud__Flatten_Account_Hierarchy__c` (Level_01 = la cuenta, Node_Level 1, Result_Level `Store`), `cgcloud__Account_Visit_Setting__c` (Sales, lunes, Visit Template) y `cgcloud__Product_Assortment_Store__c` (tienda + Assortment). Todas las cuentas visibles en la app (Zorro, Popuseria, Kroger…) los tienen. **Ojo, en cg2 hay DOS usuarios activos "Mario"**: el de la app es `crep@procontacto.com.mx` (`005Hs00000ILnVYIA1`, CGCloud_User_Profile); el otro (`alanreed...`, admin) no usa la app. Resolver usuarios siempre por Username o priorizando el perfil CGCloud, nunca solo por Name. Después el usuario tiene que sincronizar la app. Descubierto en la demo Tucapel (2026-10-08).

### RetailStore
`Name` (T) = mismo nombre que la Account, `AccountId` (T). Es el `PlaceId` de las visitas. Una por cuenta.

---

## Sales (mismo estilo que pc-crm-salesforce-demo-sales)

| Objeto | Cant. | Notas |
|---|---|---|
| Contact | 3 | Comprador de categoría, gerente de tienda, cuentas por pagar. Email con el dominio real de la cadena |
| Lead | 1 | Un **prospecto** (p. ej. un mayorista o una cadena regional que todavía no es cliente), nunca la misma cadena ya creada como Account |
| Opportunity | 3 | Todas sobre la marca del prospecto. 1 con `OpportunityLineItem` de Packages (setear `Pricebook2Id` antes de las líneas) |
| SalesAgreement | 1 | `Name`, `AccountId`, `StartDate`, `ScheduleCount` (T). Productos = Packages |
| Contract | 1 | "Contrato Acuerdo Comercial - <cuenta>" |
| Order | 1 | Insertar en `Draft`, cargar `OrderItem`, recién ahí activar |
| Quote | 1 | Sobre la Opportunity con líneas; `QuoteLineItem` espejo |
| Event / Task | 3 / 3 | Asuntos con el nombre de la cuenta y el rubro real (nunca "Alimentos" si es limpieza) |

---

## TPM

### cgcloud__Promotion__c — 5, una por mecánica
| Campo | T/N | Nota |
|---|---|---|
| `RecordTypeId` | T | `SellablePromotion` |
| `cgcloud__Promotion_Template__c` | T | No se puede cambiar después (`Prevent_Promotion_Template_Change`) |
| `cgcloud__Anchor_Account__c` | N | La cuenta ancla |
| `cgcloud__Slogan_Language_1__c` | N | Lema de la marca (`cgcloud__Slogan__c` es fórmula de este) |
| `cgcloud__Date_From__c` / `Thru__c` | N | Fechas actuales/futuras, nunca 2020 |
| `cgcloud__Placement_Date_From__c`/`Thru__c` y `cgcloud__Delivery_Date_From__c`/`Thru__c` | **T** | **Dentro** del rango Date From/Thru (reglas `TpmPromotion_InStore_InTimeframe` y `TpmPromotion_Shipment_InTimeframe`). Lo más simple: iguales a Date From/Thru |
| `cgcloud__Commit_Date__c` | — | Si se carga: no antes de 4 semanas previas a Date From y no después de Date Thru |
| `cgcloud__Phase__c` | N | `Planning` (verificado). Pasar a `Committed` es opcional y puede disparar el procesamiento TPM |

Mecánicas sugeridas (adaptar lemas a la marca y al calendario del país: Buen Fin en MX, CyberDay en CL, Hot Sale en AR/MX):
| Template | Táctica | Productos de táctica | Ejemplo |
|---|---|---|---|
| Selectable Promotion | Display | **Nivel Product** (líneas) | "Surtido Básico <Marca>", vigencia larga |
| New Item Introduction | Display | Package | "Lanzamiento <producto nuevo>" |
| Consumer Promotion | Build Promo | Package | "<Producto> Precio Especial", vigente hoy |
| Customer Promotion (Adv.) | Build Promo | Package | "Temporada <X> <Marca>" para la cadena |
| Campaign Promotion | Build Promo | Package | Fecha comercial del país |

### cgcloud__Tactic__c — 1 por promoción
`cgcloud__Promotion__c` (T), `RecordTypeId` = `DisplayPerAbs`, `cgcloud__Tactic_Template__c`, `cgcloud__Date_From__c`/`Thru__c` = las de la promoción, `cgcloud__Compensation_Model__c = LumpSum`, `cgcloud__Payment_Method__c = Deduction`, `cgcloud__Amount__c` opcional.

### cgcloud__Tactic_Product__c
`cgcloud__Tactic__c` (T, no editable después), `cgcloud__Product__c`. Validation rules activas:
- `product_level_should_be_product`: si el template de la promoción es Selectable, el producto tiene que ser de nivel **Product**.
- `Sales_Org_Mismatch`: la Sales Org del producto (del Product Template) tiene que coincidir con la del Tactic Template (0001). Un producto sin Product Template falla acá.
- Sin repetir el mismo producto dentro de la misma táctica.

### cgcloud__Promotion_Store__c
`cgcloud__Promotion__c` y `cgcloud__Store__c` (T). **`Store__c` apunta a Account**, no a RetailStore: usar la cuenta ancla y, si se crearon, otras tiendas de la cadena. Nunca dejar tiendas de otra demo (Kroger, etc.).

---

## Sales Folder

| Objeto | Campos | Nota |
|---|---|---|
| `cgcloud__Sales_Folder__c` | `Name`, `cgcloud__Description_Language_1__c` (= Name), `cgcloud__Account__c`, `cgcloud__Sales_Folder_Template__c` (Customer Sales Folder), `cgcloud__Sales_Org__c = '0001'`, `cgcloud__Active__c = true`, `cgcloud__Valid_From__c`/`Thru__c` | `cgcloud__Description__c` es fórmula/no editable: mandarlo hace fallar todo el registro |
| `cgcloud__Sell_Sheet__c` | `Name`, `cgcloud__Description_Language_1__c` (= Name), `cgcloud__Note__c` (ubicación en tienda), `cgcloud__Sales_Org__c = '0001'`, `cgcloud__Active__c = true` | 3 sell sheets con argumentos reales del sitio de la marca. No tiene fechas de validez |
| `cgcloud__Sales_Folder_Sell_Sheet__c` | `cgcloud__Sales_Folder__c`, `cgcloud__Sell_Sheet__c` (T), `cgcloud__Sort__c` | Orden 1..n |
| `cgcloud__Promotion_Sales_Folder__c` | `cgcloud__Promotion__c`, `cgcloud__Sales_Folder__c` (T) | Vincular la Selectable |
| Archivos | `CgUploadFile` | 1–2 imágenes de la marca por sell sheet y 4–6 en la Selectable. Bajarlas del sitio de la marca |

---

## Ejecución (visitas)

### Visit
| Campo | T/N | Nota |
|---|---|---|
| `PlaceId` | T | RetailStore de la cuenta (no acepta Account) |
| `PlannedVisitStartTime` | T | — |
| `PlannedVisitEndTime` | N | +1 h |
| `AccountId` | N | La cuenta |
| `RecordTypeId` | N | `Editable` |
| `cgcloud__Visit_Template__c` | N | Ver tabla de configuración |
| `Status` | N | `Completed` (con `ActualVisitStartTime`/`ActualVisitEndTime` en el pasado) o `Planned` (futuro, sin Actual*) |
| `cgcloud__Subject__c` | **N** | **Es el título que muestra la página** ("<Cuenta> \| <calle> (<formato>) <Rubro> / Ventas"). `Visit` no tiene `Subject` estándar. Si se mueve una visita de cuenta, este campo NO se actualiza solo |
| `cgcloud__Responsible__c`, `cgcloud__Accountable__c` | N | Usuario visitante |

### cgcloud__Visit_Job__c — 2 por visita
`cgcloud__Visit__c` (T), `cgcloud__Job_Definition_Template__c` (Precio / Frentes), `cgcloud__Product__c` = Package de la marca, y en las completadas `cgcloud__Value__c` (precio en góndola o cantidad de frentes) + `cgcloud__Done__c = true`.

### Campos de una visita completada (para que la ficha no quede vacía)
Además de lo de la tabla: `cgcloud__Completed_Date__c` (fecha), `cgcloud__Creation_Date_and_Time__c`, `cgcloud__Duration_Effective__c` (minutos reales), `cgcloud__Week__c` (semana ISO), `cgcloud__Geolocation__Latitude__s/Longitude__s` y `cgcloud__Start_Geolocation__*` (coordenadas de la tienda), `cgcloud__Location_Status__c = Ok`, índices `cgcloud__Distribution_Rate_All__c` / `_Focus__c`, `cgcloud__OOS_Rate_All__c` / `_Focus__c`, `cgcloud__PSQ_Rate__c`, `cgcloud__OOS_Issues__c`, y los textos `Shelf_Inspection__c` y `cgcloud__Note__c`. `Reason_Code` y `Tour` quedan vacíos a propósito (solo para visitas no realizadas / con recorrido). El "Last Visit" de la cuenta son fechas (`Account.RCG_Last_Visit__c` y `cgcloud__Account_Extension__c.cgcloud__Last_Visit_Date__c`), no un lookup a la visita.

### Fotos de góndola
Si no hay fotos reales, `scripts/gondola_compose.py` arma composiciones con las imágenes oficiales de los productos (ya cargadas en la org como archivos de la promoción Selectable y las hojas de venta): góndola de pasillo, cabecera con el precio especial vigente y bloque de culinarios. Son composiciones, no fotos reales: decirlo siempre al usuario, y si pasa fotos reales, usar esas. Se suben a la visita completada de la tienda ancla con `Org.upload`.
Solo si el usuario pasa una foto real de góndola con productos de la marca (`CgUploadFile` sobre la visita). No subir fotos de góndolas de otros rubros: el agente de Agentforce las analiza en la demo.

---

## Forecast: reportes y dashboard por demo (aprendido en Tucapel, 2026-10-14)
Los reportes de pronóstico van sobre `AdvAccountForecastFact`, que es **compartido por todas las demos**: un report type sin filtro mezcla los sets (el dashboard de Reynera sumó Líder/Jumbo de Tucapel). Por demo:
1. Report type propio (`Pronostico_<Marca>`, base `AdvAccountForecastFact`) con la columna `AdvAcctForecastSetPartner.Name` (va ANTES de `<masterLabel>` en la sección).
2. Carpetas de reportes y dashboards propias (`POST /folders`, type report/dashboard).
3. Reportes clonados de los de Reynera con filtro `AdvAccountForecastFact.AdvAcctForecastSetPartner.Name__lookup startsWith 'Pronóstico <Marca>'`.
4. Dashboard: `POST /analytics/dashboards?cloneId=01ZHs000002H1siMAC` y PATCH de `components[].reportId`.
Historias de la demo (como Reynera): una cuenta con **ajuste por catalogación** (altas con uplift desde el mes actual, baja con forecast 0 → brecha) y una con **crédito bloqueado** (mes anterior sin pedidos, mes actual con forecast 0).

### Forecast avanzado: mediciones y dimensión Producto (aprendido 2026-10-15)
La vista "Previsión avanzada" del partner depende del **set**, no del partner: sin `AdvAcctForecastDimension` (Producto, `ProductId`, source `0oZHs000000CdAcMAK` en cg2) y sin `AdvAcctForecastMeasureDef` se ve plana ("Cantidad pronosticada" / "Ingresos pronosticados", sin columna Producto). Las 8 medidas del estilo Reynera: Efecto promoción (`Uplift_Promocion__c`, AVERAGE), Objetivo (`Objetivo__c`), Pronóstico sell-in (`ForecastedQuantity`, tracked), Pronóstico sell-out (`Sell_Out_Pronostico__c`, tracked), Pronóstico venta (`ForecastedRevenue`, tracked), Sell-in real (`OrderQuantity`), Sell-out real (`Sell_Out_Real__c`), Venta real (`OrderRevenue`); todas `ComputationMethod=CUSTOM`. `cg_build.py` las copia del set de referencia al crearlo. Para duplicar un caso de forecast a otra cuenta, copiar los facts de un partner de la **misma demo** (los productos RYN-* de Reynera no sirven en otra marca) y cambiar `AccountId`/`Name`. Los facts van por composite REST (el Bulk API 2.0 falla en este objeto).

### Forecast avanzado: periodo de ajuste
Sin un `AdvAcctForecastAdjPeriod` por set y perfil, el forecast avanzado no deja editar medidas ("el periodo de ajuste no está abierto"). Crear uno por perfil (Administrador del sistema y CGCloud_User_Profile): `AdvAccountForecastSetId`, `ProfileId`, `AdjustmentDayCount = 31`, `StartDay = 1`, `Frequency = Month` (ventana abierta todo el mes, igual que Reynera). Lo hace `cg_build.py` al crear el set.

---

## Extras de la cuenta ancla (ficha 360 en la app) — aprendido en Tucapel, 2026-10-14
Los crea `cg_build.py` (paso `extras`, o `--extras-only` sobre una demo ya creada).
- **Asset** (RT `Asset_Custom`): `Name` (T), `AccountId`, `ContactId`, `SerialNumber`, `Status` (picklist de cg2: Installed, Purchased, Registered…; **no** existe "Active"), `InstallDate`, `PurchaseDate`, `Price`. Exhibidores o equipos de la marca en la tienda.
- **PDV `cgcloud__POS__c`**: `cgcloud__Account__c` (T), `cgcloud__Description_Language_1__c` (el título), `cgcloud__POS_Template__c` (existentes: Snacks Shelf, Soda Shelf, Sales Counter, Premium Beverages…; se resuelve por Name), vigencia. `Name` es autonumérico.
- **Case** (RT `SDO_Service_Case`): `BusinessHoursId` es obligatorio (usar el `IsDefault`). Status: New / Working / Escalated / Waiting on Customer / Reply Received / Closed. **Gotcha:** si el caso se guarda sin `AssetId`, una automatización de cg2 le pone el activo "Starter Kit" de Omega, Inc. (otra demo) y no se puede limpiar con un update: siempre asignar un activo propio. No se crean Entitlements.
- **Pedidos CG `cgcloud__Order__c`** ("Pedidos (Cliente)", `cgcloud__Order_Account__c`): copiar el patrón de Zorro: `Order_Template` = Direct, `Calculation_Schema` = `1003`, `Document_Type` = OrderEntry, `Calculation_Status` 0-4, `Phase` Initial / Released, `Payment` Debit, fechas de pedido / precio / entrega, `Accountable` y `Responsible` = usuario de la app, `Visit` = visita completada de la cuenta, totales (`Value`, `Total_Value`, `Gross_Total_Value` con IVA; solo existe `Merchandise_Value_Receipt`, no `Merchandise_Value`). `Release_Platform` y `Workflow` **no son escribibles** (los copia la plantilla). Líneas `cgcloud__Order_Item__c`: `Product`, `Quantity`, `UoM = SalesUnit` (cajas), `Base_Price` (por caja), `Value`, `Order_Item_Template = Standard`, `Listed = true`.
- **Encuestas**: `SurveyInvitation` pide `Name`, `SurveyId`, las tres opciones booleanas y, para un participante, `CommunityId` (un sitio de Experience Cloud activo, p. ej. "SDO - Consumer"); `Case__c` es un lookup custom. `SurveySubject` (`ParentId` = invitación, `SubjectId` = cuenta o caso) la vincula a la ficha. **`SurveyResponse` y `SurveyQuestionResponse` no son creables ni editables por API.** Para tener respuestas: poner `OptionsAllowGuestUserResponse = true`, abrir `InvitationLink` y responder en el navegador (estrellas: clic en la etiqueta "N estrella", a veces hay que repetirlo; NPS: botón 0-10; luego "Finalizar"; la encuesta de casos tiene una página de bienvenida con "Siguiente"). Verificar con `SELECT ... FROM SurveyResponse`. Estas respuestas no quedan en el manifiesto; se borran con la invitación.
- **Usuarios**: `cg2` tiene dos usuarios activos "Mario"; el de la app es `crep@procontacto.com.mx`. El script usa `APP_VIEWERS` por Username.

---

## Aislar la demo de las otras (aprendido en Tucapel, 2026-10-15) — NO usar cuentas de otras demos como modelo
- **Plantilla de visita propia.** Nunca usar `Grocery / Sales` para una demo nueva: tiene ~15 listas de tareas (`cgcloud__Job_Definition_List__c`) activas **sin restricción de cuentas** que aplican a todas las visitas con esa plantilla y meten en "Capturar encuesta" / Establecimiento los productos de otras demos (p. ej. "*NTO Stores Specials Drinks" trae los 7 productos de Reynera). Crear `cgcloud__Visit_Template__c` propia (copia de campos de Grocery / Sales, sin `Description__c`), y una `Job_Definition_List` propia: `Active`, `Activity_Score__c > 0` si `Consider_Score = Yes`, `Job_Definition_List_Template` = "*Standard (Customer, Products)", `Visit_Template` = la propia, `Promotion` = la Selectable de la demo; hijos `Job_DL_Job_Definition_Template` (Precio, Frentes), `Job_Definition_List_Product` (los SKU de la marca) y `Job_Definition_List_Account` (las tiendas de la demo). `Standard_Jobs__c` no es escribible. Apuntar `Account_Visit_Setting` y las visitas a esa plantilla.
- **"Crear pedido" en blanco en la app (Kativa, 2026-10-20).** No es la plantilla de visita: `Tucapel / Ventas` funciona sin referencias de tour. Se comparó Líder Híper Vespucio contra la cuenta nueva y faltaba: en `Account_Extension` `Order_Role_Orderer_Type = Direct`, `Customer_Role_Price_Type = factory`, `Delivery_Role_Valid_From/Thru` y `Payer_Role_Valid_From/Thru` (2000-01-01 / 2099-12-31), `Date_Closure = 2099-12-31` y `Class_Of_Trade = SM`; en el producto `Product_Type = Commodity` y `Delivery_Valid_From/Thru`; en las UoM `Is_Price_Unit` (consumo) y `Pieces_per_parent_unit` (consumo = piezas por caja, venta 24, capa 1); y `StoreAssortment.EndDate = 2099-12-31`. `cg_build.py` lo hace desde 1.8.2; para demos viejas, `--order-ready-only`.
- **Sin Org Unit compartida.** Las carpetas de ventas (`Sales_Folder.Org_Unit`) de otras demos le llegan a toda cuenta que esté en esa unidad (`Account_Org_Unit`): no asignar la unidad organizativa de otras demos a las cuentas de la demo.
- **SKU en la lista de la orden.** Lo que terminó funcionando en la app: SKU `Package` con `Product_Type__c = Commodity` y `Delivery_Valid_From/Thru` = 2000-01-01 / 2099-12-31 (más StoreAssortment sin fecha de fin y UoM con precio, ver abajo). Cambiar el SKU a nivel Product NO arregló la lista. Solo las promociones Selectable exigen productos nivel Product en sus tácticas (regla `product_level_should_be_product`).
- **Promociones sin ancla** (`Anchor_Account__c` vacío, confirmadas y vigentes) de otras demos aplican a todas las cuentas: anclarlas a su propia cuenta.
- **Jerarquía:** la cuenta de mayor jerarquía es raíz (sin `ParentId`); la tienda hija lleva `ParentId`, una fila `Account_Trade_Org_Hierarchy` y su fila `Flatten` en nivel 2.

### Lista de productos vacía en la orden de la app (Tucapel, 2026-10-15)
Además de `Delivery_Valid_From/Thru` y el nivel del SKU: `StoreAssortment.EndDate = 2099-12-31` (sin fecha de fin el surtido de la tienda se filtra) y, en las UoM, `ConsumerUnit.Is_Price_Unit = true` más `Pieces_per_parent_unit` en las tres unidades (consumo = piezas por caja, venta = 24, capa = 1). Las promociones Selectable listan los SKU solo si están en nivel Product.

### Preguntas genéricas del Establecimiento
Las listas genéricas de la plantilla compartida (`*Impulsar ventas`, `*Tienda Perfecta`, `Evaluación estándar de promociones (enfocada en góndola)`) se copian como `Job_Definition_List` propias de la plantilla de visita de la demo, con sus `Job_DL_Job_Definition_Template` (se copia solo `¿La tienda cumple?` de la de promociones: el resto es de bebidas y galletas). Al insertar una JDL se agregan solas ~14 preguntas en inglés de la plantilla de lista: borrar las que no se pidieron. Las listas cuya plantilla no considera clientes no admiten `Job_Definition_List_Account` (aplican a toda la plantilla de visita, que es propia de la demo). La de promoción lleva la promoción Selectable de la demo y sus SKU.

### Órdenes Direct vs Standard (Tucapel, 2026-10-15)
- **Direct** (`Customer_Selling_Assortment = false`, `Sales_Document_Assortment = false`): usa solo el surtido de autorización (plantilla de surtido "Listing") de la cuenta.
- **Standard** (`Customer_Selling_Assortment = true`, `Sales_Document_Assortment = true`): además exige un surtido de venta del cliente (plantilla "Customer Selling Assortment") asignado a la cuenta por `StoreAssortment`, con productos con `Account_Product_Number`, `Active`, `Distribution`, `Facings`, `Price_Survey` y vigencia. En la org solo existía el de Kubsch, por eso ninguna otra cuenta veía productos en Standard. `cg_build.py` crea uno por cadena. Si hiciera falta un surtido de documento de ventas, hay que ligarlo a una plantilla de pedido **propia**: ligarlo a la Standard de la org restringiría las órdenes de todas las demos.

## Error "No se pudo encontrar el esquema de cálculo" al crear pedido
La determinación del esquema (cgcloud__CP_Calculation_Schema_Determination__c) cruza Sales Org + tipo de precio de la cuenta + tipo de precio del pedido. Si `Account_Extension.cgcloud__Customer_Role_Price_Type__c` está vacío, la app no encuentra esquema. Las cuentas nuevas deben llevar `factory` (cg_build.py lo setea).

**Automatizado en cg_build.py (v1.3.0):** paso `plantilla de visita propia` (copia `Grocery / Sales` como `<Marca> / Ventas` + listas genéricas + lista de promoción, borrando las preguntas que se agregan solas), paso `listas de visita` (promoción Selectable, SKU y tiendas) y `Account_Org_Unit` solo si `team.share_org_unit = true`.
