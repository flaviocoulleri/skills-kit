# -*- coding: utf-8 -*-
"""Genera el dataset demo de OXXEAN (estilo Microsoft Dynamics 365 Business Central).

Salidas (CSV + .hyper) en ./data:
  OXX_Ventas       lineas de factura de venta (Sales Invoice Lines)
  OXX_Finanzas     movimientos G/L mensuales Real vs Presupuesto por cuenta / CeCo / terminal
  OXX_Balance      saldos mensuales de balance
  OXX_Tesoreria    movimientos de clientes y proveedores (CxC / CxP) con aging al corte
  OXX_FlujoCaja    flujo de caja mensual historico + proyectado
  OXX_Inventario   snapshot mensual de inventario por item y bodega
Montos en CLP.
"""
import random, math, datetime as dt
from pathlib import Path
import pandas as pd

random.seed(42)
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

CORTE = dt.date(2026, 9, 30)
MESES = pd.period_range("2024-01", "2026-09", freq="M")
MESES_PPTO = pd.period_range("2025-01", "2026-12", freq="M")
MESES_PROY = pd.period_range("2026-10", "2027-03", freq="M")
TERMINALES = ["Puerto Montt", "Puerto Chacabuco"]

def eom(p): return p.to_timestamp(how="end").date()
def bom(p): return p.to_timestamp(how="start").date()

# ---------------------------------------------------------------- maestros
CLIENTES = [
    # nombre, segmento, terminal principal, peso, dias plazo, comportamiento pago (dias extra medios)
    ("Salmones del Reloncavi S.A.", "Salmonicultora", "Puerto Montt", 14, 30, 4),
    ("AquaSur Patagonia SpA", "Salmonicultora", "Puerto Montt", 12, 45, 12),
    ("Cultivos Marinos Chiloe S.A.", "Salmonicultora", "Puerto Montt", 9, 30, 2),
    ("Salmonera Aysen Austral S.A.", "Salmonicultora", "Puerto Chacabuco", 11, 45, 18),
    ("Pesquera Fiordo Sur Ltda.", "Salmonicultora", "Puerto Chacabuco", 6, 30, 25),
    ("Nutricion Acuicola del Sur S.A.", "Alimento y Supply", "Puerto Montt", 8, 30, 3),
    ("Naviera Canales del Sur S.A.", "Naviera", "Puerto Montt", 9, 30, 6),
    ("Transportes Maritimos Austral Ltda.", "Naviera", "Puerto Chacabuco", 6, 30, 9),
    ("Wellboat Patagonia SpA", "Naviera", "Puerto Montt", 7, 30, 5),
    ("Cruceros Fiordos Australes", "Linea de cruceros", "Puerto Chacabuco", 4, 15, 1),
    ("Southern Cruise Lines Ltd.", "Linea de cruceros", "Puerto Montt", 5, 15, 2),
    ("Logistica Integral Los Lagos SpA", "Carga general", "Puerto Montt", 6, 30, 14),
    ("Constructora Patagonia Norte S.A.", "Carga general", "Puerto Chacabuco", 3, 60, 35),
    ("Comercial Insumos Australes Ltda.", "Carga general", "Puerto Montt", 3, 30, 10),
]

SERVICIOS = [
    # servicio, cuenta, ceco, unidad, precio unitario CLP, peso base, estacional cruceros
    ("Muellaje", "4101", "Operaciones Portuarias", "Metro-eslora-dia", 5200, 22, False),
    ("Transferencia de carga", "4102", "Operaciones Portuarias", "Tonelada", 9800, 25, False),
    ("Almacenaje", "4103", "Operaciones Portuarias", "m2-mes", 7400, 12, False),
    ("Pasajeros y cruceros", "4104", "Terminal de Pasajeros", "Pasajero", 14500, 8, True),
    ("Arriendo parque acuicola", "4105", "Parques Acuicolas", "m2-mes", 6900, 15, False),
    ("Arriendo de equipos", "4106", "Operaciones Portuarias", "Hora", 68000, 8, False),
    ("Abastecimiento de naves", "4107", "Operaciones Portuarias", "Servicio", 1850000, 10, False),
]
SEG_SERV = {  # afinidad segmento -> servicios
    "Salmonicultora": ["Muellaje", "Transferencia de carga", "Almacenaje", "Arriendo parque acuicola", "Arriendo de equipos", "Abastecimiento de naves"],
    "Alimento y Supply": ["Transferencia de carga", "Almacenaje", "Arriendo parque acuicola"],
    "Naviera": ["Muellaje", "Transferencia de carga", "Abastecimiento de naves", "Arriendo de equipos"],
    "Linea de cruceros": ["Pasajeros y cruceros", "Muellaje", "Abastecimiento de naves"],
    "Carga general": ["Transferencia de carga", "Almacenaje", "Arriendo de equipos"],
}
VENDEDORES = {"Puerto Montt": ["Gustavo Pacheco", "Carolina Vidal", "Rodrigo Saez"],
              "Puerto Chacabuco": ["Daniela Munoz", "Felipe Oyarzun"]}

