---
name: pc-preventa-b2bcommerce-checkout-builder
description: Configura el checkout de una demo B2B Commerce LWR para un país distinto de EE.UU. y para el modelo B2B real — país de despacho soportado, tarifas de despacho, retiro en sucursal/bodega (una opción por sucursal, con dirección y horario), línea de crédito / cuenta corriente en la Account (campos, sincronización al comprar, componente que muestra el disponible) como medio de pago vía Orden de compra, fila de medios de pago (bancos/pasarelas) y ocultar la tarjeta si no hay pasarela. Activar con "que se pueda pagar con crédito", "ponele 1M de línea a la cuenta", "retiro en tienda / elegir bodega", "Country Code isn't supported", "No Shipping Rates are configured", "No Payment Integration specified", o como fase 6 del orquestador.
---

> **En esta PC (Windows):** el kit está en `C:/Users/Flavio/Documents/commerce-b2b-demo-kit`. Las rutas `scripts/`, `plantillas/`, `docs/`, `ejemplos/`, `errores/` y `.env` son relativas a esa carpeta. Correr los comandos `bash` con Git Bash usando `python -X utf8` (no `python3`); los `.sh` se corren como `bash scripts/...`. `<KIT>` = esa carpeta. En lugar de `/tmp`, usar la carpeta temporal de la sesión.

# Checkout B2B (fase 6)

Plantillas: `plantillas/credit-line/` (SFDX desplegable), `plantillas/checkout/` (snippet de vista,
HTML de medios de pago, CSV de sucursales). Ejemplo real: `ejemplos/estec/checkout-credito/`.

## 1. País de despacho (bloqueante)
- **Commerce → Store → Administration → General Settings → Localization → "Supported Ship To Countries"**:
  agregar el país (solo UI; no está en `WebStore` ni `WebStoreConfig` por API).
- Después `WebStore.Country = <ISO2>` por API (antes falla con "Add it to your supported ship to countries").
- Sin esto: "Country Code isn't supported" en el checkout y el paso de despacho no calcula métodos.

## 2. Despacho y retiro en sucursal
```bash
python -X utf8 -E -P scripts/checkout/create_pickup_methods.py work/sucursales.csv --country CL --dry-run
python -X utf8 -E -P scripts/checkout/create_pickup_methods.py work/sucursales.csv --country CL
```
- Direcciones reales: página "sucursales/contacto" de la web del cliente. Sin inventar direcciones.
- Cada sucursal = `StandardShippingRate` (precio 0) → `ShippingCarrierMethod` autocreado →
  `OrderDeliveryMethod`. Más un "Despacho a domicilio" con tarifa. Opcional: `Location` (Warehouse) +
  `Address` por bodega y lookup `Sucursal_Asignada__c` en Account.
- El orden en el checkout lo decide la plataforma.

## 3. Línea de crédito (cuenta corriente)
- Deploy de `plantillas/credit-line` (campos Account: `Linea_Credito__c`, `Credito_Utilizado__c`,
  `Credito_Disponible__c` fórmula, `Credito_Excedido__c`, `Condicion_Pago__c`,
  `Ultima_Sincronizacion_ERP__c`, `Sucursal_Asignada__c`; Order: `Credito_Aplicado__c`,
  `Excede_Linea_Credito__c`; trigger + handler; LWC `b2bCreditLine`; controller `with sharing`;
  permission sets comprador/admin):
  ```bash
  cd plantillas/credit-line && sf project deploy start -o $SF_ORG -d force-app --test-level RunSpecifiedTests --tests B2BCreditLineTest
  ```
  En producción la cobertura del trigger/handler puede requerir un test adicional (orden activada con PO).
- Datos: línea (ej. 1.000.000), condición "Factura a 30 días", sincronización = ahora. Asignar
  `B2B_Credito_Comprador` al usuario comprador y `B2B_Credito_Admin` al admin (FLS).
- **Sincronización**: al activarse una orden con `PoNumber`, el handler suma el total al utilizado,
  marca la orden y actualiza "sincronizado con ERP". Si excede, marca pero no bloquea.
- **Vista de checkout** (bundle): aplicar `plantillas/checkout/checkout-credit-snippet.json`
  (insertar `c:b2bCreditLine` antes de `checkoutDualPayment`; relabel PO → "Línea de crédito (cuenta
  corriente)") y la fila de medios de pago (`medios-de-pago.html`). Deploy granular de la vista + publish.
  Si otro agente es dueño del bundle: entregar parche y que lo aplique él.

## 4. Pasarela de pago
Sin pasarela integrada, "Tarjeta de crédito" muestra "No Payment Integration specified for webStore".
Para la demo: ocultarla por CSS (incluido al final de `plantillas/css/styles.base.css`) y dejar solo
la línea de crédito. Si se integra Webpay/Getnet, quitar esa regla.

## 5. Verificar (logueado, sin contraseñas)
Login As desde la sesión admin del navegador (ver skill QA) → carro → "Ir a pagar":
- dirección del país OK, métodos de despacho listan todas las sucursales, seleccionar una y "Continuar"
  (re-chequear que quedó guardada: a veces vuelve a la default si se continúa muy rápido);
- widget de crédito con disponible/utilizado/total; opción línea de crédito pide N° de OC.
- **No confirmar el pedido sin OK del usuario** (crea orden real y descuenta cupo).

## Carros trabados
Pruebas por API que fallan dejan carros en `asyncOperationStatus=Processing` → cualquier checkout da
`CHECKOUT_CONFLICT`. Solución: cerrar ese carro y que el comprador arranque uno nuevo. No borrar
sesiones de checkout archivadas (no se des-archivan).

Errores típicos: E-40 a E-49.
