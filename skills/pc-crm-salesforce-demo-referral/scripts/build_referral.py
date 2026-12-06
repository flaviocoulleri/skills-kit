"""Builds a Loyalty Management "refer a friend" demo scenario in a Salesforce org.

Usage:
    python -I -u build_referral.py scenario.json [--org demos2026] [--preflight]

The scenario JSON format is documented in references/scenario-example.json (Andrómaco / Club Dermaglós).
Every created Id is appended to <scenario>_ids.json as soon as it exists, so rollback.py can always
clean up a partial run. At the end it prints the "## Label / link" block for the chat reply and
writes <scenario>_out.json.

Auth goes through `sf api request rest` (the CLI redacts tokens in `sf org display`). Bodies are sent
as ASCII JSON (\\uXXXX escapes) because the CLI reads the body file as Latin-1.
"""
import json, os, subprocess, sys, tempfile, urllib.parse, datetime as dt

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(__doc__)
SCN_PATH = args[0]
S = json.load(open(SCN_PATH, encoding="utf-8"))
ORG = S.get("org", "demos2026")
if "--org" in sys.argv:
    ORG = sys.argv[sys.argv.index("--org") + 1]
STEM = os.path.splitext(SCN_PATH)[0]
IDS_PATH, OUT_PATH = STEM + "_ids.json", STEM + "_out.json"


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding="utf-8")


def call(method, path, body=None):
    cmd = f'sf api request rest "{path}" --method {method} -o {ORG}'
    tmp = None
    if body is not None:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="ascii")
        json.dump(body, tmp, ensure_ascii=True); tmp.close()
        cmd += f' --body "@{tmp.name}"'
    r = sh(cmd)
    if tmp: os.unlink(tmp.name)
    out = r.stdout.strip()
    try:
        data = json.loads(out) if out else {}
    except Exception:
        data = None
    if r.returncode != 0 or data is None or (isinstance(data, list) and data and isinstance(data[0], dict) and "errorCode" in data[0]):
        print(f"ERROR {method} {path}: {out} {r.stderr[-500:]} | BODY: {json.dumps(body, ensure_ascii=False)}")
        raise RuntimeError("api error")
    return data


V = call("GET", "/services/data/")[-1]["url"]
INSTANCE = json.loads(sh(f"sf org display -o {ORG} --json").stdout)["result"]["instanceUrl"]
LIGHTNING = INSTANCE.replace(".my.salesforce.com", ".lightning.force.com")

created = json.load(open(IDS_PATH, encoding="utf-8")) if os.path.exists(IDS_PATH) else []
warnings = []


def save():
    json.dump(created, open(IDS_PATH, "w", encoding="utf-8"), indent=1)


def create(obj, body):
    r = call("POST", f"{V}/sobjects/{obj}/", body)
    created.append((obj, r["id"])); save()
    print(f"  + {obj} {r['id']} {body.get('Name') or body.get('LastName') or ''}")
    return r["id"]


def soft(obj, body):
    try: return create(obj, body)
    except RuntimeError: warnings.append(obj); return None


def soft_patch(obj, rid, body):
    try: call("PATCH", f"{V}/sobjects/{obj}/{rid}", body)
    except RuntimeError: warnings.append(obj + " PATCH")


def q(soql):
    return call("GET", f"{V}/query/?q=" + urllib.parse.quote(soql))["records"]


today = dt.date.fromisoformat(S["today"]) if S.get("today") else dt.date.today()
d = lambda days: (today - dt.timedelta(days=days)).isoformat()
dtm = lambda days: (today - dt.timedelta(days=days)).isoformat() + "T15:00:00.000Z"

# ---------- preflight ----------
print(f"Org {ORG} ({INSTANCE}), API {V}")
objs = {r["name"] for r in call("GET", f"{V}/sobjects/")["sobjects"]}
missing = [o for o in ("LoyaltyProgram", "Promotion", "PromotionStage", "Referral", "TransactionJournal", "VoucherDefinition") if o not in objs]
if missing:
    sys.exit(f"Loyalty/Referral Marketing no está habilitado en {ORG}: faltan {missing}")
