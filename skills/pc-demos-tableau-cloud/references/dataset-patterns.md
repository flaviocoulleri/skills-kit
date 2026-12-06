# Datasets de demo estilo ERP

El RFP típico de analítica pide los mismos módulos, sea cual sea el ERP (Dynamics BC, SAP B1,
Softland, Defontana, Odoo): Finanzas (estado de resultados vs. presupuesto por centro de costo),
Balance, Ventas, Tesorería (cuentas por cobrar y por pagar, vencimientos), Flujo de caja (histórico y
proyectado) e Inventario. `references/ejemplo-oxxean/gen_data.py` implementa los seis y sirve como
plantilla.

## Tablas y columnas mínimas

| Tabla | Grano | Columnas clave |
|---|---|---|
| Ventas | Línea de factura | N° Factura, Fecha, Unidad de negocio/sucursal, Cliente, Segmento, Línea de producto o servicio, Cuenta, Centro de Costo, Cantidad, Precio, Monto Neto, IVA, Vendedor, Año, Venta MM$ |
| Finanzas | Mes × unidad × CeCo × cuenta | Fecha, Cuenta, Nombre Cuenta, Grupo EERR (con prefijo de orden), Orden Grupo, Monto Real, Monto Presupuesto, Año, Mes Cerrado, Real MM$, Ppto MM$ |
| Balance | Mes × partida | Fecha, Sección, Clase, Partida, Saldo, Saldo MM$, Último Mes |
| Tesorería | Documento | Tipo (Por cobrar/Por pagar), Contraparte, Fecha Emisión, Fecha Vencimiento, Fecha Pago, Monto, Saldo Pendiente, Estado, Tramo Aging, Días Vencido, Días de Pago |
| Flujo de caja | Mes × concepto | Fecha, Tipo (Real/Proyectado), Actividad, Concepto, Monto, Período (texto), Ventana |
| Inventario | Mes × ítem × bodega | Código Ítem, Categoría, Descripción, Stock, Stock Mínimo, Consumo Mes, Valor Stock, Cobertura Días, Alerta, Último Mes |

## Coherencia (que no se note que es sintético)

- **Ingresos:** los ingresos del mayor salen de sumar las facturas de Ventas (misma métrica en todos
  lados, que es justo lo que vende la "capa semántica").
- **Cuentas por cobrar:** salen de las facturas, con plazo y comportamiento de pago por cliente.
  Las cuentas por pagar salen de las cuentas de costo con proveedores asignados.
- **Flujo de caja:** la cobranza real es la suma de pagos de cuentas por cobrar del mes. La proyección
  usa las cuentas abiertas por fecha de vencimiento más el presupuesto.
- **Balance:** cuadrado (activos = pasivos + patrimonio, con resultados acumulados como cierre).
- **Caja:** nunca negativa. Ajustá la caja inicial, los dividendos y el capex hasta que el saldo quede
  en un rango creíble (por ejemplo, 1 a 3 meses de egresos).
- **Corte:** fin del último mes cerrado antes de hoy. El presupuesto cubre el año completo y la
  proyección llega a unos 6 meses.
- **Moneda:** la del país del cliente (CLP en Chile, MXN, COP, ARS…), con magnitudes reales para su
  tamaño. Sacá el orden de ingresos de su web o de prensa, y mostrá en MM (millones).

## Historias para la demo (2 a 4 por dataset)

Un dashboard sin anomalías no se puede contar. Meté desvíos intencionales y anotalos para el guion:
- Una línea de negocio bajo presupuesto en el año actual (estacionalidad que falló).
- Un sobrecosto puntual de algunos meses (mantención, alza de insumo).
- Un crecimiento por contrato nuevo desde un mes concreto.
- Un cliente moroso con deuda de más de 90 días.
- Un quiebre de stock de un ítem crítico en una sucursal.
- Una caída de caja por dividendos o capex grande.

## Ortografía (se ve en pantalla)

Escribí los nombres sin tilde en el generador si te resulta cómodo, pero pasalos por un diccionario
de corrección con `\b` antes de exportar (ver `ACENTOS` en el ejemplo). En pandas 3 las columnas de
texto son `str`, no `object`: chequeá con `is_string_dtype` además de `is_object_dtype`.

## Nombres de terceros

Usá clientes y proveedores ficticios pero verosímiles para el rubro (por ejemplo, "Salmones del
Reloncaví S.A."). No uses marcas reales de terceros como contrapartes.
