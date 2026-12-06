# -*- coding: utf-8 -*-
"""Config de la demo OXXEAN (terminales portuarios, Chile) en Tableau Next — org demos2026.

Ejemplo de referencia validado el 2026-10-08: 6 fuentes, 27 calcs, 47 vizzes (KPI, líneas, barras,
barras divergentes, donut, mapa de calor, dispersión, tablas resaltadas), 6 dashboards.
Para un cliente nuevo: copiar a ~/Documents/demos/<cliente>-tableau/tableau-next/tn_config.py y adaptar.
"""
import os
from tn_engine import Areas, NF, calc, continuous

ORG = 'demos2026'
PREFIX = 'OXX'                       # prefijo de objetos custom y de visualizaciones
CSV_DIR = os.path.expanduser('~/Documents/demos/oxxean-tableau/data')
WORKSPACE = {'name': 'OXXEAN', 'label': 'OXXEAN',
             'description': 'Demo OXXEAN - Gestión financiera y operativa de terminales portuarios'}
MODEL = {'apiName': 'OXXEAN_Gestion', 'label': 'OXXEAN Gestión',
         'description': 'Modelo semántico demo OXXEAN (terminales Puerto Montt y Puerto Chacabuco) - Finanzas, Ventas, '
                        'Tesorería, Flujo de Caja, Balance e Inventario. Montos en MM$ CLP.'}
BRAND = {'header': '#001324', 'primary': '#0b4f8a', 'canvas': '#eef1f5', 'subtitle': '#9fb3c8', 'heat_start': '#e8f0f8',
         'palette': ['#0b4f8a', '#14a3a8', '#f2a541', '#6cc3c7', '#e07b39', '#9fb3c8', '#001324', '#8b1e3f', '#9cc9a6', '#8a96a3']}
# Colores fijos por valor (clave = nombre API del campo usado como Color)
COLOR_MAP = {
    'Terminal': {'Puerto Montt': '#0b4f8a', 'Puerto Chacabuco': '#14a3a8'},
    'Tipo': {'Por cobrar': '#0b4f8a', 'Por pagar': '#e07b39', 'Real': '#0b4f8a', 'Proyectado': '#14a3a8'},
    'Tramo_Aging': {'1. Por vencer': '#9cc9a6', '2. 1-30 días': '#f2c14e', '3. 31-60 días': '#f08c3a',
                    '4. 61-90 días': '#d9534f', '5. +90 días': '#8b1e3f', 'Pagado': '#c9d3dd'},
    'Actividad': {'Operacional': '#0b4f8a', 'Inversión': '#e07b39', 'Financiamiento': '#8a96a3', 'Saldo': '#001324'},
    'Alerta': {'Bajo mínimo': '#d9534f', 'Cobertura < 45 días': '#f2a541', 'OK': '#9cc9a6'},
    'Clase': {'Activo corriente': '#6cc3c7', 'Activo no corriente': '#0b4f8a', 'Pasivo corriente': '#f2a541',
              'Pasivo no corriente': '#e07b39', 'Patrimonio': '#14a3a8'},
}

# object = API del objeto custom (sin __c); sdo = nombre del objeto en el modelo semántico
SOURCES = [
    {'object': 'OXX_Venta', 'csv': 'OXX_Ventas.csv', 'label': 'OXXEAN Venta', 'plural': 'OXXEAN Ventas', 'sdo': 'Ventas'},
    {'object': 'OXX_Finanza', 'csv': 'OXX_Finanzas.csv', 'label': 'OXXEAN Movimiento Finanzas', 'plural': 'OXXEAN Finanzas', 'sdo': 'Finanzas'},
    {'object': 'OXX_Balance', 'csv': 'OXX_Balance.csv', 'label': 'OXXEAN Saldo Balance', 'plural': 'OXXEAN Balance', 'sdo': 'Balance'},
    {'object': 'OXX_Tesoreria', 'csv': 'OXX_Tesoreria.csv', 'label': 'OXXEAN Documento Tesorería', 'plural': 'OXXEAN Tesorería',
     'sdo': 'Tesoreria', 'sdo_label': 'Tesorería'},
    {'object': 'OXX_FlujoCaja', 'csv': 'OXX_FlujoCaja.csv', 'label': 'OXXEAN Flujo de Caja', 'plural': 'OXXEAN Flujo de Caja',
     'sdo': 'Flujo_Caja', 'sdo_label': 'Flujo de Caja'},
    {'object': 'OXX_Inventario', 'csv': 'OXX_Inventario.csv', 'label': 'OXXEAN Inventario', 'plural': 'OXXEAN Inventario', 'sdo': 'Inventario'},
]
TYPE_OVERRIDES = {'Cuenta': 'Text', 'Año': 'Number0', 'Orden Grupo': 'Number0'}

