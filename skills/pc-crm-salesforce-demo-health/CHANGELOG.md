# Changelog — pc-crm-salesforce-demo-health

## 0.1.0 (2026-10-08)
Primera versión. Paciente Health Cloud completo sobre la Account de un prestador reusada: Person Account + Identifier, HealthcareFacility y HealthcareProvider, catálogo CodeSet/CodeSetBundle reusable, ClinicalEncounter (+ Provider/Diagnosis/Reason), HealthCondition, AllergyIntolerance, Medication → MedicationRequest → MedicationStatement, serie de CareObservation con interpretación contra el baseline, PatientImmunization, PatientMedicalProcedure, ClinicalServiceRequest, CareBarrier, ClinicalAlert, CareProgram + Enrollee, Task + CareTask y Event del turno futuro. Arquitectura copiada de `pc-crm-salesforce-demo-service` (spec JSON + validate-only + verify).

Verificado en demos2026:
- Probe con Apex revertido (rollback): los 20 objetos clínicos se insertan con el admin aunque la PSL "Health Cloud" está 0/0.
- Smoke test real (`examples/smoke-test.json`, Graciela Ferreyra / Hospital Central): 70 registros en ~23 s, `verify()` sin errores. Quedó en la org (paciente 001aj000042gxRvAAI, run en `runs/`); se desarma con `--teardown`.
- Validate-only con 6 errores sembrados (picklist inválido, índice fuera de rango, `_code` no declarado, campos de negocio faltantes, turno Planned sin `_days_ahead`): los detecta todos.
- El layout SDO de Person Account no tiene listas relacionadas de Health Cloud: limitación documentada; se ofrece la tarjeta LWC.

Pendiente: chequeo visual de las record pages clínicas (el browser pane no tenía permiso sobre el dominio de la org durante la prueba).