jt = {r["Name"]: r["Id"] for r in q("SELECT Id, Name FROM JournalType")}
jst = {r["Name"]: r["Id"] for r in q("SELECT Id, Name FROM JournalSubType")}
need = ["Advocate Enrollment", "Referral Lead Creation", "Referral Signup", "Advocate Reward", "Referred Party Reward"]
if [n for n in need if n not in jst] or "Accrual" not in jt or "Referral" not in jt:
    sys.exit(f"Faltan JournalTypes/SubTypes de Referral en {ORG}: {[n for n in need if n not in jst]}")
dup = q("SELECT Id FROM LoyaltyProgram WHERE Name = '" + S["program"]["name"].replace("'", "\\'") + "'")
if dup:
    sys.exit(f"Ya existe un LoyaltyProgram '{S['program']['name']}' ({dup[0]['Id']}). Reusalo o borralo con rollback.py.")
rt = q("SELECT Id FROM RecordType WHERE SobjectType='Account' AND IsPersonType=true AND IsActive=true ORDER BY DeveloperName DESC LIMIT 1")
if not rt:
    sys.exit("La org no tiene Person Accounts activos.")
rt_pa = rt[0]["Id"]
print("Preflight OK")
if "--preflight" in sys.argv:
    sys.exit(0)

P, C, TG, VO, PR = S["program"], S["currencies"], S["tier_group"], S["voucher"], S["promotion"]
PPU = S.get("points_per_usd", 10)

print("Programas")
prog = create("LoyaltyProgram", {"Name": P["name"], "Status": "Active", "Type": "LOYALTY_PROGRAM", "SubType": "B2C", "Description": P["description"]})
RP = S["referral_program"]
refprog = create("LoyaltyProgram", {"Name": RP["name"], "Status": "Active", "Type": "REFERRAL_PROGRAM", "SubType": "B2C", "Description": RP["description"]})

print("Niveles y monedas")
# Gotcha: a Qualifying currency must be created WITH LoyaltyTierGroupId and WITHOUT ExpiryModel,
# and an Anniversary tier group needs QpResetPeriod=Years.
tg = create("LoyaltyTierGroup", {"Name": TG["name"], "LoyaltyProgramId": prog, "IsActive": True, "IsPrimary": True,
    "TierModel": "Anniversary", "TierPeriodUnit": "Months", "TierPeriodQuantity": 12, "QpResetPeriod": "Years", "QpResetFrequency": 1,
    "Description": TG.get("description", "")})
cur_q = create("LoyaltyProgramCurrency", {"Name": C["qualifying"], "LoyaltyProgramId": prog, "IsActive": True, "CurrencyType": "Qualifying", "LoyaltyTierGroupId": tg})
cur_nq = create("LoyaltyProgramCurrency", {"Name": C["redeemable"], "LoyaltyProgramId": prog, "IsActive": True, "CurrencyType": "NonQualifying",
    "IsPrimary": True, "ExpiryModel": "Activity", "ExpiryPeriodFrequency": C.get("expiry_months", 12), "ExpiryPeriodUnit": "Months"})
soft_patch("LoyaltyTierGroup", tg, {"TierAssessmentCurrencyId": cur_q})
tiers = {}
for seq, t in enumerate(TG["tiers"], 1):
    b = {"Name": t["name"], "LoyaltyTierGroupId": tg, "SequenceNumber": seq, "MinimumEligibleBalance": t["min"],
         "Color": t.get("color"), "Description": t.get("description", "")}
    if t.get("max") is not None: b["MaximumEligibleBalance"] = t["max"]
    tiers[t["name"]] = create("LoyaltyTier", b)


def tier_for(points):
    best = TG["tiers"][0]["name"]
    for t in TG["tiers"]:
        if points >= t["min"]: best = t["name"]
    return best


print("Voucher de la amiga")
vdef = create("VoucherDefinition", {"Name": VO["name"], "Type": "DiscountPercentage", "DiscountPercent": VO["percent"],
    "ExpirationType": "Period", "ExpirationPeriod": VO.get("days", 60), "ExpirationPeriodUnit": "Days",
    "EffectiveDate": d(PR.get("start_days_ago", 40)), "IsActive": True, "LoyaltyProgramId": prog,
    "CodePrefix": VO.get("prefix", "AMIGA"), "AutogeneratedCodeLength": max(8, VO.get("code_length", 8)),
    "Description": VO.get("description", "")})