# ingreso mensual objetivo (CLP) por terminal, 2025 base
BASE_MES = {"Puerto Montt": 1_850_000_000, "Puerto Chacabuco": 780_000_000}

def estac_cruceros(m):  # temporada nov-mar
    return {11: 1.0, 12: 1.6, 1: 2.0, 2: 1.9, 3: 1.1}.get(m, 0.05)

def estac_salmon(m):  # cosechas mas fuertes en otono/invierno
    return 1 + 0.08 * math.cos((m - 6) / 12 * 2 * math.pi)

def crecimiento(p):
    t = (p.year - 2025) * 12 + p.month - 1
    return 1 + 0.006 * t  # ~7% anual

# historia: caida de cruceros en Chacabuco temporada 2026 (bajo presupuesto)
def shock(terminal, servicio, p):
    f = 1.0
    if terminal == "Puerto Chacabuco" and servicio == "Pasajeros y cruceros" and p.year == 2026:
        f *= 0.62
    if servicio == "Arriendo parque acuicola" and p >= pd.Period("2025-07", "M"):
        f *= 1.18  # nuevo contrato de arriendo en parque
    if terminal == "Puerto Chacabuco" and servicio == "Transferencia de carga" and p in (pd.Period("2026-06", "M"), pd.Period("2026-07", "M")):
        f *= 0.8  # cierre de puerto por marejadas
    return f

# ---------------------------------------------------------------- ventas
ventas = []
nfac = 104500
for p in MESES:
    for term in TERMINALES:
        clientes_t = [c for c in CLIENTES if c[2] == term] + [c for c in CLIENTES if c[2] != term and c[1] in ("Salmonicultora", "Naviera")][:3]
        for s in SERVICIOS:
            serv, cta, ceco, uni, precio, peso, cruc = s
            objetivo = BASE_MES[term] * peso / 100 * crecimiento(p) * shock(term, serv, p)
            objetivo *= estac_cruceros(p.month) if cruc else estac_salmon(p.month)
            if term == "Puerto Chacabuco" and serv == "Pasajeros y cruceros":
                objetivo *= 1.4
            elig = [c for c in clientes_t if serv in SEG_SERV[c[1]]]
            if not elig or objetivo <= 0:
                continue
            pesos = [c[3] * (0.4 if c[2] != term else 1) for c in elig]
            tot = sum(pesos)
            for c, w in zip(elig, pesos):
                monto_c = objetivo * w / tot * random.uniform(0.85, 1.15)
                nf = max(1, round(monto_c / 60_000_000))
                for _ in range(nf):
                    m = monto_c / nf * random.uniform(0.8, 1.2)
                    precio_u = precio * random.uniform(0.95, 1.05)
                    cant = max(1, round(m / precio_u))
                    neto = round(cant * precio_u)
                    dia = random.randint(1, p.days_in_month)
                    fecha = dt.date(p.year, p.month, dia)
                    nfac += 1
                    ventas.append({
                        "N Factura": f"FV-{nfac}", "Fecha": fecha, "Terminal": term,
                        "Cliente": c[0], "Segmento Cliente": c[1], "Linea de Servicio": serv,
                        "Cuenta": cta, "Centro de Costo": ceco, "Unidad": uni, "Cantidad": cant,
                        "Precio Unitario": round(precio_u), "Monto Neto": neto,
                        "IVA": round(neto * 0.19), "Monto Total": round(neto * 1.19),
                        "Vendedor": random.choice(VENDEDORES[term]),
                        "_plazo": c[4], "_atraso": c[5],
                    })
df_v = pd.DataFrame(ventas)

