# -*- coding: utf-8 -*-
"""Motor para generar un .twbx de Tableau (hojas + dashboards) escribiendo el XML a mano.

No requiere Tableau Desktop. Cada fuente de datos es un .hyper de una sola tabla (Extract.Extract)
que se empaqueta dentro del .twbx. Uso tipico desde un "spec" del proyecto:

    import sys; sys.path.insert(0, r"~/.claude/skills/pc-demos-tableau-cloud/scripts")
    from twbx_builder import *
    wb = Workbook(tablas, data_dir, brand=Brand(navy="#001324", accent="#14a3a8", logo="assets/logo.png"))
    V = wb.datasource("OXX_Ventas", "Ventas")
    V.calc("Facturas", "COUNTD([N° Factura])")
    wb.sheet(KPI("VEN Facturas", V, "Facturas emitidas", "Facturas"))
    wb.dashboard("Ventas", "Ventas", "subtitulo", [Zone("sheet", 15, 74, 200, 110, sheet="VEN Facturas")])
    wb.save("Demo.twbx")

Coordenadas de Zone en pixeles sobre un lienzo fijo (W x H, por defecto 1400 x 900). La cabecera
ocupa y=0..64, el contenido empieza en y=74. Ver references/twb-xml-gotchas.md antes de tocar el XML.
"""
import hashlib, re, uuid, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd

__all__ = ["Workbook", "Brand", "DS", "F", "Sheet", "Flt", "Zone", "KPI"]

USER_NS = "http://www.tableausoftware.com/xml/user"
ET.register_namespace("user", USER_NS)
U = lambda k: f"{{{USER_NS}}}{k}"
NL = "Æ"  # marcador de salto de linea dentro de formatted-text (se reemplaza por &#10;)
MEASURE_NAMES = "[:Measure Names]"
DERIV = {"none": "None", "sum": "Sum", "avg": "Avg", "usr": "User", "tmn": "Month-Trunc", "yr": "Year",
         "ctd": "CountD", "max": "Max", "min": "Min"}


class Brand:
    def __init__(self, navy="#001324", accent="#14a3a8", blue="#0b4f8a", grey="#8a96a3", logo=None,
                 subtitle_color="#9fb3c8", width=1400, height=900):
        self.navy, self.accent, self.blue, self.grey = navy, accent, blue, grey
        self.logo, self.subtitle_color, self.W, self.H = logo, subtitle_color, width, height


def q(s):
    return f'"{s}"'


def _id(prefix, key, n=28):
    return prefix + hashlib.md5(key.encode()).hexdigest()[:n]


def col_type(s: pd.Series):
    """-> (datatype tableau, role, type, remote-type hyper, agregacion por defecto)"""
    v = s.dropna()
    if pd.api.types.is_bool_dtype(s):
        return "boolean", "dimension", "nominal", "11", "Count"
    if pd.api.types.is_integer_dtype(s):
        return "integer", "measure", "quantitative", "20", "Sum"
    if pd.api.types.is_float_dtype(s):
        return "real", "measure", "quantitative", "5", "Sum"
    if len(v) and hasattr(v.iloc[0], "year") and not isinstance(v.iloc[0], str):
        return "date", "dimension", "ordinal", "7", "Year"
    if len(v) and isinstance(v.iloc[0], (int, float)):
        return "real", "measure", "quantitative", "5", "Sum"
    return "string", "dimension", "nominal", "129", "Count"


def sub(parent, tag, attrib=None, text=None, **kw):
    a = dict(attrib or {})
    a.update({k.replace("__", "-"): str(v) for k, v in kw.items()})
    e = ET.SubElement(parent, tag, a)
    if text is not None:
        e.text = text
    return e