print("Promoción de referidos")
# Gotcha: CreditPoints promotions can't carry DefaultVoucherDefinitionId, and the currency must belong
# to LoyaltyProgramId -> the promo lives on the loyalty program; the referral program goes in RelatedReferralProgramId.
promo = create("Promotion", {"Name": PR["name"], "DisplayName": PR.get("display_name", PR["name"]),
    "StartDate": d(PR.get("start_days_ago", 40)), "EndDate": PR.get("end_date", f"{today.year}-12-31"), "IsActive": True, "Status": "InProgress",
    "IsReferralPromotion": True, "ReferralType": "Refer Friends", "LoyaltyProgramId": prog, "RelatedReferralProgramId": refprog,
    "LoyaltyProgramCurrencyId": cur_nq, "FulfillmentAction": "CreditPoints", "TotalRewardPoints": PR["advocate_points"],
    "PromotionCode": PR["code"], "IsEnrollmentRequired": False,
    "Objective": PR.get("objective", ""), "Description": PR.get("description", ""), "TermsAndConditions": PR.get("terms", "")})
SN = PR.get("stage_names", {})
stages = {}
for seq, (typ, default, rsub, fsub) in enumerate([
        ("Promotion Launched", "Lanzamiento", None, None),
        ("Advocate Joins Promotion", "Socio se suma", "Advocate Enrollment", None),
        ("Advocate Refers Friend", "Socio invita a un amigo", "Referral Lead Creation", None),
        ("Friend Signs Up", "Amigo se registra", "Referral Signup", "Referral Signup"),
        ("Friend Completes First Purchase", "Amigo hace su primera compra", "Advocate Reward", "Referred Party Reward")], 1):
    b = {"Name": SN.get(typ, default), "PromotionId": promo, "Type": typ, "SequenceNumber": seq}
    if rsub: b["ReferrerJournalSubTypeId"] = jst[rsub]
    if fsub: b["ReferredPartyJournalSubTypeId"] = jst[fsub]
    stages[typ] = create("PromotionStage", b)

print("Productos")
prods, price, brand = {}, {}, {}
for p in S["products"]:
    ex = q(f"SELECT Id FROM Product2 WHERE ProductCode='{p['code']}' LIMIT 1")
    prods[p["code"]] = ex[0]["Id"] if ex else create("Product2", {"Name": p["name"], "ProductCode": p["code"], "Description": p.get("description", ""),
        "Family": p.get("family", ""), "IsActive": True})
    price[p["code"]], brand[p["code"]] = p["price_usd"], p.get("brand", "")

print("Personas (Person Accounts)")
people = {}
for x in S["people"]:
    aid = create("Account", {"RecordTypeId": rt_pa, "FirstName": x["first"], "LastName": x["last"], "PersonEmail": x["email"],
        "PersonMobilePhone": x.get("phone"), "PersonMailingCity": x.get("city"), "PersonMailingState": x.get("state"),
        "PersonMailingCountry": x.get("country", "Argentina"), "AccountSource": "Web"})
    cid = q(f"SELECT PersonContactId FROM Account WHERE Id='{aid}'")[0]["PersonContactId"]
    people[x["key"]] = {"acc": aid, "con": cid, "name": f"{x['first']} {x['last']}"}

print("Leads de amigos invitados")
leads = {}
for x in S.get("leads", []):
    leads[x["key"]] = create("Lead", {"FirstName": x["first"], "LastName": x["last"], "Company": f"{x['first']} {x['last']} (consumidor)",
        "Email": x["email"], "City": x.get("city"), "State": x.get("state"), "Country": x.get("country", "Argentina"),
        "LeadSource": "Referral", "Status": x.get("status", "Open - Not Contacted"),
        "Description": f"Invitado/a por {people[x['referred_by']]['name']} con su código de {P['name']} ({PR.get('display_name', PR['name'])})."})