# ---------------------------------------------------------------- finanzas (G/L)
CUENTAS = {
    # cuenta: (nombre, grupo EERR, orden grupo)
    "4101": ("Ingresos por muellaje", "Ingresos de explotacion", 1),
    "4102": ("Ingresos por transferencia de carga", "Ingresos de explotacion", 1),
    "4103": ("Ingresos por almacenaje", "Ingresos de explotacion", 1),
    "4104": ("Ingresos terminal de pasajeros", "Ingresos de explotacion", 1),
    "4105": ("Ingresos arriendo parques acuicolas", "Ingresos de explotacion", 1),
    "4106": ("Ingresos arriendo de equipos", "Ingresos de explotacion", 1),
    "4107": ("Ingresos abastecimiento de naves", "Ingresos de explotacion", 1),
    "5101": ("Remuneraciones personal operativo", "Costo de explotacion", 2),
    "5102": ("Combustible y energia", "Costo de explotacion", 2),
    "5103": ("Mantencion y reparaciones", "Costo de explotacion", 2),
    "5104": ("Servicios de estiba subcontratados", "Costo de explotacion", 2),
    "5105": ("Seguros y garantias", "Costo de explotacion", 2),
    "5106": ("Insumos de bioseguridad", "Costo de explotacion", 2),
    "6101": ("Remuneraciones administracion", "Gastos de administracion y ventas", 3),
    "6102": ("Asesorias y honorarios", "Gastos de administracion y ventas", 3),
    "6103": ("Tecnologia y licencias", "Gastos de administracion y ventas", 3),
    "6104": ("Gastos comerciales", "Gastos de administracion y ventas", 3),
    "6105": ("Gastos generales", "Gastos de administracion y ventas", 3),
    "6201": ("Depreciacion y amortizacion", "Depreciacion y amortizacion", 4),
    "7101": ("Ingresos financieros", "Resultado no operacional", 5),
    "7201": ("Gastos financieros", "Resultado no operacional", 5),
    "7301": ("Reajustes y diferencia de cambio", "Resultado no operacional", 5),
    "8101": ("Impuesto a la renta", "Impuesto a la renta", 6),
}
# costos: % sobre ingresos del terminal, CeCo
COSTOS = [
    ("5101", 0.155, {"Operaciones Portuarias": .65, "Parques Acuicolas": .1, "Terminal de Pasajeros": .08, "Mantencion": .17}),
    ("5102", 0.075, {"Operaciones Portuarias": .8, "Mantencion": .2}),
    ("5103", 0.065, {"Mantencion": 1.0}),
    ("5104", 0.105, {"Operaciones Portuarias": 1.0}),
    ("5105", 0.025, {"Administracion y Finanzas": 1.0}),
    ("5106", 0.03, {"Bioseguridad y Medio Ambiente": 1.0}),
    ("6101", 0.055, {"Administracion y Finanzas": .7, "Comercial": .3}),
    ("6102", 0.015, {"Administracion y Finanzas": 1.0}),
    ("6103", 0.012, {"Administracion y Finanzas": 1.0}),
    ("6104", 0.01, {"Comercial": 1.0}),
    ("6105", 0.018, {"Administracion y Finanzas": 1.0}),
    ("6201", 0.11, {"Operaciones Portuarias": .7, "Parques Acuicolas": .2, "Terminal de Pasajeros": .1}),
]
fin = []
ing = df_v.assign(Mes=pd.to_datetime(df_v["Fecha"]).dt.to_period("M")).groupby(["Mes", "Terminal", "Cuenta", "Centro de Costo"])["Monto Neto"].sum()

def sobre_costo(cta, term, p):
    f = 1.0
    if cta == "5103" and p.year == 2026 and p.month in (4, 5, 6, 7):
        f *= 1.55  # mantencion mayor grua movil
    if cta == "5102" and p.year == 2026:
        f *= 1.09  # alza diesel
    if cta == "5104" and term == "Puerto Chacabuco" and p.year == 2026:
        f *= 1.12
    return f

def ppto_ingreso_mes(term, cta, ceco, p):
    s = next(x for x in SERVICIOS if x[1] == cta)
    serv, _, _, _, _, peso, cruc = s
    base = BASE_MES[term] * peso / 100 * (1.06 if p.year == 2025 else 1.13)
    base *= estac_cruceros(p.month) if cruc else estac_salmon(p.month)
    if term == "Puerto Chacabuco" and cruc:
        base *= 1.4
    if serv == "Arriendo parque acuicola" and p.year == 2026:
        base *= 1.15
    return base

ingreso_term = {}
for (p, term, cta, ceco), real in ing.items():
    ingreso_term[(p, term)] = ingreso_term.get((p, term), 0) + real
    fin.append((p, term, ceco, cta, real, None))
for p in MESES_PPTO:
    for term in TERMINALES:
        for s in SERVICIOS:
            fin.append((p, term, s[2], s[1], None, ppto_ingreso_mes(term, s[1], s[2], p)))
ppto_term = {}
for r in fin:
    if r[5] is not None:
        ppto_term[(r[0], r[1])] = ppto_term.get((r[0], r[1]), 0) + r[5]