# ---------------------------------------------------------------- medidas calculadas: (api, label, expresión, decimales)
V, F, B, T, C, I = '[Ventas]', '[Finanzas]', '[Balance]', '[Tesoreria]', '[Flujo_Caja]', '[Inventario]'
ING = f"SUM(IF {F}.[Orden_Grupo] = 1 THEN {F}.[Real_MM] END)"
INGP = f"SUM(IF {F}.[Orden_Grupo] = 1 THEN {F}.[Ppto_MM] END)"
EB = f"SUM(IF {F}.[Orden_Grupo] <= 3 THEN {F}.[Real_MM] END)"
EBP = f"SUM(IF {F}.[Orden_Grupo] <= 3 THEN {F}.[Ppto_MM] END)"
CXC = f"SUM(IF {T}.[Tipo] = 'Por cobrar' THEN {T}.[Saldo_MM] END)"
CALCS = [
    ('Facturas', 'Facturas', f"COUNTD({V}.[N_Factura])", 0),
    ('Clientes_activos', 'Clientes activos', f"COUNTD({V}.[Cliente])", 0),
    ('Ticket_promedio', 'Ticket promedio MM$', f"SUM({V}.[Venta_MM]) / COUNTD({V}.[N_Factura])", 2),
    ('Ingresos_Real', 'Ingresos Real', ING, 1),
    ('Ingresos_Ppto', 'Ingresos Ppto', INGP, 1),
    ('Var_Ingresos_Pct', 'Var Ingresos %', f"({ING} - {INGP}) / ABS({INGP})", 3),
    ('EBITDA_Real', 'EBITDA Real', EB, 1),
    ('Margen_EBITDA_Pct', 'Margen EBITDA %', f"{EB} / {ING}", 3),
    ('Var_EBITDA_Pct', 'Var EBITDA %', f"({EB} - {EBP}) / ABS({EBP})", 3),
    ('Resultado_Real', 'Resultado Real', f"SUM({F}.[Real_MM])", 1),
    ('Var_Resultado_Pct', 'Var Resultado %', f"(SUM({F}.[Real_MM]) - SUM({F}.[Ppto_MM])) / ABS(SUM({F}.[Ppto_MM]))", 3),
    ('Variacion_MM', 'Variación MM$', f"SUM({F}.[Real_MM]) - SUM({F}.[Ppto_MM])", 1),
    ('Activos_totales', 'Activos totales', f"SUM(IF {B}.[Seccion] = 'Activos' THEN {B}.[Saldo_MM] END)", 1),
    ('Liquidez_corriente', 'Liquidez corriente', f"SUM(IF {B}.[Clase] = 'Activo corriente' THEN {B}.[Saldo_MM] END) / SUM(IF {B}.[Clase] = 'Pasivo corriente' THEN {B}.[Saldo_MM] END)", 2),
    ('Deuda_financiera', 'Deuda financiera', f"SUM(IF CONTAINS({B}.[Partida], 'Préstamos') THEN {B}.[Saldo_MM] END)", 1),
    ('Deuda_Patrimonio', 'Deuda / Patrimonio', f"SUM(IF CONTAINS({B}.[Partida], 'Préstamos') THEN {B}.[Saldo_MM] END) / SUM(IF {B}.[Clase] = 'Patrimonio' THEN {B}.[Saldo_MM] END)", 2),
    ('CxC_abierta', 'CxC abierta MM$', CXC, 1),
    ('CxC_vencida', 'CxC vencida MM$', f"SUM(IF {T}.[Tipo] = 'Por cobrar' AND {T}.[Dias_Vencido] > 0 THEN {T}.[Saldo_MM] END)", 1),
    ('CxC_vencida_Pct', '% CxC vencida', f"SUM(IF {T}.[Tipo] = 'Por cobrar' AND {T}.[Dias_Vencido] > 0 THEN {T}.[Saldo_MM] END) / {CXC}", 3),
    ('CxP_abierta', 'CxP abierta MM$', f"SUM(IF {T}.[Tipo] = 'Por pagar' THEN {T}.[Saldo_MM] END)", 1),
    ('Dias_promedio_cobro', 'Días promedio de cobro', f"AVG(IF {T}.[Tipo] = 'Por cobrar' THEN {T}.[Dias_de_Pago] END)", 0),
    ('Saldo_caja_actual', 'Saldo caja actual', f"SUM(IF {C}.[Concepto] = 'Saldo final de caja' AND {C}.[Periodo] = '2026-09' THEN {C}.[Monto_MM] END)", 1),
    ('Saldo_proyectado_mar27', 'Saldo proyectado mar-27', f"SUM(IF {C}.[Concepto] = 'Saldo final de caja' AND {C}.[Periodo] = '2027-03 (P)' THEN {C}.[Monto_MM] END)", 1),
    ('Saldo_minimo_proyectado', 'Saldo mínimo proyectado', f"MIN(IF {C}.[Concepto] = 'Saldo final de caja' AND {C}.[Tipo] = 'Proyectado' THEN {C}.[Monto_MM] END)", 1),
    ('Cobranza_proyectada_6m', 'Cobranza proyectada 6m', f"SUM(IF {C}.[Concepto] = 'Cobranza a clientes' AND {C}.[Tipo] = 'Proyectado' THEN {C}.[Monto_MM] END)", 1),
    ('Items_en_alerta', 'Ítems en alerta', f"COUNTD(IF {I}.[Alerta] <> 'OK' THEN {I}.[Terminal] + {I}.[Codigo_Item] END)", 0),
    ('Cobertura_promedio_dias', 'Cobertura promedio días', f"SUM({I}.[Valor_Stock_MM]) / SUM({I}.[Consumo_MM]) * 30", 0),
    ('Gasto_abs_MM', 'Gasto MM$ (absoluto)', f"ABS(SUM({F}.[Real_MM]))", 1),
]

