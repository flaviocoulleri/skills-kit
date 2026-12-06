#!/usr/bin/env python3
"""Genera, de un solo shot, los .field-meta.xml de una tanda de campos de demo
mas el Permission Set con la FLS. Salida lista para `sf project deploy start`.

    python build_fields.py spec.json

spec.json:
{
  "permission_set": "PC_Demos_Campos",
  "permission_set_label": "PC Demos Campos",
  "source_dir": "force-app/main/default",
  "existing_permset": "force-app/main/default/permissionsets/PC_Demos_Campos.permissionset-meta.xml",
  "fields": [
    {"label": "Marca trade-in", "api_name": "Marca_trade_in__c",
     "object": "Lead", "type": "Text", "length": 255},
    {"label": "Kilometraje", "api_name": "Kilometraje__c",
     "object": "Lead", "type": "Number", "precision": 18, "scale": 0}
  ]
}

- "existing_permset" es opcional: si el Permission Set ya existe en el org,
  hace `sf project retrieve` primero y pasa aca la ruta del archivo recuperado;
  el script hace la UNION de fieldPermissions, no lo reemplaza.
- Tipos y elementos por tipo: ../references/field-types.md
"""
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

NS = "http://soap.sforce.com/2006/04/metadata"
HEADER = '<?xml version="1.0" encoding="UTF-8"?>\n'
ET.register_namespace("", NS)


def _esc(v):
    return html.escape(str(v), quote=False)


def field_xml(f):
    t = f["type"]
    out = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<CustomField xmlns="{NS}">',
        f'    <fullName>{f["api_name"]}</fullName>',
        f'    <label>{_esc(f["label"])}</label>',
        f'    <type>{t}</type>',
    ]
    if f.get("description"):
        out.append(f'    <description>{_esc(f["description"])}</description>')
    if f.get("help_text"):
        out.append(f'    <inlineHelpText>{_esc(f["help_text"])}</inlineHelpText>')

    if t in ("Text", "EncryptedText"):
        out.append(f'    <length>{f.get("length", 255)}</length>')
    elif t == "LongTextArea":
        out.append(f'    <length>{f.get("length", 32768)}</length>')
        out.append(f'    <visibleLines>{f.get("visible_lines", 5)}</visibleLines>')
    elif t == "MultiselectPicklist":
        out.append(f'    <visibleLines>{f.get("visible_lines", 4)}</visibleLines>')
    elif t in ("Number", "Currency", "Percent"):
        out.append(f'    <precision>{f.get("precision", 18)}</precision>')
        default_scale = 2 if t == "Currency" else 0
        out.append(f'    <scale>{f.get("scale", default_scale)}</scale>')
    elif t == "Checkbox":
        out.append(f'    <defaultValue>{str(f.get("default", False)).lower()}</defaultValue>')
    elif t in ("Lookup", "MasterDetail"):
        out.append(f'    <referenceTo>{f["reference_to"]}</referenceTo>')
        out.append(f'    <relationshipLabel>{_esc(f.get("relationship_label", f["label"]))}</relationshipLabel>')
        rel = f.get("relationship_name") or re.sub(r"__c$", "", f["api_name"])
        out.append(f'    <relationshipName>{rel}</relationshipName>')
        if t == "Lookup":
            out.append(f'    <deleteConstraint>{f.get("delete_constraint", "SetNull")}</deleteConstraint>')

    if t in ("Picklist", "MultiselectPicklist"):
        out.append('    <valueSet>')
        out.append('        <valueSetDefinition>')
        out.append(f'            <sorted>{str(f.get("sorted", False)).lower()}</sorted>')
        for v in f.get("values", []):
            out.append('            <value>')
            out.append(f'                <fullName>{_esc(v)}</fullName>')
            out.append(f'                <label>{_esc(v)}</label>')
            out.append('                <default>false</default>')
            out.append('            </value>')
        out.append('        </valueSetDefinition>')
        out.append('    </valueSet>')

    if f.get("formula"):
        out.append(f'    <formula>{_esc(f["formula"])}</formula>')
        out.append(f'    <formulaTreatBlanksAs>{f.get("formula_blanks", "BlankAsZero")}</formulaTreatBlanksAs>')

    if f.get("required"):
        out.append('    <required>true</required>')
    if f.get("unique"):
        out.append('    <unique>true</unique>')
    if f.get("external_id"):
        out.append('    <externalId>true</externalId>')

    out.append('</CustomField>\n')
    return "\n".join(out)


def build_permset(spec):
    name = spec["permission_set"]
    label = spec.get("permission_set_label", name.replace("_", " "))
    existing = spec.get("existing_permset")

    if existing and os.path.exists(existing):
        tree = ET.parse(existing)
        root = tree.getroot()
    else:
        root = ET.Element(f"{{{NS}}}PermissionSet")
        ET.SubElement(root, f"{{{NS}}}label").text = label
        ET.SubElement(root, f"{{{NS}}}hasActivationRequired").text = "false"

    have = {fp.findtext(f"{{{NS}}}field") for fp in root.findall(f"{{{NS}}}fieldPermissions")}
    added = 0
    for f in sorted(spec["fields"], key=lambda x: (x["object"], x["api_name"])):
        if f.get("required"):
            continue  # los required no admiten FLS explicita
        ref = f'{f["object"]}.{f["api_name"]}'
        if ref in have:
            continue
        fp = ET.SubElement(root, f"{{{NS}}}fieldPermissions")
        ET.SubElement(fp, f"{{{NS}}}field").text = ref
        ET.SubElement(fp, f"{{{NS}}}editable").text = "true"
        ET.SubElement(fp, f"{{{NS}}}readable").text = "true"
        have.add(ref)
        added += 1

    ET.indent(root, space="    ")
    return HEADER + ET.tostring(root, encoding="unicode") + "\n", added


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 1
    spec = json.load(open(argv[0], encoding="utf-8"))
    base = spec.get("source_dir", "force-app/main/default")

    wrote = []
    for f in spec["fields"]:
        d = os.path.join(base, "objects", f["object"], "fields")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, f'{f["api_name"]}.field-meta.xml')
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(field_xml(f))
        wrote.append(p)

    ps_xml, added = build_permset(spec)
    ps_dir = os.path.join(base, "permissionsets")
    os.makedirs(ps_dir, exist_ok=True)
    ps_path = os.path.join(ps_dir, f'{spec["permission_set"]}.permissionset-meta.xml')
    with open(ps_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(ps_xml)
    wrote.append(ps_path)

    for p in wrote:
        print("wrote", p)
    print(
        f"\n{len(spec['fields'])} campo(s) + Permission Set "
        f"'{spec['permission_set']}' (+{added} fieldPermissions).\n"
        f"Siguiente: sf project deploy start --source-dir {base} --dry-run"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