for p in sorted(set(list(MESES) + list(MESES_PPTO))):
    for term in TERMINALES:
        ir = ingreso_term.get((p, term))
        ip = ppto_term.get((p, term))
        for cta, pct, cecos in COSTOS:
            for ceco, w in cecos.items():
                real = -ir * pct * w * random.uniform(0.92, 1.08) * sobre_costo(cta, term, p) if ir else None
                if cta == "6201" and ir:
                    real = -BASE_MES[term] * pct * w * (1 + 0.004 * ((p.year - 2024) * 12 + p.month))
                ppto = -ip * pct * w * 0.98 if ip else None
                if real is not None or ppto is not None:
                    fin.append((p, term, ceco, cta, real, ppto))
        # no operacional e impuesto
        if ir:
            fin.append((p, term, "Administracion y Finanzas", "7101", ir * 0.006, ip * 0.006 if ip else None))
            fin.append((p, term, "Administracion y Finanzas", "7201", -ir * 0.028 * (1.1 if p.year == 2026 else 1), -ip * 0.026 if ip else None))
            fin.append((p, term, "Administracion y Finanzas", "7301", ir * random.uniform(-0.012, 0.008), 0 if ip else None))
        elif ip:
            fin.append((p, term, "Administracion y Finanzas", "7101", None, ip * 0.006))
            fin.append((p, term, "Administracion y Finanzas", "7201", None, -ip * 0.026))
df_f = pd.DataFrame(fin, columns=["Periodo", "Terminal", "Centro de Costo", "Cuenta", "Monto Real", "Monto Presupuesto"])
df_f = df_f.groupby(["Periodo", "Terminal", "Centro de Costo", "Cuenta"], as_index=False).sum(min_count=1)
# impuesto 27% sobre resultado antes de impuesto, a nivel terminal-mes
imp = []
for (p, term), g in df_f.groupby(["Periodo", "Terminal"]):
    rai_r = g["Monto Real"].sum(min_count=1)
    rai_p = g["Monto Presupuesto"].sum(min_count=1)
    imp.append((p, term, "Administracion y Finanzas", "8101",
                -max(rai_r, 0) * 0.27 if pd.notna(rai_r) else None,
                -max(rai_p, 0) * 0.27 if pd.notna(rai_p) else None))
df_f = pd.concat([df_f, pd.DataFrame(imp, columns=df_f.columns)], ignore_index=True)
df_f["Fecha"] = df_f["Periodo"].apply(bom)
df_f["Nombre Cuenta"] = df_f["Cuenta"].map(lambda c: CUENTAS[c][0])
df_f["Grupo EERR"] = df_f["Cuenta"].map(lambda c: CUENTAS[c][1])
df_f["Orden Grupo"] = df_f["Cuenta"].map(lambda c: CUENTAS[c][2])
df_f["Monto Real"] = df_f["Monto Real"].round()
df_f["Monto Presupuesto"] = df_f["Monto Presupuesto"].round()
df_f = df_f[["Fecha", "Terminal", "Centro de Costo", "Cuenta", "Nombre Cuenta", "Grupo EERR", "Orden Grupo", "Monto Real", "Monto Presupuesto"]]

# ---------------------------------------------------------------- tesoreria
proveedores = [
    ("Estiba y Desestiba del Sur Ltda.", "5104"), ("Combustibles del Sur S.A.", "5102"), ("Distribuidora Electrica Los Lagos", "5102"),
    ("Gruas y Equipos Patagonia SpA", "5103"), ("Servicio Tecnico Gruas Portuarias SpA", "5103"), ("Seguros Generales Austral S.A.", "5105"),
    ("BioSafe Aquaculture SpA", "5106"), ("Consultores Portuarios Asociados", "6102"), ("TI Partners Chile SpA", "6103"),
    ("Servicios Generales Chinquihue", "6105"),
]
tes = []
for r in df_v.itertuples():
    venc = r.Fecha + dt.timedelta(days=r._16)
    atraso = max(-5, int(random.gauss(r._17, max(3, r._17 * 0.6))))
    pago = venc + dt.timedelta(days=atraso)
    if r.Cliente == "Constructora Patagonia Norte S.A." and r.Fecha >= dt.date(2026, 3, 1):
        pago = dt.date(2027, 6, 1)  # cliente moroso
    pagado = pago <= CORTE
    tes.append({"Tipo": "Por cobrar", "Contraparte": r.Cliente, "Segmento": r._5, "N Documento": r._1, "Terminal": r.Terminal,
                "Fecha Emision": r.Fecha, "Fecha Vencimiento": venc, "Fecha Pago": pago if pagado else None,
                "Monto": r._14, "Saldo Pendiente": 0 if pagado else r._14})
nfp = 70000
for row in df_f[(df_f["Monto Real"].notna()) & (df_f["Cuenta"].isin([c for _, c in proveedores]))].itertuples():
    provs = [p for p, c in proveedores if c == row.Cuenta]
    for pv in provs:
        monto = round(-row._8 / len(provs) * 1.19)
        if monto <= 0:
            continue
        nfp += 1
        emi = row.Fecha + dt.timedelta(days=random.randint(3, 25))
        venc = emi + dt.timedelta(days=30)
        pago = venc + dt.timedelta(days=int(random.gauss(-2, 4)))
        pagado = pago <= CORTE
        tes.append({"Tipo": "Por pagar", "Contraparte": pv, "Segmento": "Proveedor", "N Documento": f"FC-{nfp}", "Terminal": row.Terminal,
                    "Fecha Emision": emi, "Fecha Vencimiento": venc, "Fecha Pago": pago if pagado else None,
                    "Monto": monto, "Saldo Pendiente": 0 if pagado else monto})
