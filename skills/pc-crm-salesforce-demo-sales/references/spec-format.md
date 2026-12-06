# Spec JSON for `scripts/build_demo.py`

Claude writes ONLY this file (creative content). The script handles Ids, order, gotchas and verification.
Field keys are API names (see `org_profile.py` summary) or `"label:<Label exacto>"` (resolved from the cache).
Keys starting with `_` are directives, never sent to Salesforce. Money is ALWAYS real USD (Fase 2.5).

```json
{
  "country": "CL", "currency": "CLP", "fx": 950,      // local currency per 1 USD (today's rate)
  "size": "mediana",                                   // b2c | auto | inmueble | pyme | mediana | grande -> USD sanity range
  "account": { "Name": "...", "Industry": "...", "Type": "Prospect", "Phone": "...", "Website": "...",
               "Description": "...", "Billing*/Shipping*": "...", "AccountNumber": "...", "NumberOfEmployees": 180,
               "label:Frecuencia de compra": "Trimestral", "label:Campañas respondidas": 3, "label:Cantidad total de compras": 7,
               "_logo": {"mode": "company", "name": "Marca", "domain": "marca.com", "query": "rubro storefront"} },
               // Person Account: RecordTypeId of PersonAccount + FirstName/LastName/Person* instead of Name;
               // "_logo": {"mode": "person", "gender": "male|female", "age": "19-25|26-35|35-50|50+"}
  "parent_account": { "Name": "Grupo ... (holding)", "Industry": "...", "Type": "Customer", "Description": "...", "Billing*": "..." },
      // optional but recommended for B2B: the demo account becomes its child (ParentId auto) -> hierarchy + Account Plan across it
  "lead": { "FirstName": "...", "LastName": "...", "Company": "...", "Title": "...", "Email": "...", "Phone": "...",
            "Status": "New", "LeadSource": "Website", "Rating": "Hot", "Industry": "...", "Description": "...",
            // ICP / qualification (fields listed under LEAD SCORING in org_profile.py; demos2026 SDO formula Total Score = 4 x 5 pts):
            "SDO_Sales_Know_Decision_Maker__c": true, "SDO_Sales_Decision_Timeframe__c": "1-3 Months", "SDO_Sales_Project_Defined__c": true,
            "SDO_Sales_Has_Budget__c": true, "Calificacion_Agente_IA__c": "Alto", "pi__score__c": 85, "pi__grade__c": "A" },
  "extra_leads": [ {...same shape as lead...} ],
      // 4-6 more inbound leads from OTHER companies of the same target market, with a spread of fit:
      // 1-2 ICP perfect (Hot, grade A, Alto, all 4 booleans true), 2 medium (Warm, B/C, Medio), 1-2 out of ICP (Cold, D, Bajo/No califica).
      // Status mix: New / Working - Contacted. Shows the prospecting & qualification agents prioritizing a lead queue.
  "contacts": [ {"_from_lead": true, "Department": "Operaciones", "TitleType": "directorOrManager", "DepartmentGroup": "other",
                 "_reports_to": 2, "_acr_roles": "Evaluator"},   // homonym of the Lead: phone -1 digit, email -1 letter (auto)
                {"FirstName": "...", "LastName": "...", "Title": "...", "Email": "...", "Phone": "...",
                 "Department": "...", "TitleType": "ceo|executive|vp|directorOrManager|individualContributor",
                 "DepartmentGroup": "chiefExecutive|sales|finance|tech|...", "label:Influencia": "texto: qué le importa, postura",
                 "_reports_to": 0,                  // index of the contact they report to -> Contact.ReportsToId (relationship map hierarchy)
                 "_acr_roles": "Decision Maker"} ], // AccountContactRelation.Roles (multipicklist, ';'-separated)
      // B2B: 4-5 contacts forming a buying committee (sponsor/C-level, economic buyer, technical evaluator, user, blocker optional).
  "opportunities": [
    {"_chosen": true, "Name": "...", "StageName": "...", "CloseDate": "2026-11-28", "Description": "...", "NextStep": "...",
     "_lines": [{"pbe": "01u...", "qty": 40, "usd": 30.5}],   // pbe from org_profile.py --products; "usd" overrides list price
     "_roles": [{"contact": 1, "Role": "Economic Buyer", "IsPrimary": true}, {"contact": 0, "Role": "Evaluator"},
                {"contact": 2, "Role": "Executive Sponsor"}, {"contact": 3, "Role": "Technical Buyer"}],   // OpportunityContactRole, ≥3
     "_competitors": [{"CompetitorName": "Competidor real del rubro", "Strengths": "...", "Weaknesses": "..."}]},
    {"_risk": true, "Name": "...", "StageName": "Proposal", "CloseDate": "<this month>", "Amount": 18000,
     "NextStep": "Esperando respuesta de ...", "_roles": [{"contact": 3, "Role": "Influencer"}],    // single-threaded, no buyer
     "_activities": [{"_kind": "Task", "Subject": "...", "ActivityDate": "<≥ 21 days ago>", "Type": "Email"}]},
       // stalled deal: close date near, NO activity in the last 21 days (validator enforces), no Decision Maker role
    {"Name": "...", "StageName": "Closed Lost", "CloseDate": "...", "Amount": 9000, "SDO_Sales_Reason_Lost__c": "Price",
     "SDO_Sales_Competitor__c": "Competitor A", "_competitors": [{"CompetitorName": "...", "Strengths": "precio", "Weaknesses": "soporte"}]}
       // non-chosen: plain Amount in USD; "_roles"/"_competitors"/"_activities" allowed on any opportunity
  ],
  "orders": [ {"_linked": true, "label:Asunto": "...", "Status": "Activated", "EffectiveDate": "..."},  // mirrors chosen lines + OpportunityId
              {"label:Asunto": "...", "Status": "Delivered", "EffectiveDate": "...", "_items": [{"pbe": "01u...", "qty": 3, "usd": 25}]} ],
              // no "_items": 1-2 of the chosen products with small qty. Inserted Draft, then moved to Status.
  "cases": [ {"Subject": "...", "Status": "Working", "Origin": "Phone", "Priority": "High", "Description": "..."} ],
  "visits": {"store": {"Name": "Cuenta - Sede X"},      // optional; default "<Account> - Sede principal"
             "list": [ {"Status": "Completed", "PlannedVisitStartTime": "...Z", "ActualVisitStartTime": "...Z", "ActualVisitEndTime": "...Z",
                        "VisitPriority": "Medium", "InstructionDescription": "...", "StatusRemarks": "..."},
                       {"Status": "Planned", "PlannedVisitStartTime": "...Z", "PlannedVisitEndTime": "...Z", "VisitPriority": "High", "InstructionDescription": "..."} ]},
  "quote": {"Name": "...", "Status": "Presented", "ExpirationDate": "...", "Description": "...", "PDF__c": "Hunter"},   // lines mirror the chosen opp; PDF__c = client suffix (shows its PDF button)
  "activities": { "account": [...], "lead": [...], "opportunity": [...], "quote": [...] },
      // each: {"_kind": "Task", "Subject": "...", "ActivityDate": "YYYY-MM-DD", "Type": "Call"} (Status auto: past=Completed)
      //    or {"_kind": "Event", "Subject": "...", "StartDateTime": "...Z", "Type": "Meeting"} (60 min default)
      // meeting notes (≥1 past Event on the chosen opportunity): add
      //    "_summary": {"resumen": "...", "decisiones": ["..."], "proximos_pasos": ["..."], "riesgos": ["..."]}
      //    -> Description "Resumen: … / Decisiones: … / Próximos pasos: … / Riesgos: …" (what the post-meeting AI summary would show)
  "files": { "account": [{"title": "Facturación ...", "body": "texto"}], "order": [...], "quote": [{"title": "Cotización ...", "body": "..."}] },
  "account_plan": {"_rt": "SDO_Account_Plan", "Name": "Plan de cuenta 2027 - ...", "Status": "Active",
                   "StartDate": "2027-01-01", "EndDate": "2027-12-31",
                   "AccountVision": "...", "AccountStrategicPriorities": "...", "AccountChallenges": "...", "AccountIndustryTrends": "...",
                   "AccountCompetitors": "...", "RelationshipStrengths": "...", "RelationshipWeaknesses": "...",
                   "RelationshipOpportunities": "...", "RelationshipThreats": "...",          // SWOT of the relationship, real content
                   "_objectives": [
                     {"Name": "...", "Description": "...", "StartDate": "...", "EndDate": "...",   // no Status (empty picklist in demos2026)
                      "_measures": [{"Name": "Facturación anual", "ValueType": "Currency", "TargetValue": "250000", "CurrentValue": "120000",
                                     "_related": ["opp:chosen", "order:linked", "parent"]}]}]}
      // 2-3 objectives, 1-2 measures each. "_related" -> AccountPlanObjMeasRela: account | parent | lead | contact:N |
      // opp:N | opp:chosen | order:N | order:linked | case:N (cross-account records of the hierarchy are allowed)
}
```