# ------------------------------------------------------------------ fuentes de datos
class DS:
    def __init__(self, key, caption, df: pd.DataFrame, types_override=None):
        self.key, self.caption, self.name = key, caption, _id("federated.", key)
        self.cols = {c: col_type(df[c]) for c in df.columns}
        self.cols.update(types_override or {})
        self.calcs = {}     # caption -> (nombre interno, formula, datatype, formato)
        self.formats = {}   # columna base -> formato por defecto
        self.palettes = {}  # campo dimension -> {valor: color}

    def calc(self, caption, formula, fmt="n#,##0", datatype="real"):
        """Campo calculado AGREGADO (usar SUM/COUNTD/AVG dentro). Se referencia con F(ds, caption, 'usr')."""
        name = f"Calculation_{int(hashlib.md5((self.key + caption).encode()).hexdigest()[:12], 16)}"
        self.calcs[caption] = (name, formula, datatype, fmt)
        return caption

    def is_calc(self, f):
        return f in self.calcs


class F:
    """Campo en una hoja. d: none (dimension) | sum | avg | ctd | max | min | usr (calculo agregado) |
    tmn (mes continuo de una fecha) | yr (anio discreto)."""
    def __init__(self, ds, field, d="none"):
        if field not in ds.cols and not ds.is_calc(field):
            raise KeyError(f"{field!r} no existe en {ds.key}")
        self.ds, self.field, self.d = ds, field, d

    @property
    def internal(self):
        return self.ds.calcs[self.field][0] if self.ds.is_calc(self.field) else self.field

    @property
    def suffix(self):
        if self.d == "none":
            return "qk" if self.ds.cols.get(self.field, ("string",))[0] in ("integer", "real") else "nk"
        return "ok" if self.d == "yr" else "qk"

    @property
    def inst(self):
        return f"[{self.d}:{self.internal}:{self.suffix}]"

    @property
    def ref(self):
        return f"[{self.ds.name}].{self.inst}"

    @property
    def itype(self):
        return {"nk": "nominal", "ok": "ordinal", "qk": "quantitative"}[self.suffix]


class Flt:
    """Filtro categorico. kind: include | exclude | all. group: entero compartido entre hojas para que un
    filtro rapido del dashboard las controle a todas (filter-group)."""
    def __init__(self, f: F, kind="include", members=(), group=None):
        self.f, self.kind, self.members, self.group = f, kind, list(members), group


class Sheet:
    """rows/cols: lista de F, o 'MV' (Measure Values) / 'MN' (Measure Names). color: F o 'MN'.
    measure_values: lista de F que entran en Measure Values (tabla de texto o linea multi-medida).
    sort: (F dimension, F medida, 'ASC'|'DESC')."""
    def __init__(self, name, ds, title=None, mark="Automatic", rows=None, cols=None, color=None, text=None,
                 label=None, size=None, filters=None, sort=None, mark_color=None, show_labels=False,
                 measure_values=None, kpi=None):
        self.name, self.ds, self.title, self.mark = name, ds, title or name, mark
        self.rows, self.cols = rows or [], cols or []
        self.color, self.text, self.label, self.size = color, text or [], label or [], size
        self.filters, self.sort, self.mark_color = filters or [], sort, mark_color
        self.show_labels, self.measure_values, self.kpi = show_labels, measure_values, kpi


class Zone:
    """kind: sheet (sheet=) | filter (sheet=, field=F, mode=checkdropdown|dropdown|checklist|radiolist) |
    text (text=, size=, color=). x, y, w, h en pixeles."""
    def __init__(self, kind, x, y, w, h, **kw):
        self.kind, self.x, self.y, self.w, self.h, self.kw = kind, x, y, w, h, kw


def KPI(name, ds, title, main, second=None, second_label="", filters=(), navy="#001324", grey="#8a96a3"):
    """Tarjeta KPI: numero grande + linea secundaria opcional (p.ej. % vs presupuesto)."""
    m = F(ds, main, "usr" if ds.is_calc(main) else "sum")
    s2 = F(ds, second, "usr" if ds.is_calc(second) else "sum") if second else None
    runs = [(f"<{m.ref}>", {"bold": "true", "fontcolor": navy, "fontsize": "24"})]
    if s2 is not None:
        runs += [(NL, {}), (f"{second_label}<{s2.ref}>", {"fontcolor": grey, "fontsize": "10"})]
    return Sheet(name, ds, title=title, mark="Text", text=[m] + ([s2] if s2 else []), filters=list(filters), kpi=runs)


