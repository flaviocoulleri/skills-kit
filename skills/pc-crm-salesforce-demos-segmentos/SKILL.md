---
name: pc-crm-salesforce-demos-segmentos
description: >
  Builds Data Cloud segments on Account for demos, fully by API, end to end: creates the Account
  custom fields a segment needs (with FLS on all internal profiles), adds them to the Account Data
  Stream, creates the matching Data Model Object fields on ssot__Account__dlm, maps DLO→DMO, loads
  coherent demo values on existing Accounts, runs the stream, and creates the MarketSegment via
  the Connect API — then reports member count and the segment link. Ships two reusable scripts
  (dc_fields.py, create_segment.py) so nothing is rebuilt by hand. Use whenever the user wants a
  demo/POC Data Cloud segment, "crear un segmento", "armame segmentos para...", fields that must
  flow into Data Cloud for segmentation, or mentions Data Lake Object, Data Model Object, DLO, DMO,
  ssot__Account__dlm, MarketSegment, IncludeCriteria, Data Stream, "mapear campos en Data Cloud",
  "asignación de datos 90/420", or "campos faltantes sin mapear". Also used by
  pc-crm-salesforce-demos-marketing, which always creates a real segment per campaign.
license: MIT
metadata:
  author: ProContacto
  version: "2.0.0"
  domain: platform
  triggers: Data Cloud segment, crear segmento, segmentos de demo, Data Lake Object, Data Model Object, DLO, DMO, ssot__Account__dlm, MarketSegment, IncludeCriteria, Data Stream, mapear campo Data Cloud, asignación de datos, campos sin mapear, segmentación sobre Account
  role: expert
  scope: implementation
  output-format: execution
  related-skills: pc-crm-salesforce-field-creator, pc-crm-salesforce-demos-marketing, pc-crm-salesforce-dev-guide
---

<!-- Changelog
2.0.0 (2026-10-05): Reescritura — toda la cadena es automática por API (verificado en demos2026 creando
  120 campos, mapeando 577 campos en el DMO Account y creando 13 segmentos). Nuevos scripts
  scripts/dc_fields.py y scripts/create_segment.py (+ sfdc.py). Segmentos ahora vía
  POST /ssot/segments (EinsteinGptSegmentsUI); /sobjects/MarketSegment ya no sirve. Fase 4 deja de
  ser guiada por UI. Se suma el flujo "mapear campos faltantes de un Data Stream" y la carga de datos
  de demo. Catálogo de segmentos existentes en pc-crm-salesforce-demos-marketing/references/segment-catalog.md.
1.0.0 (2026-07-27): Primera versión (sdo-alfa). DMO field + mapping eran pasos de UI.
-->

# Salesforce Data Cloud Segment Demo Builder (Account)

Builds the chain **Account field → Data Stream/DLO → DMO field + mapping → demo data → Segment**,
all via API. Default org: `demos2026` (alias `automotive-berrios` = same org, user Matías López).
Scripts live in `scripts/` next to this file — run them with `python`, they authenticate through
the `sf` CLI alias you pass.

References: `references/data-cloud-mapping.md` (naming transform, §5.1 the verified write
endpoints) and `references/segment-criteria-schema.md` (§0 segment creation, §4.1 filter types).

## Core Workflow

### Phase 1 — Org and discovery (no questions needed)

1. Use `demos2026` unless the user names another org. Run
   `python scripts/dc_fields.py --org <alias> --fields <file> --dry-run` — it auto-discovers the
   Account CRM Data Stream, its DLO and the DLO→`ssot__Account__dlm` mapping, and tells you which
   fields already exist in CRM / DLO / DMO. If it says no Account stream exists, Data Cloud isn't
   set up there: stop and tell the user.
2. Before inventing fields, **reuse what exists**: the DMO Account in demos2026 already has ~580
   mapped fields, including 120 segmentation fields across retail, banca, seguros, telco, salud,
   educación, inmobiliaria, turismo, B2B, utilities and automotive (added 2026-10-04/05). List them
   with `GET /ssot/data-model-objects/ssot__Account__dlm?dataspace=default`. Also check
   `pc-crm-salesforce-demos-marketing/references/segment-catalog.md` for past segments to imitate.

### Phase 2 — Decide the segment(s) and any missing fields