df_t = pd.DataFrame(tes)
df_t = df_t[df_t["Fecha Emision"] <= CORTE]
df_t["Estado"] = df_t["Saldo Pendiente"].apply(lambda s: "Abierto" if s > 0 else "Pagado")

def tramo(r):
    if r["Saldo Pendiente"] <= 0:
        return "Pagado"
    d = (CORTE - r["Fecha Vencimiento"]).days
    if d <= 0: return "1. Por vencer"
    if d <= 30: return "2. 1-30 dias"
    if d <= 60: return "3. 31-60 dias"
    if d <= 90: return "4. 61-90 dias"
    return "5. +90 dias"
df_t["Tramo Aging"] = df_t.apply(tramo, axis=1)
df_t["Dias Vencido"] = df_t.apply(lambda r: max(0, (CORTE - r["Fecha Vencimiento"]).days) if r["Saldo Pendiente"] > 0 else 0, axis=1)
df_t["Dias de Pago"] = df_t.apply(lambda r: (r["Fecha Pago"] - r["Fecha Emision"]).days if r["Fecha Pago"] else None, axis=1)
df_t["Fecha Corte"] = CORTE

# ---------------------------------------------------------------- flujo de caja
fc = []
df_t["_mp"] = pd.to_datetime(df_t["Fecha Pago"]).dt.to_period("M")
cobros = df_t[df_t["Tipo"] == "Por cobrar"].groupby("_mp")["Monto"].sum()
pagos = df_t[df_t["Tipo"] == "Por pagar"].groupby("_mp")["Monto"].sum()
gl = df_f.assign(P=pd.to_datetime(df_f["Fecha"]).dt.to_period("M"))
remun = -gl[gl["Cuenta"].isin(["5101", "6101"])].groupby("P")["Monto Real"].sum()
saldo = 6_300_000_000
for p in MESES:
    items = [
        ("Operacional", "Cobranza a clientes", cobros.get(p, 0)),
        ("Operacional", "Pago a proveedores", -pagos.get(p, 0)),
        ("Operacional", "Remuneraciones", -remun.get(p, 0)),
        ("Operacional", "IVA e impuestos", -cobros.get(p, 0) * 0.09 - 200_000_000),
        ("Inversion", "Capex infraestructura portuaria", -(900_000_000 if p.month in (3, 9) else 250_000_000) * random.uniform(.8, 1.2)),
        ("Financiamiento", "Servicio de deuda", -310_000_000),
    ]
    if p == pd.Period("2025-06", "M"):
        items.append(("Financiamiento", "Credito bancario", 3_500_000_000))
    if pd.Period("2025-07", "M") <= p <= pd.Period("2025-12", "M"):
        items.append(("Inversion", "Ampliacion muelle Chacabuco", -520_000_000 * random.uniform(.9, 1.1)))
    if p.month == 5:
        items.append(("Financiamiento", "Dividendos", -2_900_000_000 if p.year == 2024 else -3_200_000_000))
    for cat, conc, m in items:
        fc.append({"Fecha": bom(p), "Tipo": "Real", "Actividad": cat, "Concepto": conc, "Monto": round(m)})
        saldo += m
    fc.append({"Fecha": bom(p), "Tipo": "Real", "Actividad": "Saldo", "Concepto": "Saldo final de caja", "Monto": round(saldo)})
