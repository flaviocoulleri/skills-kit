# -*- coding: utf-8 -*-
"""Convierte un dict {nombre: DataFrame} (pickle) en un .hyper por tabla, tabla Extract.Extract.

    python build_hyper.py <ruta/tablas.pkl> [carpeta_salida]

Requiere: pip install tableauhyperapi pandas
Fechas -> DATE, enteros -> BIG_INT, floats -> DOUBLE, bool -> BOOL, resto -> TEXT.
Columnas object con numeros y NaN se convierten a DOUBLE automaticamente.
"""
import datetime as dt, sys
from pathlib import Path
import pandas as pd
from tableauhyperapi import (HyperProcess, Telemetry, Connection, CreateMode, TableDefinition,
                             SqlType, TableName, Inserter, NULLABLE)


def sql_type(s: pd.Series):
    v = s.dropna()
    if pd.api.types.is_bool_dtype(s):
        return SqlType.bool()
    if pd.api.types.is_integer_dtype(s):
        return SqlType.big_int()
    if pd.api.types.is_float_dtype(s):
        return SqlType.double()
    if len(v) and isinstance(v.iloc[0], (dt.date, pd.Timestamp)):
        return SqlType.date()
    if len(v) and isinstance(v.iloc[0], (int, float)):
        return SqlType.double()
    return SqlType.text()


def conv(x):
    if x is None or x is pd.NA or x is pd.NaT or (isinstance(x, float) and pd.isna(x)):
        return None
    if isinstance(x, pd.Timestamp):
        return x.date()
    return x.item() if hasattr(x, "item") else x


def main(pkl, out_dir=None):
    tablas = pd.read_pickle(pkl)
    out = Path(out_dir or Path(pkl).parent)
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        for name, df in tablas.items():
            df = df.copy()
            for c in df.columns:  # object con numeros + nulos -> numerico
                if df[c].dtype == object and df[c].dropna().map(lambda x: isinstance(x, (int, float))).all() and df[c].notna().any():
                    df[c] = pd.to_numeric(df[c], errors="coerce")
            types = {c: sql_type(df[c]) for c in df.columns}
            tdef = TableDefinition(TableName("Extract", "Extract"),
                                   [TableDefinition.Column(c, t, NULLABLE) for c, t in types.items()])
            with Connection(hp.endpoint, out / f"{name}.hyper", CreateMode.CREATE_AND_REPLACE) as cx:
                cx.catalog.create_schema("Extract")
                cx.catalog.create_table(tdef)
                with Inserter(cx, tdef) as ins:
                    for row in df.itertuples(index=False):
                        vals = []
                        for c, x in zip(df.columns, row):
                            x = conv(x)
                            if x is not None and types[c] == SqlType.double():
                                x = float(x)
                            elif x is not None and types[c] == SqlType.big_int():
                                x = int(x)
                            vals.append(x)
                        ins.add_row(vals)
                    ins.execute()
            print(f"{name}.hyper  {len(df):,} filas  {len(df.columns)} columnas")


if __name__ == "__main__":
    main(*sys.argv[1:])
