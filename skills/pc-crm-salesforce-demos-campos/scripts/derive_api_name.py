#!/usr/bin/env python3
"""Deriva el API name de un campo custom de Salesforce a partir de su label,
reproduciendo el autocompletado del asistente "Nuevo campo personalizado".

Reglas completas en ../references/api-name-rules.md:
- espacios y no-alfanumericos -> "_", repetidos colapsados
- acentos y n~ transliterados a ASCII
- se recorta "_" de las puntas
- si empieza con digito, se antepone "X"
- se conserva la capitalizacion del label
- maximo 40 caracteres (sin contar el sufijo) + sufijo "__c"

Uso:
    python derive_api_name.py "Marca trade-in"
    python derive_api_name.py "Marca trade-in" "Anio del vehiculo" "N de poliza"
"""
import re
import sys

_ACCENTS = str.maketrans(
    "ÁÉÍÓÚÜÑáéíóúüñÀÈÌÒÙàèìòùÂÊÎÔÛâêîôûÃÕãõÇç",
    "AEIOUUNaeiouunAEIOUaeiouAEIOUaeiouAOaoCc",
)

GENERIC = re.compile(
    r"(?i)^(campo\d*|test\d*|dato\d*|field\d*|aux|tmp|temp|x|prueba\d*)$"
)

RESERVED = {
    "id", "name", "type", "owner", "ownerid", "email", "phone", "fax", "title",
    "currencyisocode", "recordtypeid", "createddate", "createdbyid",
    "lastmodifieddate", "lastmodifiedbyid", "systemmodstamp", "isdeleted",
    "parentid", "lastactivitydate", "field",
}


def derive(label):
    """label:str -> {'label', 'api_name', 'base', 'warnings':[...]}"""
    warnings = []
    s = label.strip().translate(_ACCENTS)
    s = re.sub(r"[^0-9A-Za-z]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    if not s:
        s = "campo"
        warnings.append("el label no dejo ningun caracter util")
    if s[0].isdigit():
        s = "X" + s
    if len(s) > 40:
        s = s[:40].rstrip("_")
        warnings.append("truncado a 40 caracteres")
    if s.lower() in RESERVED:
        warnings.append(f"'{s}' es un nombre reservado de Salesforce - elegi otro label")
    if GENERIC.match(s):
        warnings.append(f"'{s}' es generico - poné un label descriptivo")
    return {"label": label, "api_name": s + "__c", "base": s, "warnings": warnings}


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    seen = {}
    for label in argv:
        r = derive(label)
        if r["api_name"] in seen and seen[r["api_name"]] != label:
            r["warnings"].append(
                f"colisiona con el label {seen[r['api_name']]!r} de esta misma tanda"
            )
        seen.setdefault(r["api_name"], label)
        line = f"{r['label']!r} -> {r['api_name']}"
        if r["warnings"]:
            line += "  [!] " + "; ".join(r["warnings"])
        print(line)
    # Informativo: siempre 0 salvo error de uso. Los warnings van con [!] en la salida.
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