# proyeccion: CxC abiertas por vencimiento (probabilidad de cobro), CxP abiertas, + presupuesto
abiertas = df_t[df_t["Saldo Pendiente"] > 0].copy()
abiertas["_mv"] = pd.to_datetime(abiertas["Fecha Vencimiento"]).dt.to_period("M")
gp = gl.groupby("P")["Monto Presupuesto"]
for i, p in enumerate(MESES_PROY):
    ppto_ing = gl[(gl["P"] == p) & (gl["Cuenta"].str.startswith("41"))]["Monto Presupuesto"].sum() if p.year == 2026 else \
        gl[(gl["P"] == pd.Period(f"2026-{p.month:02d}", "M")) & (gl["Cuenta"].str.startswith("41"))]["Monto Presupuesto"].sum() * 1.06
    cx = abiertas[(abiertas["Tipo"] == "Por cobrar") & ((abiertas["_mv"] == p) | ((i == 0) & (abiertas["_mv"] < p)))]["Saldo Pendiente"].sum() * (0.85 if i == 0 else 1)
    cp = abiertas[(abiertas["Tipo"] == "Por pagar") & ((abiertas["_mv"] == p) | ((i == 0) & (abiertas["_mv"] < p)))]["Saldo Pendiente"].sum()
    cobr = cx + ppto_ing * 1.19 * (0.35 if i == 0 else 0.7 if i == 1 else 0.98)
    pag = cp + ppto_ing * 0.33 * (0.4 if i == 0 else 1)
    items = [
        ("Operacional", "Cobranza a clientes", cobr),
        ("Operacional", "Pago a proveedores", -pag),
        ("Operacional", "Remuneraciones", -ppto_ing * 0.21),
        ("Operacional", "IVA e impuestos", -cobr * 0.09 - 210_000_000),
        ("Inversion", "Capex infraestructura portuaria", -(1_400_000_000 if p == pd.Period("2026-11", "M") else 900_000_000 if p.month == 3 else 260_000_000)),
        ("Financiamiento", "Servicio de deuda", -365_000_000),
    ]
    for cat, conc, m in items:
        fc.append({"Fecha": bom(p), "Tipo": "Proyectado", "Actividad": cat, "Concepto": conc, "Monto": round(m)})
        saldo += m
    fc.append({"Fecha": bom(p), "Tipo": "Proyectado", "Actividad": "Saldo", "Concepto": "Saldo final de caja", "Monto": round(saldo)})
df_c = pd.DataFrame(fc)

# ---------------------------------------------------------------- balance
bal = []
gl_cum = gl.groupby("P")["Monto Real"].sum().cumsum()
cxc_hist, cxp_hist = {}, {}
for p in MESES:
    fin_m = eom(p)
    t = df_t[(df_t["Fecha Emision"] <= fin_m)]
    abierta = t[(t["Fecha Pago"].isna()) | (pd.to_datetime(t["Fecha Pago"]).dt.date > fin_m)]
    cxc_hist[p] = abierta[abierta["Tipo"] == "Por cobrar"]["Monto"].sum()
    cxp_hist[p] = abierta[abierta["Tipo"] == "Por pagar"]["Monto"].sum()
saldos_caja = df_c[(df_c["Concepto"] == "Saldo final de caja") & (df_c["Tipo"] == "Real")].set_index("Fecha")["Monto"]
for i, p in enumerate(MESES):
    caja = saldos_caja.get(bom(p), 0)
    ppe = 98_000_000_000 + 1_100_000_000 * i
    deuda = 27_000_000_000 - 230_000_000 * i + (3_500_000_000 if p >= pd.Period("2025-06", "M") else 0)
    inv = 1_150_000_000 + 25_000_000 * i
    activos = [("Activo corriente", "Efectivo y equivalentes", caja), ("Activo corriente", "Deudores comerciales", cxc_hist[p]),
               ("Activo corriente", "Inventarios", inv), ("Activo no corriente", "Propiedades, planta y equipo", ppe),
               ("Activo no corriente", "Activos por derecho de uso", 6_400_000_000)]
    pasivos = [("Pasivo corriente", "Cuentas por pagar comerciales", cxp_hist[p]), ("Pasivo corriente", "Prestamos corto plazo", deuda * 0.15),
               ("Pasivo no corriente", "Prestamos largo plazo", deuda * 0.85), ("Pasivo no corriente", "Pasivos por arrendamiento", 5_900_000_000)]
    ta = sum(x[2] for x in activos)
    tp = sum(x[2] for x in pasivos)
    pat = [("Patrimonio", "Capital pagado", 52_000_000_000), ("Patrimonio", "Resultados acumulados", ta - tp - 52_000_000_000)]
    for clase, cta, m in activos:
        bal.append({"Fecha": bom(p), "Seccion": "Activos", "Clase": clase, "Partida": cta, "Saldo": round(m)})
    for clase, cta, m in pasivos + pat:
        bal.append({"Fecha": bom(p), "Seccion": "Pasivos y Patrimonio", "Clase": clase, "Partida": cta, "Saldo": round(m)})
df_b = pd.DataFrame(bal)