# ---------------------------------------------------------------- visualizaciones
PCT, MM, N0, R2 = NF(1, 'Percentage'), NF(1, 'Number', ' MM$'), NF(0), NF(2, 'Number', 'x')


def visualizations(cfg):
    A = Areas(cfg, {
        'FIN': ('Finanzas', [('Anio', ['2026']), ('Mes_Cerrado', ['Sí'])]),
        'VEN': ('Ventas', [('Anio', ['2026'])]),
        'TES': ('Tesoreria', [('Estado', ['Abierto'])]),
        'FC': ('Flujo_Caja', []),
        'BAL': ('Balance', [('Ultimo_Mes', ['Sí'])]),
        'INV': ('Inventario', [('Ultimo_Mes', ['Sí'])]),
    }, kpi_color=BRAND['primary'])
    D, M = A.D, A.M
    RED_GREEN = continuous('#d9534f', '#2e8b57')
    # FINANZAS · líneas, barras divergentes, donut, tabla
    A.kpi('FIN', 'Ingresos', 'Ingresos real YTD', ('calc', 'Ingresos_Real'), MM)
    A.kpi('FIN', 'VarIngresos', 'Var. ingresos vs ppto', ('calc', 'Var_Ingresos_Pct'), PCT)
    A.kpi('FIN', 'EBITDA', 'EBITDA real YTD', ('calc', 'EBITDA_Real'), MM)
    A.kpi('FIN', 'Margen', 'Margen EBITDA', ('calc', 'Margen_EBITDA_Pct'), PCT)
    A.kpi('FIN', 'Resultado', 'Resultado real YTD', ('calc', 'Resultado_Real'), MM)
    A.chart('FIN', 'Tendencia', 'Real vs presupuesto mensual (MM$)', {'F1': D('FIN', 'Fecha', 'DateTruncMonth'), 'F2': M('FIN', 'Real_MM'), 'F3': M('FIN', 'Ppto_MM')},
            ['F2', 'F3'], ['F1'], 'Line', skip=('Mes_Cerrado',), fmt={'F2': MM, 'F3': MM})
    A.chart('FIN', 'CeCo', 'Variación vs presupuesto por centro de costo (MM$)', {'F1': D('FIN', 'Centro_de_Costo'), 'F2': calc('Variacion_MM'), 'F3': calc('Variacion_MM')},
            ['F1'], ['F2'], 'Bar', color='F3', colors={'F3': RED_GREEN}, fmt={'F2': MM, 'F3': MM}, labels=True, sort=('F1', 'F2'))
    A.chart('FIN', 'Costos', 'Composición de costos y gastos (MM$)', {'F1': D('FIN', 'Grupo_EERR'), 'F2': calc('Gasto_abs_MM')},
            [], [], 'Donut', color='F1', angle='F2', extra=[('Orden_Grupo', ['2', '3', '4'])], fmt={'F2': MM}, legend='Bottom')
    A.chart('FIN', 'EERR', 'Estado de resultados real YTD (MM$)', {'F1': D('FIN', 'Grupo_EERR'), 'F2': D('FIN', 'Nombre_Cuenta'), 'F3': M('FIN', 'Real_MM')},
            ['F1', 'F2'], [], 'Text', labels='F3', fmt={'F3': MM})
    # VENTAS · barras apiladas, donut, mapa de calor, ranking
    A.kpi('VEN', 'Ventas', 'Ventas 2026', ('sum', 'Venta_MM'), MM)
    A.kpi('VEN', 'Facturas', 'Facturas emitidas', ('calc', 'Facturas'), N0)
    A.kpi('VEN', 'Clientes', 'Clientes activos', ('calc', 'Clientes_activos'), N0)
    A.kpi('VEN', 'Ticket', 'Ticket promedio', ('calc', 'Ticket_promedio'), NF(2, 'Number', ' MM$'))
    A.chart('VEN', 'Mensual', 'Venta mensual por terminal (MM$)', {'F1': D('VEN', 'Fecha', 'DateTruncMonth'), 'F2': M('VEN', 'Venta_MM'), 'F3': D('VEN', 'Terminal')},
            ['F2'], ['F1'], 'Bar', 'F3', fmt={'F2': MM}, legend='Bottom')
    A.chart('VEN', 'Segmento', 'Mix por segmento de cliente', {'F1': D('VEN', 'Segmento_Cliente'), 'F2': M('VEN', 'Venta_MM')},
            [], [], 'Donut', color='F1', angle='F2', fmt={'F2': MM}, legend='Bottom')
    A.chart('VEN', 'Heatmap', 'Estacionalidad: línea de servicio × mes (MM$)', {'F1': D('VEN', 'Linea_de_Servicio'), 'F2': D('VEN', 'Fecha', 'DateTruncMonth'), 'F3': M('VEN', 'Venta_MM')},
            ['F1'], ['F2'], 'Square', color='F3', fmt={'F3': MM})
    A.chart('VEN', 'ClientesTop', 'Ranking de clientes (MM$)', {'F1': D('VEN', 'Cliente'), 'F2': M('VEN', 'Venta_MM'), 'F3': D('VEN', 'Terminal')},
            ['F1'], ['F2'], 'Bar', 'F3', fmt={'F2': MM}, sort=('F1', 'F2'), legend='Bottom')
    # TESORERÍA · aging con semáforo, donut, vencimientos, deudores
    A.kpi('TES', 'CxC', 'CxC abierta', ('calc', 'CxC_abierta'), MM)
    A.kpi('TES', 'Vencida', '% CxC vencida', ('calc', 'CxC_vencida_Pct'), PCT)
    A.kpi('TES', 'CxP', 'CxP abierta', ('calc', 'CxP_abierta'), MM)
    A.kpi('TES', 'DSO', 'Días promedio de cobro', ('calc', 'Dias_promedio_cobro'), NF(0, 'Number', ' días'), skip=('Estado',))
    A.chart('TES', 'Aging', 'Aging de cuentas por cobrar (MM$)', {'F1': D('TES', 'Tramo_Aging'), 'F2': M('TES', 'Saldo_MM')},
            ['F2'], ['F1'], 'Bar', 'F1', extra=[('Tipo', ['Por cobrar'])], fmt={'F2': MM}, labels=True, legend=None)
    A.chart('TES', 'Segmento', 'CxC abierta por segmento', {'F1': D('TES', 'Segmento'), 'F2': M('TES', 'Saldo_MM')},
            [], [], 'Donut', color='F1', angle='F2', extra=[('Tipo', ['Por cobrar'])], fmt={'F2': MM}, legend='Bottom')
    A.chart('TES', 'Vencimientos', 'Calendario de vencimientos: cobros vs pagos (MM$)', {'F1': D('TES', 'Fecha_Vencimiento', 'DateTruncMonth'), 'F2': M('TES', 'Saldo_MM'), 'F3': D('TES', 'Tipo')},
            ['F2'], ['F1'], 'Bar', 'F3', fmt={'F2': MM}, legend='Bottom')
    A.chart('TES', 'Deudores', 'Principales deudores por tramo (MM$)', {'F1': D('TES', 'Contraparte'), 'F2': M('TES', 'Saldo_MM'), 'F3': D('TES', 'Tramo_Aging')},
            ['F1'], ['F2'], 'Bar', 'F3', extra=[('Tipo', ['Por cobrar'])], fmt={'F2': MM}, sort=('F1', 'F2'), legend='Bottom')
    # FLUJO DE CAJA · línea real/proyectado, barras por actividad, tabla resaltada
    A.kpi('FC', 'SaldoActual', 'Saldo de caja sep-26', ('calc', 'Saldo_caja_actual'), MM)
    A.kpi('FC', 'SaldoMar27', 'Saldo proyectado mar-27', ('calc', 'Saldo_proyectado_mar27'), MM)
    A.kpi('FC', 'SaldoMin', 'Saldo mínimo proyectado', ('calc', 'Saldo_minimo_proyectado'), MM)
    A.kpi('FC', 'Cobranza', 'Cobranza proyectada 6m', ('calc', 'Cobranza_proyectada_6m'), MM)
    A.chart('FC', 'Saldo', 'Saldo final de caja: real y proyectado (MM$)', {'F1': D('FC', 'Fecha', 'DateTruncMonth'), 'F2': M('FC', 'Monto_MM'), 'F3': D('FC', 'Tipo')},
            ['F2'], ['F1'], 'Line', 'F3', extra=[('Concepto', ['Saldo final de caja'])], fmt={'F2': MM}, legend='Bottom')
    A.chart('FC', 'Actividad', 'Flujo neto por actividad (MM$)', {'F1': D('FC', 'Fecha', 'DateTruncMonth'), 'F2': M('FC', 'Monto_MM'), 'F3': D('FC', 'Actividad')},
            ['F2'], ['F1'], 'Bar', 'F3', extra=[('!Actividad', ['Saldo'])], fmt={'F2': MM}, legend='Bottom')
    A.chart('FC', 'Detalle', 'Flujo de caja detallado: últimos meses + proyección (MM$)', {'F1': D('FC', 'Actividad'), 'F2': D('FC', 'Concepto'), 'F3': D('FC', 'Periodo'), 'F4': M('FC', 'Monto_MM')},
            ['F1', 'F2'], ['F3'], 'Text', color='F4', colors={'F4': RED_GREEN}, extra=[('Ventana', ['Sí'])], labels='F4', fmt={'F4': NF(0)})
    # BALANCE · barras apiladas, donut, línea, tabla resaltada
    A.kpi('BAL', 'Activos', 'Activos totales', ('calc', 'Activos_totales'), MM)
    A.kpi('BAL', 'Liquidez', 'Liquidez corriente', ('calc', 'Liquidez_corriente'), R2)
    A.kpi('BAL', 'Deuda', 'Deuda financiera', ('calc', 'Deuda_financiera'), MM)
    A.kpi('BAL', 'Leverage', 'Deuda / Patrimonio', ('calc', 'Deuda_Patrimonio'), R2)
    A.chart('BAL', 'Estructura', 'Estructura del balance (MM$)', {'F1': D('BAL', 'Seccion'), 'F2': M('BAL', 'Saldo_MM'), 'F3': D('BAL', 'Clase')},
            ['F1'], ['F2'], 'Bar', 'F3', fmt={'F2': MM}, legend='Bottom')
    A.chart('BAL', 'ActivosMix', 'Composición de los activos', {'F1': D('BAL', 'Partida'), 'F2': M('BAL', 'Saldo_MM')},
            [], [], 'Donut', color='F1', angle='F2', extra=[('Seccion', ['Activos'])], fmt={'F2': MM}, legend='Bottom')
    A.chart('BAL', 'LiquidezTend', 'Evolución de la liquidez corriente', {'F1': D('BAL', 'Fecha', 'DateTruncMonth'), 'F2': calc('Liquidez_corriente')},
            ['F2'], ['F1'], 'Line', skip=('Ultimo_Mes',), fmt={'F2': R2})
    A.chart('BAL', 'Detalle', 'Balance detallado al cierre (MM$)', {'F1': D('BAL', 'Seccion'), 'F2': D('BAL', 'Clase'), 'F3': D('BAL', 'Partida'), 'F4': M('BAL', 'Saldo_MM')},
            ['F1', 'F2', 'F3'], [], 'Text', color='F4', labels='F4', fmt={'F4': MM})
    # INVENTARIO · barras, dispersión, líneas, tabla con semáforo
    A.kpi('INV', 'Valor', 'Valor del stock', ('sum', 'Valor_Stock_MM'), MM)
    A.kpi('INV', 'Consumo', 'Consumo del mes', ('sum', 'Consumo_MM'), MM)
    A.kpi('INV', 'Cobertura', 'Cobertura promedio', ('calc', 'Cobertura_promedio_dias'), NF(0, 'Number', ' días'))
    A.kpi('INV', 'Alertas', 'Ítems en alerta', ('calc', 'Items_en_alerta'), N0)
    A.chart('INV', 'Categoria', 'Valor de stock por categoría (MM$)', {'F1': D('INV', 'Categoria'), 'F2': M('INV', 'Valor_Stock_MM'), 'F3': D('INV', 'Terminal')},
            ['F1'], ['F2'], 'Bar', 'F3', fmt={'F2': MM}, sort=('F1', 'F2'), legend='Bottom')
    A.chart('INV', 'Dispersion', 'Valor en stock vs consumo mensual por ítem', {'F1': M('INV', 'Valor_Stock_MM'), 'F2': M('INV', 'Consumo_MM'), 'F3': D('INV', 'Descripcion'), 'F4': D('INV', 'Alerta')},
            ['F2'], ['F1'], 'Circle', color='F4', detail='F3', fmt={'F1': MM, 'F2': MM}, legend='Bottom')
    A.chart('INV', 'ConsumoTend', 'Consumo mensual por categoría (MM$)', {'F1': D('INV', 'Fecha', 'DateTruncMonth'), 'F2': M('INV', 'Consumo_MM'), 'F3': D('INV', 'Categoria')},
            ['F2'], ['F1'], 'Line', 'F3', skip=('Ultimo_Mes',), fmt={'F2': MM}, legend='Bottom')
    A.chart('INV', 'Alertas', 'Ítems bajo mínimo o en riesgo (stock actual)', {'F1': D('INV', 'Terminal'), 'F2': D('INV', 'Descripcion'), 'F3': D('INV', 'Alerta'), 'F4': M('INV', 'Stock')},
            ['F1', 'F2'], ['F3'], 'Text', color='F3', extra=[('!Alerta', ['OK'])], labels='F4', fmt={'F4': NF(1)}, legend=None)
    return A.V


