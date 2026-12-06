# Mapa de escritura (contrato Q07)

Fuente de verdad del gate pre-write (`--validate-only`) y de la verificación post-write (`verify()` en `build_health_demo.py`).

- **Oblig.**: `T` = técnico (lo exige el schema), `N` = de negocio (lo exige esta skill), `—` = opcional.
- Los API names y valores de picklist se validan contra la caché de `org_profile.py`.

## Lo que esta skill NUNCA crea ni modifica

| Objeto / metadata | Por qué |
|---|---|
| Account del prestador | Se reusa (corrida de Sales o link). |
| Layouts, FlexiPages, apps | Compartidos. La ficha del Person Account no muestra listas de Health Cloud: se ofrece la tarjeta LWC (`pc-crm-salesforce-demos-lwc-builder`). |
| UnitOfMeasure | Catálogo compartido sin unidades clínicas en demos2026: la unidad va en el `Name` de la observación. |
| ActionPlanTemplate / ActionPlan | En demos2026 no hay template con TargetEntityType Account (solo "Referral Management" sobre ClinicalServiceRequest). El plan de cuidado se representa con Task + CareTask. |
| Permisos / licencias | La licencia "Health Cloud" figura 0/0 en demos2026, pero los objetos clínicos se crean igual con el admin (verificado). |

## Catálogo reusable (se reusa por clave; se crea si falta y NO se borra en teardown)

| Objeto | Oblig. | Clave de reuso |
|---|---|---|
| CodeSet | Name, Code (T); SourceSystem (N) | `Code` + `SourceSystem` |
| CodeSetBundle | Name (T); CodeSet1Id (N) | Bundle de un solo código (`CodeSet2Id = null`) con ese CodeSet1Id |
| Medication | Name (T); MedicationCodeId, Status (N) | `Name` exacto |

## Paciente y prestador

| Objeto | Oblig. | Nota |
|---|---|---|
| Account (Person) | LastName (T); RecordTypeId, FirstName, PersonBirthdate, PersonGenderIdentity o PersonGender, PersonMobilePhone, PersonEmail (N) | RT default `PersonAccount` |
| Identifier | ParentRecordId (T); IdValue, IdUsageType (N) | Historia clínica y documento |
| HealthcareFacility | Name, AccountId (T) | AccountId = prestador. Reusable con `_id` |
| HealthcareProvider | Name (T); AccountId, ProviderType, Status (N) | Reusable con `_id` |

## Clínico

| Objeto | Oblig. | Nota |
|---|---|---|
| ClinicalEncounter | StartDate, Status, Category (T); PatientId, FacilityId (N) | EndDate = Start + `_minutes` si Finished |
| ClinicalEncounterProvider | ClinicalEncounterId, PractitionerId (T) | Uno por `_providers` |
| HealthCondition | PatientId (T); ConditionCodeId (Bundle), ProblemName, ConditionStatus, DiagnosticStatus (N) | RecordCreatorId = profesional |
| ClinicalEncounterDiagnosis | ClinicalEncounterId, DiagnosisId (T) | `_diagnoses`, con DiagnosisRank |
| ClinicalEncounterReason | ClinicalEncounterId (T); ReasonReferenceId (N) | `_reasons` |
| AllergyIntolerance | PatientId (T); CodeId (Bundle), Status, VerificationStatus (N) | Picklist `Status`, no `ClinicalStatus` |
| MedicationRequest | PatientId, Status, Type (T); MedicationId, RequesterId, PrescribedDate (N) | ReasonReferenceId = condición |
| MedicationStatement | PatientId (T); MedicationId, MedicationRequestId, Status, StartDateTime (N) | MedicationReasonId = condición |
| CareObservation | Name, ObservedSubjectId, ObservationStatus (T); NumericValue, EffectiveDateTime, CodeId (**CodeSet**, no Bundle) (N) | ValueInterpretation calculada contra el baseline |
| PatientImmunization | PatientId, Status, VaccineCodeId (Bundle) (T); VaccinationDate (N) | |
| PatientMedicalProcedure | PatientId, Status (T); CodeId, StartDate (N) | ReasonReferenceId = condición |
| ClinicalServiceRequest | PatientId, Type (T); RequestCodeId, RequesterId, Status (N) | PerformerId, ConditionId, FacilityId |
| CareBarrier | Name, PatientId (T) | |
| ClinicalAlert | SubjectId, Status, CodeId (Bundle) (T) | SubjectId = paciente |

## Cuidado

| Objeto | Oblig. | Nota |
|---|---|---|
| CareProgram | Name (T); Status (N) | Reusable con `_id`. Picklist Status: New / In Progress / Completed / Cancelled |
| CareProgramEnrollee | Name, CareProgramId (T); AccountId (N) | |
| Task | Subject, ActivityDate, Status (N) | WhatId = paciente, OwnerId = usuario del CLI |
| CareTask | TaskId, BeneficiaryId (T) | RequestedById = profesional |
| Event | Subject, StartDateTime, EndDateTime (N) | Uno por encuentro `Planned`, WhatId = paciente |
| Case | — | Opcional (`case`) |

## Verificación post-write

`verify()` cuenta por paciente cada objeto clínico (condiciones, alergias, recetas, medicación activa, encuentros, observaciones, vacunas, procedimientos, derivaciones, barreras, alertas, identificadores, CareTask, inscripción) contra lo esperado del spec; controla que cada encuentro tenga profesional y que ninguna condición quede sin `ConditionCodeId`. Lo que falte va a `errors` y se reporta tal cual.

## Gotchas verificados (demos2026, 2026-10-08)

- Health Cloud sin licencia asignada (PSL "Health Cloud" 0/0), pero todos los objetos clínicos se crean con el admin.
- `CareObservation.CodeId` apunta a **CodeSet**; casi todos los demás lookups de código apuntan a **CodeSetBundle**. `ref()` lo resuelve leyendo `referenceTo` de la caché.
- `AllergyIntolerance` no tiene `ClinicalStatus`: se usa `Status` (Active/Inactive/Resolved).
- `CareProgramEnrollee.Status` solo tiene `Unenroll`: no se setea.
- `CarePlan` no existe como objeto (`sObject type 'CarePlan' is not supported`), y `CareTeam` tampoco.
- Apex anónimo desde PowerShell: `Set-Content -Encoding utf8` agrega BOM y rompe la compilación (por eso todo va por REST).
