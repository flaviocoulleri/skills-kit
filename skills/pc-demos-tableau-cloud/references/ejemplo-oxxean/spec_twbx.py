# -*- coding: utf-8 -*-
"""Spec del libro OXXEAN_Gestion.twbx (6 dashboards) usando el motor de la skill pc-demos-tableau-cloud."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path.home() / ".claude/skills/pc-demos-tableau-cloud/scripts"))
from twbx_builder import Workbook, Brand, F, Sheet, Flt, Zone, KPI as _KPI

BASE = Path(__file__).parent
TABLAS = pd.read_pickle(BASE / "data" / "tablas.pkl")
NAVY, TEAL, BLUE, GREY = "#001324", "#14a3a8", "#0b4f8a", "#8a96a3"
wb = Workbook(TABLAS, BASE / "data", Brand(navy=NAVY, accent=TEAL, blue=BLUE, grey=GREY, logo=BASE / "assets" / "oxxean_logo.png"))
KPI = lambda *a, **k: _KPI(*a, navy=NAVY, grey=GREY, **k)
SHEETS, DASHES = [], []

# ================================================================== DEFINICION
V = wb.datasource("OXX_Ventas", "OXXEAN Ventas")
FN = wb.datasource("OXX_Finanzas", "OXXEAN Finanzas")
B = wb.datasource("OXX_Balance", "OXXEAN Balance")
T = wb.datasource("OXX_Tesoreria", "OXXEAN Tesorería", {"Días de Pago": ("real", "measure", "quantitative", "5", "Avg")})
C = wb.datasource("OXX_FlujoCaja", "OXXEAN Flujo de Caja")
I = wb.datasource("OXX_Inventario", "OXXEAN Inventario", {"Cobertura Días": ("real", "measure", "quantitative", "5", "Sum")})

TERM_COLORS = {"Puerto Montt": BLUE, "Puerto Chacabuco": TEAL}
for d in (V, FN, T, I):
    d.palettes["Terminal"] = TERM_COLORS
for d, f in ((V, "Venta MM$"), (FN, "Real MM$"), (FN, "Ppto MM$"), (B, "Saldo MM$"), (T, "Saldo MM$"), (T, "Monto MM$"),
             (C, "Monto MM$"), (I, "Valor Stock MM$"), (I, "Consumo MM$")):
    d.formats[f] = "n#,##0"
I.formats["Stock"] = "n#,##0.0"; I.formats["Stock Mínimo"] = "n#,##0.0"; I.formats["Cobertura Días"] = "n#,##0"
T.palettes["Tipo"] = {"Por cobrar": BLUE, "Por pagar": "#e07b39"}
T.palettes["Tramo Aging"] = {"1. Por vencer": "#9cc9a6", "2. 1-30 días": "#f2c14e", "3. 31-60 días": "#f08c3a",
                             "4. 61-90 días": "#d9534f", "5. +90 días": "#8b1e3f"}
C.palettes["Tipo"] = {"Real": BLUE, "Proyectado": TEAL}
C.palettes["Actividad"] = {"Operacional": BLUE, "Inversión": "#e07b39", "Financiamiento": GREY, "Saldo": NAVY}
V.palettes["Línea de Servicio"] = {"Muellaje": "#0b4f8a", "Transferencia de carga": "#14a3a8", "Almacenaje": "#6cc3c7",
                                   "Pasajeros y cruceros": "#f2a541", "Arriendo parque acuícola": "#2e7d5b",
                                   "Arriendo de equipos": "#8a96a3", "Abastecimiento de naves": "#5b6fb5"}

# --- calculos Finanzas
FN.calc("Ingresos Real", "SUM(IF [Orden Grupo] = 1 THEN [Real MM$] END)")
FN.calc("Ingresos Ppto", "SUM(IF [Orden Grupo] = 1 THEN [Ppto MM$] END)")
FN.calc("Var Ingresos %", "(SUM(IF [Orden Grupo] = 1 THEN [Real MM$] END) - SUM(IF [Orden Grupo] = 1 THEN [Ppto MM$] END)) / ABS(SUM(IF [Orden Grupo] = 1 THEN [Ppto MM$] END))", "p+0.0%;-0.0%")
FN.calc("EBITDA Real", "SUM(IF [Orden Grupo] <= 3 THEN [Real MM$] END)")
FN.calc("Margen EBITDA %", "SUM(IF [Orden Grupo] <= 3 THEN [Real MM$] END) / SUM(IF [Orden Grupo] = 1 THEN [Real MM$] END)", "p0.0%")
FN.calc("Var EBITDA %", "(SUM(IF [Orden Grupo] <= 3 THEN [Real MM$] END) - SUM(IF [Orden Grupo] <= 3 THEN [Ppto MM$] END)) / ABS(SUM(IF [Orden Grupo] <= 3 THEN [Ppto MM$] END))", "p+0.0%;-0.0%")
FN.calc("Resultado Real", "SUM([Real MM$])")
FN.calc("Var Resultado %", "(SUM([Real MM$]) - SUM([Ppto MM$])) / ABS(SUM([Ppto MM$]))", "p+0.0%;-0.0%")
FN.calc("Variación MM$", "SUM([Real MM$]) - SUM([Ppto MM$])", "n+#,##0;-#,##0")
FN.calc("Variación %", "(SUM([Real MM$]) - SUM([Ppto MM$])) / ABS(SUM([Ppto MM$]))", "p+0.0%;-0.0%")
FN.calc("Real", "SUM([Real MM$])")
FN.calc("Presupuesto", "SUM([Ppto MM$])")
# --- Ventas
V.calc("Facturas", "COUNTD([N° Factura])", "n#,##0")
V.calc("Clientes activos", "COUNTD([Cliente])", "n#,##0")
V.calc("Ticket promedio MM$", "SUM([Venta MM$]) / COUNTD([N° Factura])", "n#,##0.0")
# --- Tesoreria
T.calc("CxC abierta MM$", "SUM(IF [Tipo] = 'Por cobrar' THEN [Saldo MM$] END)")
T.calc("CxC vencida MM$", "SUM(IF [Tipo] = 'Por cobrar' AND [Días Vencido] > 0 THEN [Saldo MM$] END)")
T.calc("% CxC vencida", "SUM(IF [Tipo] = 'Por cobrar' AND [Días Vencido] > 0 THEN [Saldo MM$] END) / SUM(IF [Tipo] = 'Por cobrar' THEN [Saldo MM$] END)", "p0.0%")
T.calc("CxP abierta MM$", "SUM(IF [Tipo] = 'Por pagar' THEN [Saldo MM$] END)")
T.calc("Días promedio de cobro", "AVG(IF [Tipo] = 'Por cobrar' THEN [Días de Pago] END)", "n#,##0")
# --- Flujo de caja
C.calc("Saldo caja actual", "SUM(IF [Concepto] = 'Saldo final de caja' AND [Período] = '2026-09' THEN [Monto MM$] END)")
C.calc("Saldo proyectado mar-27", "SUM(IF [Concepto] = 'Saldo final de caja' AND [Período] = '2027-03 (P)' THEN [Monto MM$] END)")
C.calc("Saldo mínimo proyectado", "MIN(IF [Concepto] = 'Saldo final de caja' AND [Tipo] = 'Proyectado' THEN [Monto MM$] END)")
C.calc("Cobranza proyectada 6m", "SUM(IF [Concepto] = 'Cobranza a clientes' AND [Tipo] = 'Proyectado' THEN [Monto MM$] END)")
# --- Balance
B.calc("Activos totales", "SUM(IF [Sección] = 'Activos' THEN [Saldo MM$] END)")
B.calc("Liquidez corriente", "SUM(IF [Clase] = 'Activo corriente' THEN [Saldo MM$] END) / SUM(IF [Clase] = 'Pasivo corriente' THEN [Saldo MM$] END)", "n#,##0.00")
B.calc("Deuda financiera", "SUM(IF CONTAINS([Partida], 'Préstamos') THEN [Saldo MM$] END)")
B.calc("Deuda / Patrimonio", "SUM(IF CONTAINS([Partida], 'Préstamos') THEN [Saldo MM$] END) / SUM(IF [Clase] = 'Patrimonio' THEN [Saldo MM$] END)", "n#,##0.00")
# --- Inventario
I.calc("Ítems en alerta", "COUNTD(IF [Alerta] <> 'OK' THEN [Terminal] + [Código Ítem] END)", "n#,##0")
I.calc("Cobertura promedio días", "SUM([Valor Stock MM$]) / SUM([Consumo MM$]) * 30", "n#,##0")



# ---------------- Finanzas
f_year = Flt(F(FN, "Año"), "include", ["2026"], group=11)
f_term = Flt(F(FN, "Terminal"), "all", group=12)
f_cerr = Flt(F(FN, "Mes Cerrado"), "include", ["Sí"])
FF = [f_year, f_term, f_cerr]
SHEETS += [
    KPI("FIN Ingresos", FN, "Ingresos de explotación (MM$)", "Ingresos Real", "Var Ingresos %", "vs presupuesto: ", FF),
    KPI("FIN EBITDA", FN, "EBITDA (MM$)", "EBITDA Real", "Var EBITDA %", "vs presupuesto: ", FF),
    KPI("FIN Margen", FN, "Margen EBITDA", "Margen EBITDA %", None, "", FF),
    KPI("FIN Resultado", FN, "Resultado neto (MM$)", "Resultado Real", "Var Resultado %", "vs presupuesto: ", FF),
    Sheet("FIN EERR", FN, "Estado de resultados vs presupuesto (MM$)", mark="Text",
          rows=[F(FN, "Grupo EERR"), F(FN, "Nombre Cuenta")], cols=["MN"], text=["MV"], filters=FF,
          measure_values=[F(FN, "Real", "usr"), F(FN, "Presupuesto", "usr"), F(FN, "Variación MM$", "usr"), F(FN, "Variación %", "usr")]),
    Sheet("FIN Tendencia", FN, "Ingresos mensuales: real vs presupuesto (MM$)", mark="Line",
          rows=["MV"], cols=[F(FN, "Fecha", "tmn")], color="MN", filters=FF,
          measure_values=[F(FN, "Ingresos Real", "usr"), F(FN, "Ingresos Ppto", "usr")]),
    Sheet("FIN CeCo", FN, "Variación de resultado vs presupuesto por centro de costo (MM$)", mark="Bar",
          rows=[F(FN, "Centro de Costo")], cols=[F(FN, "Variación MM$", "usr")], color=F(FN, "Variación MM$", "usr"),
          label=[F(FN, "Variación MM$", "usr")], show_labels=True, filters=FF,
          sort=(F(FN, "Centro de Costo"), F(FN, "Variación MM$", "usr"), "ASC")),
]
DASHES.append(("Finanzas", "Finanzas · Estado de resultados", "Real vs presupuesto, acumulado al mes cerrado · Fuente: Dynamics 365 Business Central", [
    Zone("filter", 1010, 74, 180, 50, sheet="FIN EERR", field=F(FN, "Año"), mode="dropdown"),
    Zone("filter", 1200, 74, 185, 50, sheet="FIN EERR", field=F(FN, "Terminal")),
    Zone("sheet", 15, 74, 245, 110, sheet="FIN Ingresos"),
    Zone("sheet", 265, 74, 245, 110, sheet="FIN EBITDA"),
    Zone("sheet", 515, 74, 235, 110, sheet="FIN Margen"),
    Zone("sheet", 755, 74, 245, 110, sheet="FIN Resultado"),
    Zone("sheet", 15, 194, 690, 690, sheet="FIN EERR"),
    Zone("sheet", 715, 194, 670, 340, sheet="FIN Tendencia"),
    Zone("sheet", 715, 544, 670, 340, sheet="FIN CeCo"),
], [F(FN, "Año"), F(FN, "Terminal")]))

# ---------------- Ventas
v_year = Flt(F(V, "Año"), "include", ["2026"], group=21)
v_term = Flt(F(V, "Terminal"), "all", group=22)
v_seg = Flt(F(V, "Segmento Cliente"), "all", group=23)
VF = [v_year, v_term, v_seg]
SHEETS += [
    KPI("VEN Ventas", V, "Ventas netas (MM$)", "Venta MM$", None, "", VF),
    KPI("VEN Facturas", V, "Facturas emitidas", "Facturas", None, "", VF),
    KPI("VEN Clientes", V, "Clientes activos", "Clientes activos", None, "", VF),
    KPI("VEN Ticket", V, "Ticket promedio (MM$)", "Ticket promedio MM$", None, "", VF),
    Sheet("VEN Mensual", V, "Ventas mensuales por línea de servicio (MM$)", mark="Bar",
          rows=[F(V, "Venta MM$", "sum")], cols=[F(V, "Fecha", "tmn")], color=F(V, "Línea de Servicio"), filters=VF),
    Sheet("VEN Servicio", V, "Ventas por línea de servicio y terminal (MM$)", mark="Bar",
          rows=[F(V, "Línea de Servicio")], cols=[F(V, "Venta MM$", "sum")], color=F(V, "Terminal"), filters=VF,
          sort=(F(V, "Línea de Servicio"), F(V, "Venta MM$", "sum"), "DESC")),
    Sheet("VEN Clientes Top", V, "Ranking de clientes (MM$)", mark="Bar",
          rows=[F(V, "Cliente")], cols=[F(V, "Venta MM$", "sum")], color=F(V, "Línea de Servicio"), filters=VF,
          sort=(F(V, "Cliente"), F(V, "Venta MM$", "sum"), "DESC")),
]
DASHES.append(("Ventas", "Ventas · Servicios portuarios", "Facturación neta por terminal, línea de servicio y cliente · Fuente: Dynamics 365 Business Central", [
    Zone("filter", 830, 74, 170, 50, sheet="VEN Mensual", field=F(V, "Año"), mode="dropdown"),
    Zone("filter", 1010, 74, 180, 50, sheet="VEN Mensual", field=F(V, "Terminal")),
    Zone("filter", 1200, 74, 185, 50, sheet="VEN Mensual", field=F(V, "Segmento Cliente")),
    Zone("sheet", 15, 74, 195, 110, sheet="VEN Ventas"),
    Zone("sheet", 215, 74, 195, 110, sheet="VEN Facturas"),
    Zone("sheet", 415, 74, 195, 110, sheet="VEN Clientes"),
    Zone("sheet", 615, 74, 200, 110, sheet="VEN Ticket"),
    Zone("sheet", 15, 194, 800, 340, sheet="VEN Mensual"),
    Zone("sheet", 15, 544, 800, 340, sheet="VEN Servicio"),
    Zone("sheet", 825, 134, 560, 750, sheet="VEN Clientes Top"),
], [F(V, "Año"), F(V, "Terminal"), F(V, "Segmento Cliente")]))

# ---------------- Tesoreria
t_term = Flt(F(T, "Terminal"), "all", group=31)
t_open = Flt(F(T, "Estado"), "include", ["Abierto"])
SHEETS += [
    KPI("TES CxC", T, "Cuentas por cobrar abiertas (MM$)", "CxC abierta MM$", None, "", [t_term, t_open]),
    KPI("TES Vencida", T, "CxC vencida (MM$)", "CxC vencida MM$", "% CxC vencida", "del total: ", [t_term, t_open]),
    KPI("TES CxP", T, "Cuentas por pagar abiertas (MM$)", "CxP abierta MM$", None, "", [t_term, t_open]),
    KPI("TES DSO", T, "Días promedio de cobro", "Días promedio de cobro", None, "", [t_term]),
    Sheet("TES Aging", T, "Antigüedad de saldos abiertos (MM$)", mark="Bar",
          rows=[F(T, "Saldo MM$", "sum")], cols=[F(T, "Tramo Aging"), F(T, "Tipo")], color=F(T, "Tipo"),
          label=[F(T, "Saldo MM$", "sum")], show_labels=True, filters=[t_term, t_open]),
    Sheet("TES Vencimientos", T, "Calendario de vencimientos abiertos (MM$)", mark="Bar",
          rows=[F(T, "Saldo MM$", "sum")], cols=[F(T, "Fecha Vencimiento", "tmn")], color=F(T, "Tipo"),
          filters=[t_term, t_open]),
    Sheet("TES Deudores", T, "Clientes con saldo pendiente por tramo (MM$)", mark="Bar",
          rows=[F(T, "Contraparte")], cols=[F(T, "Saldo MM$", "sum")], color=F(T, "Tramo Aging"),
          filters=[t_term, t_open, Flt(F(T, "Tipo"), "include", ["Por cobrar"])],
          sort=(F(T, "Contraparte"), F(T, "Saldo MM$", "sum"), "DESC")),
]
DASHES.append(("Tesorería", "Tesorería · Cuentas por cobrar y por pagar", "Saldos abiertos y aging al 30-09-2026 · Fuente: Dynamics 365 Business Central", [
    Zone("filter", 1200, 74, 185, 50, sheet="TES Aging", field=F(T, "Terminal")),
    Zone("sheet", 15, 74, 290, 110, sheet="TES CxC"),
    Zone("sheet", 310, 74, 290, 110, sheet="TES Vencida"),
    Zone("sheet", 605, 74, 290, 110, sheet="TES CxP"),
    Zone("sheet", 900, 74, 290, 110, sheet="TES DSO"),
    Zone("sheet", 15, 194, 680, 340, sheet="TES Aging"),
    Zone("sheet", 15, 544, 680, 340, sheet="TES Vencimientos"),
    Zone("sheet", 705, 194, 680, 690, sheet="TES Deudores"),
], [F(T, "Terminal")]))

# ---------------- Flujo de caja
SHEETS += [
    KPI("FC Saldo actual", C, "Saldo de caja sep-26 (MM$)", "Saldo caja actual"),
    KPI("FC Saldo mar27", C, "Saldo proyectado mar-27 (MM$)", "Saldo proyectado mar-27"),
    KPI("FC Saldo min", C, "Saldo mínimo proyectado (MM$)", "Saldo mínimo proyectado"),
    KPI("FC Cobranza", C, "Cobranza proyectada 6 meses (MM$)", "Cobranza proyectada 6m"),
    Sheet("FC Saldo", C, "Saldo final de caja: histórico y proyectado (MM$)", mark="Line",
          rows=[F(C, "Monto MM$", "sum")], cols=[F(C, "Fecha", "tmn")], color=F(C, "Tipo"),
          filters=[Flt(F(C, "Concepto"), "include", ["Saldo final de caja"])]),
    Sheet("FC Actividad", C, "Flujo neto mensual por actividad (MM$)", mark="Bar",
          rows=[F(C, "Monto MM$", "sum")], cols=[F(C, "Fecha", "tmn")], color=F(C, "Actividad"),
          filters=[Flt(F(C, "Actividad"), "exclude", ["Saldo"])]),
    Sheet("FC Detalle", C, "Detalle del flujo: últimos 3 meses reales + 6 proyectados (MM$)", mark="Text",
          rows=[F(C, "Actividad"), F(C, "Concepto")], cols=[F(C, "Período")], text=[F(C, "Monto MM$", "sum")],
          filters=[Flt(F(C, "Ventana"), "include", ["Sí"])]),
]
DASHES.append(("Flujo de Caja", "Flujo de caja · Histórico y proyectado", "Real ene-24 a sep-26 · Proyección oct-26 a mar-27 con CxC/CxP abiertas y presupuesto", [
    Zone("sheet", 15, 74, 340, 110, sheet="FC Saldo actual"),
    Zone("sheet", 360, 74, 340, 110, sheet="FC Saldo mar27"),
    Zone("sheet", 705, 74, 340, 110, sheet="FC Saldo min"),
    Zone("sheet", 1050, 74, 335, 110, sheet="FC Cobranza"),
    Zone("sheet", 15, 194, 680, 330, sheet="FC Saldo"),
    Zone("sheet", 705, 194, 680, 330, sheet="FC Actividad"),
    Zone("sheet", 15, 534, 1370, 350, sheet="FC Detalle"),
], []))

# ---------------- Balance
b_last = Flt(F(B, "Último Mes"), "include", ["Sí"])
SHEETS += [
    KPI("BAL Activos", B, "Activos totales (MM$)", "Activos totales", filters=[b_last]),
    KPI("BAL Liquidez", B, "Liquidez corriente (veces)", "Liquidez corriente", filters=[b_last]),
    KPI("BAL Deuda", B, "Deuda financiera (MM$)", "Deuda financiera", filters=[b_last]),
    KPI("BAL Leverage", B, "Deuda / Patrimonio (veces)", "Deuda / Patrimonio", filters=[b_last]),
    Sheet("BAL Estructura", B, "Estructura del balance a sep-26 (MM$)", mark="Bar",
          rows=[F(B, "Saldo MM$", "sum")], cols=[F(B, "Sección")], color=F(B, "Clase"),
          label=[F(B, "Saldo MM$", "sum")], show_labels=True, filters=[b_last]),
    Sheet("BAL Liquidez Tend", B, "Evolución de la liquidez corriente", mark="Line",
          rows=[F(B, "Liquidez corriente", "usr")], cols=[F(B, "Fecha", "tmn")], mark_color=BLUE),
    Sheet("BAL Detalle", B, "Balance general a sep-26 (MM$)", mark="Text",
          rows=[F(B, "Sección"), F(B, "Clase"), F(B, "Partida")], text=[F(B, "Saldo MM$", "sum")], filters=[b_last]),
]
DASHES.append(("Balance", "Balance general", "Situación financiera al cierre de sep-26 · Fuente: Dynamics 365 Business Central", [
    Zone("sheet", 15, 74, 340, 110, sheet="BAL Activos"),
    Zone("sheet", 360, 74, 340, 110, sheet="BAL Liquidez"),
    Zone("sheet", 705, 74, 340, 110, sheet="BAL Deuda"),
    Zone("sheet", 1050, 74, 335, 110, sheet="BAL Leverage"),
    Zone("sheet", 15, 194, 450, 690, sheet="BAL Estructura"),
    Zone("sheet", 475, 194, 910, 300, sheet="BAL Liquidez Tend"),
    Zone("sheet", 475, 504, 910, 380, sheet="BAL Detalle"),
], []))

# ---------------- Inventario
i_last = Flt(F(I, "Último Mes"), "include", ["Sí"])
i_term = Flt(F(I, "Terminal"), "all", group=51)
SHEETS += [
    KPI("INV Valor", I, "Valor del inventario (MM$)", "Valor Stock MM$", filters=[i_last, i_term]),
    KPI("INV Consumo", I, "Consumo del mes (MM$)", "Consumo MM$", filters=[i_last, i_term]),
    KPI("INV Cobertura", I, "Cobertura promedio (días)", "Cobertura promedio días", filters=[i_last, i_term]),
    KPI("INV Alertas", I, "Ítems en alerta", "Ítems en alerta", filters=[i_last, i_term]),
    Sheet("INV Categoría", I, "Valor de inventario por categoría (MM$)", mark="Bar",
          rows=[F(I, "Categoría")], cols=[F(I, "Valor Stock MM$", "sum")], color=F(I, "Terminal"),
          filters=[i_last, i_term], sort=(F(I, "Categoría"), F(I, "Valor Stock MM$", "sum"), "DESC")),
    Sheet("INV Consumo Tend", I, "Consumo mensual valorizado por categoría (MM$)", mark="Line",
          rows=[F(I, "Consumo MM$", "sum")], cols=[F(I, "Fecha", "tmn")], color=F(I, "Categoría"), filters=[i_term]),
    Sheet("INV Alertas Det", I, "Ítems en alerta de reposición", mark="Text",
          rows=[F(I, "Terminal"), F(I, "Descripción"), F(I, "Alerta")], cols=["MN"], text=["MV"],
          filters=[i_last, i_term, Flt(F(I, "Alerta"), "exclude", ["OK"])],
          measure_values=[F(I, "Stock", "sum"), F(I, "Stock Mínimo", "sum"), F(I, "Cobertura Días", "sum")]),
]
DASHES.append(("Inventario", "Inventario · Bodegas portuarias", "Stock, consumo y alertas de reposición a sep-26 · Fuente: Dynamics 365 Business Central", [
    Zone("filter", 1200, 74, 185, 50, sheet="INV Categoría", field=F(I, "Terminal")),
    Zone("sheet", 15, 74, 290, 110, sheet="INV Valor"),
    Zone("sheet", 310, 74, 290, 110, sheet="INV Consumo"),
    Zone("sheet", 605, 74, 290, 110, sheet="INV Cobertura"),
    Zone("sheet", 900, 74, 290, 110, sheet="INV Alertas"),
    Zone("sheet", 15, 194, 680, 340, sheet="INV Categoría"),
    Zone("sheet", 705, 194, 680, 340, sheet="INV Consumo Tend"),
    Zone("sheet", 15, 544, 1370, 340, sheet="INV Alertas Det"),
], [F(I, "Terminal")]))


wb.sheet(*SHEETS)
for name, title, subtitle, zones, ff in DASHES:
    wb.dashboard(name, title, subtitle, zones, ff)
wb.save(BASE / "OXXEAN_Gestion.twbx")