# ---------------------------------------------------------------- dashboards
# clave = área de las vizzes; en 'rows', ('Viz', columnas) fija el ancho sobre 48 y el resto se reparte.
DASHBOARDS = {
    'FIN': {'name': 'OXXEAN_Finanzas', 'label': 'OXXEAN · Finanzas', 'subtitle': 'Estado de resultados real vs presupuesto · 2026 meses cerrados · MM$ CLP',
            'kpis': ['Ingresos', 'VarIngresos', 'EBITDA', 'Margen', 'Resultado'], 'rows': [[('Tendencia', 28), 'CeCo'], [('Costos', 18), 'EERR']],
            'filters': [('Finanzas', 'Terminal', 'Terminal'), ('Finanzas', 'Centro_de_Costo', 'Centro de costo')]},
    'VEN': {'name': 'OXXEAN_Ventas', 'label': 'OXXEAN · Ventas', 'subtitle': 'Facturación por terminal, línea de servicio y cliente · 2026 · MM$ CLP',
            'kpis': ['Ventas', 'Facturas', 'Clientes', 'Ticket'], 'rows': [[('Mensual', 30), 'Segmento'], [('Heatmap', 28), 'ClientesTop']],
            'filters': [('Ventas', 'Terminal', 'Terminal'), ('Ventas', 'Segmento_Cliente', 'Segmento')]},
    'TES': {'name': 'OXXEAN_Tesoreria', 'label': 'OXXEAN · Tesorería', 'subtitle': 'Cuentas por cobrar y por pagar abiertas con aging al 30-sep-2026 · MM$ CLP',
            'kpis': ['CxC', 'Vencida', 'CxP', 'DSO'], 'rows': [[('Aging', 30), 'Segmento'], ['Vencimientos', 'Deudores']],
            'filters': [('Tesoreria', 'Terminal', 'Terminal'), ('Tesoreria', 'Segmento', 'Segmento')]},
    'FC': {'name': 'OXXEAN_Flujo_Caja', 'label': 'OXXEAN · Flujo de Caja', 'subtitle': 'Flujo histórico y proyección a 6 meses (oct-26 a mar-27) · MM$ CLP',
           'kpis': ['SaldoActual', 'SaldoMar27', 'SaldoMin', 'Cobranza'], 'rows': [['Saldo', 'Actividad'], ['Detalle']],
           'filters': [('Flujo_Caja', 'Tipo', 'Real / Proyectado')]},
    'BAL': {'name': 'OXXEAN_Balance', 'label': 'OXXEAN · Balance', 'subtitle': 'Posición financiera al cierre de septiembre 2026 · MM$ CLP',
            'kpis': ['Activos', 'Liquidez', 'Deuda', 'Leverage'], 'rows': [[('Estructura', 30), 'ActivosMix'], [('LiquidezTend', 22), 'Detalle']],
            'filters': [('Balance', 'Seccion', 'Sección')]},
    'INV': {'name': 'OXXEAN_Inventario', 'label': 'OXXEAN · Inventario', 'subtitle': 'Repuestos e insumos por terminal y bodega · stock a sep-2026 · MM$ CLP',
            'kpis': ['Valor', 'Consumo', 'Cobertura', 'Alertas'], 'rows': [['Categoria', 'Dispersion'], ['ConsumoTend', 'Alertas']],
            'filters': [('Inventario', 'Terminal', 'Terminal'), ('Inventario', 'Bodega', 'Bodega')]},
}