# ------------------------------------------------------------------ workbook
class Workbook:
    def __init__(self, tablas: dict, data_dir, brand: Brand = None):
        self.tablas, self.data_dir, self.brand = tablas, Path(data_dir), brand or Brand()
        self.dss, self.sheets, self.dashes = [], [], []

    def datasource(self, key, caption, types_override=None):
        d = DS(key, caption, self.tablas[key], types_override)
        self.dss.append(d)
        return d

    def sheet(self, *sheets):
        self.sheets.extend(sheets)

    def dashboard(self, name, title, subtitle, zones, filter_fields=()):
        names = {s.name for s in self.sheets}
        for z in zones:
            if z.kind in ("sheet", "filter") and z.kw["sheet"] not in names:
                raise KeyError(f"Dashboard {name!r} referencia hoja inexistente {z.kw['sheet']!r}")
        self.dashes.append((name, title, subtitle, zones, list(filter_fields)))

    # -------------------------------------------------------------- XML
    def _column(self, parent, ds, field):
        if ds.is_calc(field):
            name, formula, dtype, fmt = ds.calcs[field]
            c = sub(parent, "column", caption=field, datatype=dtype, name=f"[{name}]", role="measure", type="quantitative")
            if fmt:
                c.set("default-format", fmt)
            sub(c, "calculation", {"class": "tableau", "formula": formula})
        else:
            dtype, role, typ, _, _ = ds.cols[field]
            c = sub(parent, "column", datatype=dtype, name=f"[{field}]", role=role, type=typ)
            if field in ds.formats:
                c.set("default-format", ds.formats[field])

    def _datasource(self, parent, ds):
        d = sub(parent, "datasource", caption=ds.caption, inline="true", name=ds.name, version="18.1")
        conn = sub(d, "connection", {"class": "federated"})
        ncs = sub(conn, "named-connections")
        hname = _id("hyper.", "h" + ds.key)
        nc = sub(ncs, "named-connection", caption=ds.key, name=hname)
        sub(nc, "connection", {"authentication": "auth-none", "author-locale": "es_CL", "class": "hyper",
                               "dbname": f"Data/Extracts/{ds.key}.hyper", "default-settings": "yes",
                               "schema": "Extract", "sslmode": "", "tablename": "Extract",
                               "username": "tableau_internal_user"})
        sub(conn, "relation", connection=hname, name="Extract", table="[Extract].[Extract]", type="table")
        mr = sub(conn, "metadata-records")
        for i, (c, (dtype, role, typ, rt, agg)) in enumerate(ds.cols.items()):
            r = sub(mr, "metadata-record", {"class": "column"})
            for tag, val in (("remote-name", c), ("remote-type", rt), ("local-name", f"[{c}]"),
                             ("parent-name", "[Extract]"), ("remote-alias", c), ("ordinal", str(i)),
                             ("local-type", dtype), ("aggregation", agg), ("contains-null", "true")):
                sub(r, tag, text=val)
        sub(d, "aliases", enabled="yes")
        for c in ds.formats:
            self._column(d, ds, c)
        for c in ds.calcs:
            self._column(d, ds, c)
        sub(d, "layout", {"dim-ordering": "alphabetic", "measure-ordering": "alphabetic", "show-structure": "true"})
        if ds.palettes:
            sr = sub(sub(d, "style"), "style-rule", element="mark")
            for field, mp in ds.palettes.items():
                enc = sub(sr, "encoding", attr="color", field=F(ds, field).inst, type="palette")
                for val, color in mp.items():
                    sub(sub(enc, "map", to=color), "bucket", text=q(val))
        sub(d, "semantic-values")

    def _deps(self, parent, ds, fields):
        dd = sub(parent, "datasource-dependencies", datasource=ds.name)
        base = []
        for f in fields:
            if f.field not in base:
                base.append(f.field)
            if ds.is_calc(f.field):  # los campos base que usa el calculo tambien deben declararse
                for ref in re.findall(r"\[([^\]]+)\]", ds.calcs[f.field][1]):
                    if ref in ds.cols and ref not in base:
                        base.append(ref)
        for b in base:
            self._column(dd, ds, b)
        for f in fields:
            sub(dd, "column-instance", column=f"[{f.internal}]", derivation=DERIV[f.d], name=f.inst, pivot="key", type=f.itype)

    @staticmethod
    def _groupfilter(parent, flt):
        lvl = flt.f.inst
        if flt.kind == "all":
            sub(parent, "groupfilter", {"function": "level-members", "level": lvl, U("ui-enumeration"): "all",
                                        U("ui-marker"): "enumerate"})
        elif flt.kind == "include":
            ui = {U("ui-domain"): "database", U("ui-enumeration"): "inclusive", U("ui-marker"): "enumerate"}
            if len(flt.members) == 1:
                sub(parent, "groupfilter", {"function": "member", "level": lvl, "member": q(flt.members[0]), **ui})
            else:
                g = sub(parent, "groupfilter", {"function": "union", **ui})
                for m in flt.members:
                    sub(g, "groupfilter", {"function": "member", "level": lvl, "member": q(m)})
        else:
            g = sub(parent, "groupfilter", {"function": "except", U("ui-domain"): "database",
                                            U("ui-enumeration"): "exclusive", U("ui-marker"): "enumerate"})
            sub(g, "groupfilter", {"function": "level-members", "level": lvl})
            u = g if len(flt.members) == 1 else sub(g, "groupfilter", {"function": "union"})
            for m in flt.members:
                sub(u, "groupfilter", {"function": "member", "level": lvl, "member": q(m)})

    @staticmethod
    def _fields(s):
        out = [it for it in s.rows + s.cols + s.text + s.label + [s.color, s.size] + [f.f for f in s.filters]
               + (s.measure_values or []) if isinstance(it, F)]
        if s.sort:
            out += [s.sort[0], s.sort[1]]
        seen, res = set(), []
        for f in out:
            if f.ref not in seen:
                seen.add(f.ref)
                res.append(f)
        return res

    def _worksheet(self, parent, s):
        ds, b = s.ds, self.brand
        mn, mv = f"[{ds.name}].{MEASURE_NAMES}", f"[{ds.name}].[Multiple Values]"
        ws = sub(parent, "worksheet", name=s.name)
        ft = sub(sub(sub(ws, "layout-options"), "title"), "formatted-text")
        sub(ft, "run", bold="true", fontcolor=b.navy, fontsize="11", text=s.title)
        table = sub(ws, "table")
        view = sub(table, "view")
        sub(sub(view, "datasources"), "datasource", caption=ds.caption, name=ds.name)
        self._deps(view, ds, self._fields(s))
        for flt in s.filters:
            a = {"class": "categorical", "column": flt.f.ref}
            if flt.group:
                a["filter-group"] = str(flt.group)
            self._groupfilter(sub(view, "filter", a), flt)
        if s.measure_values:
            g = sub(sub(view, "filter", {"class": "categorical", "column": mn}), "groupfilter",
                    {"function": "union", U("op"): "manual"})
            for m in s.measure_values:
                sub(g, "groupfilter", {"function": "member", "level": MEASURE_NAMES, "member": q(m.ref)})
        if s.sort:
            dim, meas, direction = s.sort
            sub(view, "sort", {"class": "computed", "column": dim.ref, "direction": direction, "using": meas.ref})
        if s.measure_values:
            dic = sub(sub(view, "manual-sort", column=mn, direction="ASC"), "dictionary")
            for m in s.measure_values:
                sub(dic, "bucket", text=q(m.ref))
        slices = [flt.f.ref for flt in s.filters] + ([mn] if s.measure_values else [])
        if slices:
            sl = sub(view, "slices")
            for r in dict.fromkeys(slices):
                sub(sl, "column", text=r)
        sub(view, "aggregation", value="true")
        st = sub(table, "style")
        if s.kpi:
            sub(sub(st, "style-rule", element="cell"), "format", attr="text-align", value="center")
        pane = sub(sub(table, "panes"), "pane", {"selection-relaxation-option": "selection-relaxation-allow"})
        sub(sub(pane, "view"), "breakdown", value="auto")
        sub(pane, "mark", {"class": s.mark})
        enc = sub(pane, "encodings")
        if s.color is not None:
            sub(enc, "color", column=mn if s.color == "MN" else s.color.ref)
        if s.size is not None:
            sub(enc, "size", column=s.size.ref)
        for tx in s.text + s.label:
            sub(enc, "text", column=mv if tx == "MV" else tx.ref)
        if s.kpi:
            ft = sub(sub(pane, "customized-label"), "formatted-text")
            for txt, attrs in s.kpi:
                sub(ft, "run", attrs, text=txt)
        sr = sub(sub(pane, "style"), "style-rule", element="mark")
        if s.mark_color:
            sub(sr, "format", attr="mark-color", value=s.mark_color)
        if s.show_labels:
            sub(sr, "format", attr="mark-labels-show", value="true")
            sub(sr, "format", attr="mark-labels-cull", value="true")

        def shelf(items):
            refs = [mn if it == "MN" else mv if it == "MV" else it.ref for it in items]
            return None if not refs else refs[0] if len(refs) == 1 else "(" + " / ".join(refs) + ")"
        for tag, items in (("rows", s.rows), ("cols", s.cols)):
            sub(table, tag, text=shelf(items))
        sub(ws, "simple-id", uuid="{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, s.name)).upper() + "}")

    def _zone_style(self, z, bg=None, border=False, margin=4):
        zs = sub(z, "zone-style")
        sub(zs, "format", attr="border-color", value="#e1e5ea")
        sub(zs, "format", attr="border-style", value="solid" if border else "none")
        sub(zs, "format", attr="border-width", value="1" if border else "0")
        sub(zs, "format", attr="margin", value=str(margin))
        if bg:
            sub(zs, "format", attr="background-color", value=bg)

    def _dashboard(self, parent, name, title, subtitle, zones, filter_fields):
        b = self.brand
        W, H = b.W, b.H
        px = lambda v, t: str(round(v * 100000 / t))
        db = sub(parent, "dashboard", name=name)
        sub(db, "style")
        sub(db, "size", maxheight=H, maxwidth=W, minheight=H, minwidth=W, **{"sizing-mode": "fixed"})
        if filter_fields:
            used = list(dict.fromkeys(f.ds for f in filter_fields))
            dss = sub(db, "datasources")
            for ds in used:
                sub(dss, "datasource", caption=ds.caption, name=ds.name)
            for ds in used:
                self._deps(db, ds, [f for f in filter_fields if f.ds is ds])
        root = sub(sub(db, "zones"), "zone", h="100000", id="1", type__v2="layout-basic", w="100000", x="0", y="0")
        zid = [1]

        def nid():
            zid[0] += 1
            return str(zid[0])
        self._zone_style(sub(root, "zone", h=px(64, H), id=nid(), type__v2="empty", w="100000", x="0", y="0"),
                         bg=b.navy, margin=0)
        tx = 18
        if b.logo:
            lz = sub(root, "zone", h=px(44, H), id=nid(), type__v2="bitmap", param="Image/logo.png",
                     w=px(230, W), x=px(18, W), y=px(10, H), **{"is-scaled": "1"})
            self._zone_style(lz, bg=b.navy, margin=0)
            tx = 270
        tz = sub(root, "zone", h=px(64, H), id=nid(), type__v2="text", w=px(900, W), x=px(tx, W), y="0")
        ft = sub(tz, "formatted-text")
        sub(ft, "run", bold="true", fontcolor="#ffffff", fontsize="18", text=title)
        sub(ft, "run", fontcolor=b.subtitle_color, fontsize="11", text=NL + subtitle)
        self._zone_style(tz, bg=b.navy, margin=10)
        for z in zones:
            a = dict(h=px(z.h, H), id=nid(), w=px(z.w, W), x=px(z.x, W), y=px(z.y, H))
            if z.kind == "sheet":
                self._zone_style(sub(root, "zone", name=z.kw["sheet"], **a), bg="#ffffff", border=True)
            elif z.kind == "filter":
                e = sub(root, "zone", mode=z.kw.get("mode", "checkdropdown"), name=z.kw["sheet"],
                        param=z.kw["field"].ref, type__v2="filter", values="database", **a)
                self._zone_style(e, margin=2)
            elif z.kind == "text":
                e = sub(root, "zone", type__v2="text", **a)
                sub(sub(e, "formatted-text"), "run", fontcolor=z.kw.get("color", b.grey),
                    fontsize=str(z.kw.get("size", 9)), text=z.kw["text"])
                self._zone_style(e)
        sub(db, "simple-id", uuid="{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, "db" + name)).upper() + "}")

    def to_xml(self):
        wb = ET.Element("workbook", {"locale": "es_CL", "source-build": "2024.2.0 (20242.24.0613.0835)",
                                     "source-platform": "win", "version": "18.1"})
        sub(wb, "document-format-change-manifest")
        sub(wb, "preferences")
        dss = sub(wb, "datasources")
        for d in self.dss:
            self._datasource(dss, d)
        wss = sub(wb, "worksheets")
        for s in self.sheets:
            self._worksheet(wss, s)
        dbs = sub(wb, "dashboards")
        for args in self.dashes:
            self._dashboard(dbs, *args)
        wins = sub(wb, "windows", {"source-height": "30"})
        for name, _, _, zones, _ in self.dashes:
            w = sub(wins, "window", {"class": "dashboard", "maximized": "true", "name": name})
            vps = sub(w, "viewpoints")  # obligatorio: cada hoja del dashboard necesita su viewpoint
            for sname in dict.fromkeys(z.kw["sheet"] for z in zones if z.kind == "sheet"):
                sub(sub(vps, "viewpoint", name=sname), "zoom", type="entire-view")
            sub(w, "active", id="-1")
            sub(w, "simple-id", uuid="{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, "w" + name)).upper() + "}")
        for s in self.sheets:
            w = sub(wins, "window", {"class": "worksheet", "hidden": "true", "maximized": "true", "name": s.name})
            sub(w, "cards")
            sub(w, "simple-id", uuid="{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, "w" + s.name)).upper() + "}")
        ET.indent(wb)
        xml = "<?xml version='1.0' encoding='utf-8' ?>\n" + ET.tostring(wb, encoding="unicode")
        return xml.replace(NL, "&#10;")

    def save(self, out_twbx):
        out = Path(out_twbx)
        xml = self.to_xml()
        out.with_suffix(".twb").write_text(xml, encoding="utf-8")  # copia legible para depurar
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(out.with_suffix(".twb").name, xml.encode("utf-8"))
            for d in self.dss:
                z.write(self.data_dir / f"{d.key}.hyper", f"Data/Extracts/{d.key}.hyper")
            if self.brand.logo:
                z.write(self.brand.logo, "Image/logo.png")
        print(f"{out} {out.stat().st_size // 1024} KB; {len(self.sheets)} hojas, {len(self.dashes)} dashboards")
        return out