print("Miembros del programa")
members = {}
for m in S["members"]:  # referrers first: ReferredById needs the advocate to exist
    b = {"ProgramId": prog, "ContactId": people[m["key"]]["con"], "MembershipNumber": m["number"], "MemberType": "Individual",
         "MemberStatus": "Active", "EnrollmentDate": d(m["enrolled_days_ago"]), "EnrollmentChannel": m.get("channel", "Web"),
         "CanReceivePromotions": True, "ReferralCode": m["code"], "IsEligibleForTierAssessment": True}
    if m.get("referred_by"): b["ReferredById"] = members[m["referred_by"]]
    members[m["key"]] = create("LoyaltyProgramMember", b)

bal = {k: {"q": 0, "nq": 0} for k in members}
locs = S.get("locations", ["Tienda online", "Punto de venta"])


def journal(key, days, code=None, qty=1, jtype="Accrual", sub=None, points=None, referral=None, referred=None, note=None):
    amt = price[code] * qty if code else None
    b = {"MemberId": members[key], "LoyaltyProgramId": prog, "JournalTypeId": jt[jtype], "ActivityDate": dtm(days), "JournalDate": dtm(days),
         "Status": "Processed", "UsageType": "Loyalty", "ExternalTransactionNumber": f"{S.get('txn_prefix', 'TXN')}-{key[:3].upper()}-{1000 + days}-{len(created)}"}
    if code:
        b.update({"ProductId": prods[code], "TransactionAmount": amt, "Quantity": qty, "TransactionLocation": locs[days % len(locs)]})
        if brand[code]: b["Brand"] = brand[code]
    if sub: b["JournalSubTypeId"] = jst[sub]
    if referral: b.update({"ReferralId": referral, "PromotionId": promo})
    if referred: b["ReferredMemberId"] = members[referred]
    if note: b["Comment"] = note
    try:
        jid = create("TransactionJournal", b)
    except RuntimeError:
        b.pop("Status"); warnings.append("TransactionJournal sin Processed")
        jid = create("TransactionJournal", b)
    pts = points if points is not None else round(amt * PPU)
    soft("LoyaltyLedger", {"LoyaltyProgramMemberId": members[key], "LoyaltyProgramCurrencyId": cur_nq, "TransactionJournalId": jid,
        "ActivityDate": dtm(days), "EventType": "Credit", "Points": pts, "Flow": "Accrual",
        "ExpiryDate": (today + dt.timedelta(days=365 - days)).isoformat()})
    bal[key]["nq"] += pts
    if points is None:  # purchases also count towards tier
        soft("LoyaltyLedger", {"LoyaltyProgramMemberId": members[key], "LoyaltyProgramCurrencyId": cur_q, "TransactionJournalId": jid,
            "ActivityDate": dtm(days), "EventType": "Credit", "Points": pts, "Flow": "Accrual"})
        bal[key]["q"] += pts
    return jid


print("Compras")
for key, buys in S.get("purchases", {}).items():
    for days, code, qty in buys:
        journal(key, days, code, qty)

print("Referrals")
refs = []
for r in S["referrals"]:
    adv = r["advocate"]
    b = {"ReferralType": "INBOUND", "UsageType": "Loyalty Management", "PromotionId": promo, "CurrentPromotionStageId": stages[r["stage"]],
         "ReferrerId": members[adv], "ReferrerContactId": people[adv]["con"], "ReferrerName": people[adv]["name"],
         "ReferralDate": d(r["days_ago"]), "Status": r.get("status", "New"), "Source": r.get("source", "Message"),
         "EstimatedReferralValue": r.get("estimated_value_usd", S.get("estimated_referral_value_usd", 80)),
         "Title": f"{people[adv]['name']} invita a {r.get('friend_label', 'un amigo')}", "Description": r.get("note", "")}
    if r.get("friend_lead"): b["ReferredPartyId"] = leads[r["friend_lead"]]
    if r.get("friend"):
        f = people[r["friend"]]
        b.update({"ReferredPartyId": f["con"], "ClientId": f["acc"], "ClientName": f["name"]})
    rid = create("Referral", b)
    refs.append({**r, "id": rid})