# ---------------------------------------------------------------- inventario
ITEMS = [
    ("REP-0101", "Repuestos gruas moviles", "Kit sellos hidraulicos Liebherr LHM", "Unidad", 2_850_000, 6, 2),
    ("REP-0102", "Repuestos gruas moviles", "Cable de acero 28mm (rollo 500m)", "Rollo", 9_400_000, 2, 1),
    ("REP-0103", "Repuestos gruas moviles", "Filtro hidraulico alta presion", "Unidad", 185_000, 40, 12),
    ("REP-0201", "Repuestos equipos portuarios", "Neumatico grua horquilla 18.00-25", "Unidad", 3_200_000, 8, 2),
    ("REP-0202", "Repuestos equipos portuarios", "Bateria traccion reach stacker", "Unidad", 6_700_000, 3, 1),
    ("REP-0203", "Repuestos equipos portuarios", "Spreader twistlock set", "Set", 1_450_000, 6, 2),
    ("COM-0301", "Combustibles y lubricantes", "Petroleo diesel (m3)", "m3", 980_000, 120, 70),
    ("COM-0302", "Combustibles y lubricantes", "Aceite hidraulico ISO 46 (tambor)", "Tambor", 420_000, 30, 8),
    ("COM-0303", "Combustibles y lubricantes", "Grasa multiproposito (balde)", "Balde", 95_000, 60, 15),
    ("BIO-0401", "Insumos de bioseguridad", "Desinfectante virucida (bidon 20L)", "Bidon", 145_000, 180, 70),
    ("BIO-0402", "Insumos de bioseguridad", "Pediluvios y arcos sanitarios - repuesto", "Unidad", 320_000, 20, 4),
    ("BIO-0403", "Insumos de bioseguridad", "Kit contencion derrames", "Kit", 260_000, 25, 5),
    ("MAN-0501", "Materiales de mantencion", "Defensas de muelle (fender) D500", "Unidad", 7_800_000, 4, 1),
    ("MAN-0502", "Materiales de mantencion", "Pintura epoxica marina (galon)", "Galon", 68_000, 200, 50),
    ("MAN-0503", "Materiales de mantencion", "Pernos galvanizados M24 (caja)", "Caja", 115_000, 50, 10),
    ("EPP-0601", "Elementos de proteccion personal", "Chaleco salvavidas certificado", "Unidad", 54_000, 120, 30),
    ("EPP-0602", "Elementos de proteccion personal", "Traje termico de trabajo", "Unidad", 89_000, 90, 25),
    ("EPP-0603", "Elementos de proteccion personal", "Casco con barbiquejo", "Unidad", 21_000, 150, 30),
]
BODEGAS = {"Puerto Montt": "Bodega Central Chinquihue", "Puerto Chacabuco": "Bodega Chacabuco"}
inv = []
for term, bod in BODEGAS.items():
    esc = 1.0 if term == "Puerto Montt" else 0.45
    for it in ITEMS:
        cod, cat, desc, uni, cu, stock_obj, consumo = it
        stock = stock_obj * esc * 1.2
        for p in pd.period_range("2025-01", "2026-09", freq="M"):
            cons = max(0, consumo * esc * random.uniform(0.7, 1.3) * (1.6 if cod.startswith("REP-01") and p.year == 2026 and p.month in (4, 5, 6, 7) else 1))
            compra = 0
            if stock - cons < stock_obj * esc * 0.5:
                compra = stock_obj * esc * random.uniform(0.9, 1.3)
            if cod in ("REP-0102", "MAN-0501") and term == "Puerto Chacabuco" and p >= pd.Period("2026-07", "M"):
                compra = 0  # quiebre de stock en curso
            stock = max(0, stock - cons + compra)
            minimo = stock_obj * esc * 0.4
            inv.append({"Fecha": bom(p), "Terminal": term, "Bodega": bod, "Codigo Item": cod, "Categoria": cat, "Descripcion": desc,
                        "Unidad": uni, "Stock": round(stock, 1), "Stock Minimo": round(minimo, 1), "Consumo Mes": round(cons, 1),
                        "Compras Mes": round(compra, 1), "Costo Unitario": round(cu * (1 + 0.004 * len(inv) / 1000)),
                        "Valor Stock": round(stock * cu), "Consumo Valorizado": round(cons * cu)})
df_i = pd.DataFrame(inv)
df_i["Cobertura Dias"] = (df_i["Stock"] / df_i["Consumo Mes"].replace(0, pd.NA) * 30).round(0)
df_i["Bajo Minimo"] = df_i["Stock"] < df_i["Stock Minimo"]

# ---------------------------------------------------------------- salida
df_v = df_v.drop(columns=["_plazo", "_atraso"])
df_t = df_t.drop(columns=["_mp"])