3. If the user gave the conditions, use them. If they only gave a theme/industry ("armame
   segmentos para seguros"), **propose** 1-10 segments in a table (name + 2-4 AND conditions) using
   existing fields, and ask once for a go-ahead. Missing attributes become new fields — propose them
   in the same table with Label, API name (`Title_Case_With_Underscores`, ≤37 chars, no `__`,
   ASCII only) and type (Text/Number/Currency/Percent/Date/Checkbox/Picklist + values).
4. Prefer Picklist over free Text for categorical fields (cleaner Einstein segments); prefer
   Multi-picklist → **Text with `;`** (Multi-picklist is unverified in Data Cloud filters).

### Phase 3 — Create + map fields (only if something is missing)

5. Write the fields JSON (format in the `dc_fields.py` docstring) and run it without `--dry-run`.
   It deploys the fields, grants read/edit on every internal profile (a few licenses without
   Account fail — expected), PATCHes the Data Stream `sourceFields`, waits for ACTIVE, creates the
   DMO fields, maps them (batches of 25, falls back to one-by-one) and runs the stream. Takes
   ~3-5 min; run it in the background for big batches.
6. **Load demo values** on the existing Accounts (`/composite/sobjects` PATCH, 200 per call,
   `allOrNone:false`). Make them coherent with each other and with existing fields (e.g. VIP only
   when value is high; recency derived from `Fecha_Ultima_Compra__c`; person vs business accounts
   get different fields) and seed the RNG so reruns are stable. Fields without data ⇒ segments
   with 0 members, which is useless for a demo. Then `POST /ssot/data-streams/{id}/actions/run`.

### Phase 4 — Create the segment(s)

7. Write a spec per segment (format in `create_segment.py` docstring) and run
   `python scripts/create_segment.py --org <alias> --spec <file>` (use `--dry-run` to preview).
   The script derives the right comparison JSON from each DMO field's type, refuses duplicate
   names, creates via `POST /ssot/segments` and polls until ACTIVE, printing id, members and URL.
8. **0 members is acceptable** (user rule 2026-10-23: they fix the data later) — report it and move on. Only if a segment ends in ERROR, adjust and create a
   **new one with a different name** — these segments can't be edited or deleted via API. Tell the
   user which broken ones to delete by hand (Data Cloud → Segments).
9. Append each new segment as a row to
   `pc-crm-salesforce-demos-marketing/references/segment-catalog.md`.

### Side flow — "map the missing fields of a Data Stream" (e.g. "Se asignaron campos 90/420")

- Get the stream (`GET /ssot/data-streams/{id}`), its DLO fields, and the current mappings for the
  DMOs it feeds (`GET /ssot/data-model-object-mappings?dataspace=default&dloDeveloperName=..&dmoDeveloperName=..`).
- First map unmapped DLO fields to existing DMO fields by normalized name/label (resolve
  collisions: one source per target). Then, if the user wants all of them, create DMO fields named
  after the DLO field (truncate to 40 chars incl. `__c`) and map 1:1. Type mismatches (e.g.
  Currency→Number) are rejected — skip those and report them.

### Final Output

Close with real markdown headers (no code fence): fields created (if any), and one line per
segment — `[Name](https://{domain}/lightning/r/MarketSegment/{Id}/view): N miembros` — plus any
segment the user must delete by hand.

---

## Critical Rules

- **0 miembros justo después de `dc_fields.py`** suele ser timing: el run del stream queda `PENDING` varios minutos y el segmento cuenta antes de que lleguen los datos. Esperar `lastRunStatus=SUCCESS` (`GET /ssot/data-streams/{id}`), confirmar con `POST /ssot/query` sobre `ssot__Account__dlm` y recontar con `POST /ssot/segments/{apiName}/actions/count` — no hace falta crear un segmento nuevo (verificado 2026-10-09, Automóvil Club).
- **Scoped to `ssot__Account__dlm`.** The DLO naming transform (`Field__c` → `Field_c__c`) and
  scripts were verified on Account only; re-verify before using another DMO.
- **Currency filters use businessType `NUMBER`** — `CURRENCY` saves but ends `COUNTING_FAILED`
  (the script handles it).
- **`displayName` must be unique; POSTing an existing `developerName` silently returns the old
  segment unchanged.** Segments of type `EinsteinGptSegmentsUI` can't be PATCHed or DELETEd via API.
- **The Data Stream PATCH has no dry-run** (`?dryrun=true` is ignored) and the stream rejects any
  PATCH while `PROCESSING` — always wait for ACTIVE (the script does).
- **New fields get FLS on all internal profiles**, not a single permission set (user rule).
- **Never print raw large JSON** (`ssot/metadata`, data streams) into the conversation — save to the
  scratchpad and filter locally.
- Run `sf` through PowerShell or via the scripts (they use `shell=True`); Git Bash may not resolve
  `sf` on Windows.