print("Recompensas")
enr = {m["key"]: m["enrolled_days_ago"] for m in S["members"]}
for r in refs:
    f = r.get("friend")
    if f and f in members:
        journal(f, enr[f], jtype="Referral", sub="Referral Signup", points=PR.get("friend_signup_points", 200), referral=r["id"],
                note=f"Bono de bienvenida por registrarse con el código de {people[r['advocate']]['name']}.")
    if r["stage"] == "Friend Completes First Purchase":
        journal(r["advocate"], r.get("reward_days_ago", max(r["days_ago"] - 7, 1)), jtype="Referral", sub="Advocate Reward",
                points=PR["advocate_points"], referral=r["id"], referred=f if f in members else None,
                note=f"Recompensa: {people[f]['name'] if f else 'el amigo'} completó su primera compra.")

print("Saldos y niveles")
for key, mid in members.items():
    for nm, cid, pts in [(C["redeemable"], cur_nq, bal[key]["nq"]), (C["qualifying"], cur_q, bal[key]["q"])]:
        vals = {"TotalPointsAccrued": pts, "TotalPointsRedeemed": 0, "TotalPointsExpired": 0, "LastAccrualProcessedDate": dtm(2)}
        ex = q(f"SELECT Id FROM LoyaltyMemberCurrency WHERE LoyaltyMemberId='{mid}' AND LoyaltyProgramCurrencyId='{cid}'")
        if ex: soft_patch("LoyaltyMemberCurrency", ex[0]["Id"], vals)
        else: soft("LoyaltyMemberCurrency", dict(vals, Name=nm, LoyaltyMemberId=mid, LoyaltyProgramCurrencyId=cid))
    t = tier_for(bal[key]["q"])
    tv = {"LoyaltyTierId": tiers[t], "EffectiveDate": d(30), "Status": "Active", "ChangeReasonType": "Based on Past Activities or Tier"}
    ex = q(f"SELECT Id FROM LoyaltyMemberTier WHERE LoyaltyMemberId='{mid}'")
    if ex: soft_patch("LoyaltyMemberTier", ex[0]["Id"], tv)
    else: soft("LoyaltyMemberTier", dict(tv, Name=t, LoyaltyMemberId=mid, LoyaltyTierGroupId=tg, EnrollmentType="Tier"))
    print(f"    {people[key]['name']}: {bal[key]['nq']} canjeables, {bal[key]['q']} nivel -> {t}")

# ---------- final links ----------
hero = S.get("hero", S["members"][0]["key"])
done = next((r for r in refs if r["advocate"] == hero and r["stage"] == "Friend Completes First Purchase"), None) or \
       next((r for r in refs if r["stage"] == "Friend Completes First Purchase"), refs[0])
lead_ref = next((r for r in refs if r.get("friend_lead")), None)
L = lambda obj, rid: f"{LIGHTNING}/lightning/r/{obj}/{rid}/view"
links = [
    (f"Programa {P['name']}", L("LoyaltyProgram", prog)),
    ("Programa de referidos", L("LoyaltyProgram", refprog)),
    (f"Promoción \"{PR.get('display_name', PR['name'])}\"", L("Promotion", promo)),
    (f"Socio/a: {people[hero]['name']} (cuenta)", L("Account", people[hero]["acc"])),
    (f"Socio/a: {people[hero]['name']} (miembro del programa)", L("LoyaltyProgramMember", members[hero])),
    (f"Referido completado ({people[done['friend']]['name'] if done.get('friend') else 'amigo'})", L("Referral", done["id"])),
]
if lead_ref:
    lk = lead_ref["friend_lead"]; lx = next(x for x in S["leads"] if x["key"] == lk)
    links.append((f"Amigo/a invitado/a (Lead {lx['first']} {lx['last']})", L("Lead", leads[lk])))
links += [(f"Voucher de bienvenida {VO['percent']}%", L("VoucherDefinition", vdef)),
          ("Todos los referidos", f"{LIGHTNING}/lightning/o/Referral/list")]

out = {"program": prog, "referral_program": refprog, "promotion": promo, "voucher": vdef, "tier_group": tg,
       "members": members, "people": people, "leads": leads, "referrals": [r["id"] for r in refs],
       "balances": bal, "links": links, "warnings": warnings}
json.dump(out, open(OUT_PATH, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("\n=== LINKS ===")
for label, url in links:
    print(f"## {label}\n{url}\n")
print("WARNINGS:", warnings)