# columnas auxiliares para dashboards (montos en millones de CLP)
MM = 1_000_000
def anio(s): return pd.to_datetime(s).dt.year.astype(str)
df_v["Año"] = anio(df_v["Fecha"]); df_v["Venta MM$"] = df_v["Monto Neto"] / MM
df_f["Año"] = anio(df_f["Fecha"])
df_f["Mes Cerrado"] = df_f["Fecha"].apply(lambda d: "Sí" if d <= CORTE else "No")
df_f["Grupo EERR"] = df_f["Orden Grupo"].astype(str) + ". " + df_f["Grupo EERR"]
df_f["Real MM$"] = df_f["Monto Real"] / MM; df_f["Ppto MM$"] = df_f["Monto Presupuesto"] / MM
df_b["Saldo MM$"] = df_b["Saldo"] / MM
df_b["Último Mes"] = (df_b["Fecha"] == df_b["Fecha"].max()).map({True: "Sí", False: "No"})
df_t["Saldo MM$"] = df_t["Saldo Pendiente"] / MM; df_t["Monto MM$"] = df_t["Monto"] / MM
df_c["Monto MM$"] = df_c["Monto"] / MM; df_c["Año"] = anio(df_c["Fecha"])
df_c["Período"] = pd.to_datetime(df_c["Fecha"]).dt.strftime("%Y-%m") + df_c["Tipo"].map({"Real": "", "Proyectado": " (P)"})
df_c["Ventana"] = df_c["Fecha"].apply(lambda d: "Sí" if d >= dt.date(2026, 7, 1) else "No")
df_i["Valor Stock MM$"] = df_i["Valor Stock"] / MM; df_i["Consumo MM$"] = df_i["Consumo Valorizado"] / MM
df_i["Último Mes"] = (df_i["Fecha"] == df_i["Fecha"].max()).map({True: "Sí", False: "No"})
df_i["Alerta"] = df_i.apply(lambda r: "Bajo minimo" if r["Bajo Minimo"] else ("Cobertura < 45 dias" if pd.notna(r["Cobertura Dias"]) and r["Cobertura Dias"] < 45 else "OK"), axis=1)
df_i["Bajo Minimo"] = df_i["Bajo Minimo"].map({True: "Sí", False: "No"})
import re
ACENTOS = {
    "Linea": "Línea", "Emision": "Emisión", "Dias": "Días", "dias": "días", "explotacion": "explotación",
    "administracion": "administración", "Administracion": "Administración", "Depreciacion": "Depreciación",
    "amortizacion": "amortización", "Mantencion": "Mantención", "mantencion": "mantención", "Acuicolas": "Acuícolas",
    "acuicolas": "acuícolas", "acuicola": "acuícola", "Acuicola": "Acuícola", "Inversion": "Inversión",
    "Ampliacion": "Ampliación", "Credito": "Crédito", "energia": "energía", "Tecnologia": "Tecnología",
    "Asesorias": "Asesorías", "proteccion": "protección", "Nutricion": "Nutrición", "Chiloe": "Chiloé",
    "Aysen": "Aysén", "Logistica": "Logística", "Maritimos": "Marítimos", "Codigo": "Código",
    "Descripcion": "Descripción", "Categoria": "Categoría", "Seccion": "Sección", "Minimo": "Mínimo", "minimo": "mínimo",
    "Petroleo": "Petróleo", "hidraulico": "hidráulico", "hidraulicos": "hidráulicos", "dia": "día", "epoxica": "epóxica", "multiproposito": "multipropósito",
    "Bateria": "Batería", "traccion": "tracción", "Neumatico": "Neumático", "termico": "térmico",
    "contencion": "contención", "Bidon": "Bidón", "Gruas": "Grúas", "gruas": "grúas", "grua": "grúa",
    "moviles": "móviles", "Munoz": "Muñoz", "Oyarzun": "Oyarzún", "Saez": "Sáez", "Tecnico": "Técnico",
    "Electrica": "Eléctrica", "Reloncavi": "Reloncaví", "Nutricion": "Nutrición", "Periodo": "Período", "Prestamos": "Préstamos", "Item": "Ítem",
}
RX = re.compile(r"\b(" + "|".join(sorted(ACENTOS, key=len, reverse=True)) + r")\b")
def fix(x):
    return RX.sub(lambda m: ACENTOS[m.group(1)], x) if isinstance(x, str) else x
def fix_df(d):
    d = d.rename(columns=lambda c: fix(c).replace("N Factura", "N° Factura").replace("N Documento", "N° Documento"))
    for c in d.columns:
        if pd.api.types.is_object_dtype(d[c]) or pd.api.types.is_string_dtype(d[c]):
            d[c] = d[c].map(fix)
    return d
df_v, df_f, df_b, df_t, df_c, df_i = (fix_df(x) for x in (df_v, df_f, df_b, df_t, df_c, df_i))
TABLAS = {"OXX_Ventas": df_v, "OXX_Finanzas": df_f, "OXX_Balance": df_b, "OXX_Tesoreria": df_t, "OXX_FlujoCaja": df_c, "OXX_Inventario": df_i}
for n, d in TABLAS.items():
    d.to_csv(OUT / f"{n}.csv", index=False, encoding="utf-8-sig")
    print(f"{n}: {len(d):,} filas")
pd.to_pickle(TABLAS, OUT / "tablas.pkl")
