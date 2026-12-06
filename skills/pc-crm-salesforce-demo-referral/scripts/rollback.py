"""Deletes everything build_referral.py created, newest first.

Usage: python -I rollback.py <scenario>_ids.json [--org demos2026]

Handles the known blockers: active Promotions are deactivated first, and records that fail because of
dependents (e.g. LoyaltyProgramMember with TransactionJournals) are retried in up to 3 passes.
"""
import json, subprocess, sys

ids_path = sys.argv[1]
org = sys.argv[sys.argv.index("--org") + 1] if "--org" in sys.argv else "demos2026"
ids = list(reversed(json.load(open(ids_path, encoding="utf-8"))))
run = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True, encoding="utf-8")

for obj, rid in ids:
    if obj == "Promotion":
        run(f"sf data update record -s Promotion -i {rid} -v IsActive=false -o {org}")
for _ in range(3):
    left = []
    for obj, rid in ids:
        r = run(f"sf data delete record -s {obj} -i {rid} -o {org}")
        msg = r.stdout + r.stderr
        if r.returncode != 0 and "ENTITY_IS_DELETED" not in msg and "NOT_FOUND" not in msg:
            left.append((obj, rid))
    ids = left
    if not ids:
        break
json.dump(list(reversed(ids)), open(ids_path, "w", encoding="utf-8"), indent=1)
print("NOT DELETED:", ids if ids else "none")