Automatic (don't put in the spec): AccountId/OpportunityId/QuoteId/OrderId/WhatId/WhoId, Pricebook2Id (standard),
CampaignId "All Email Marketing" on the chosen opp, BusinessHoursId on Cases, RetailStore + PlaceId, VisitorId
(Flavio Coulleri), QuoteLineItem.Product2Id, Quote.ContactId (first contact), Order Draft→final status,
duplicate-rule bypass on retry, logo.jpg upload, post-checks, Account.ParentId, Contact.ReportsToId (second pass),
AccountContactRelation.Roles (PATCH on the auto-created direct relation), OpportunityContactRole/Competitor Ids,
AccountPlan → Objective → Measure → related-record links.

Validation (`--validate-only`, no DML) fails on: unknown/non-createable fields, invalid restricted picklist
values, ambiguous labels, missing required fields, unknown products, list prices ≥ 10,000 in a non-USD country
without `"usd"`, opportunity/order totals outside the `size` range (override with `--allow-big` only if the
user asked for it), bad `_reports_to` / `_roles.contact` / `_related` indexes, a `_risk` opportunity with
activity in the last 21 days, and `_risk` on the chosen one. It warns (doesn't fail) when the chosen opportunity
has < 3 roles or no Decision Maker/Economic Buyer, no contact hierarchy, no `_risk` deal, or no meeting `_summary`.
