# Formato del spec (lo único que Claude escribe en una corrida)

Un JSON en el scratchpad. `build_health_demo.py` resuelve todo lo demás. Las claves con `_` son directivas para el script; el resto son API names de campos reales, que se validan contra la caché de `org_profile.py` (incluidos los valores de picklist). Ejemplo completo y verificado: `../examples/smoke-test.json`.

## Fechas

Nunca escribas fechas absolutas de encuentros u observaciones. Todo es relativo a hoy:
- `_days_ago: n` → hace n días;
- `_days_ahead: n` → dentro de n días;
- `_hour` → hora UTC (default 13 = 10 h en AR/CL).

Así la demo sirve igual dentro de un mes. Solo `PersonBirthdate` es absoluta.

## Referencias por índice

Los hijos apuntan a otros elementos del spec por su posición (base 0): `_facility`, `_providers`, `_prescriber`, `_requester`, `_performer`, `_observer`, `_requested_by` apuntan a `facilities` / `providers`; `_encounter` a `encounters`; `_condition`, `_diagnoses`, `_reasons` a `conditions`. Los índices fuera de rango se rechazan en `--validate-only`.

## Códigos clínicos (`codes`)

Diccionario `clave → {Name, Code, SourceSystem}`; los elementos lo referencian con `_code: "clave"`. El script busca cada código en la org por `Code` + `SourceSystem`, reusa el CodeSet y su CodeSetBundle si existen, y si no los crea. Además decide si cada lookup apunta a un CodeSet o a un Bundle.

Usa códigos **reales**:

| Uso | SourceSystem | Ejemplos |
|---|---|---|
| Condiciones | `ICD-10` | I10 HTA, E11 DM2, J44 EPOC, I50 insuf. cardíaca, S83.5 lesión LCA, C50 cáncer de mama, Z34 control de embarazo |
| Alergias, procedimientos, derivaciones | `SNOMED CT` | 91936005 alergia a penicilina, 252779009 fondo de ojo, 306139009 derivación |
| Medicación, vacunas | `ATC` | C09AA02 enalapril, A10BA02 metformina, J07BB antigripal |
| Signos vitales, laboratorio | `LOINC` | 8480-6 PAS, 8462-4 PAD, 8867-4 frecuencia cardíaca, 4548-4 HbA1c, 2339-0 glucemia, 29463-7 peso |

## Estructura

```json
{
  "account_id": "001...",                 // Account del PRESTADOR (clínica/hospital/prepaga). Se reusa, nunca se crea.
  "patient": {                            // Person Account nuevo... o {"_id": "001..."} para reusar uno existente
    "FirstName": "...", "LastName": "...", "PersonBirthdate": "1961-04-12", "PersonGenderIdentity": "Female",
    "PersonMobilePhone": "+54 9 ...", "PersonEmail": "...", "PersonMailingCity": "...", "PersonMailingCountry": "...",
    "_rt": "PersonAccount"                // opcional: otro record type de persona (ver org_profile)
  },
  "identifiers": [{"IdValue": "HC-204518", "IdUsageType": "Official"}, {"IdValue": "DNI 14.552.871", "IdUsageType": "Secondary"}],
  "facilities": [{"Name": "<Prestador> — Sede Centro", "LocationType": "Facility", "LicensedBedCount": 180}, {"_id": "0kl..."}],
  "providers":  [{"Name": "Dra. ... (Clínica Médica)", "ProviderType": "Medical Doctor", "Status": "Active"}, {"_id": "0cm..."}],
  "codes": {"hta": {"Name": "Hipertensión esencial (primaria)", "Code": "I10", "SourceSystem": "ICD-10"}},

  "encounters": [                         // ≥1 Finished obligatorio; 1 Planned = turno futuro (+ Event en el calendario)
    {"_label": "Consulta inicial", "Category": "Ambulatory", "Status": "Finished", "_days_ago": 180,
     "_facility": 1, "_providers": [0], "_diagnoses": [0, 1], "_reasons": [0], "_minutes": 30},
    {"_label": "Turno cardiología", "Category": "Ambulatory", "Status": "Planned", "_days_ahead": 6, "_hour": 12, "_facility": 1, "_providers": [1]}
  ],
  "conditions": [{"_code": "hta", "ProblemName": "Hipertensión arterial", "ConditionStatus": "Active", "DiagnosticStatus": "Confirmed",
                  "Severity": "Moderate", "Type": "Problem List Item", "_onset_days_ago": 1460, "_encounter": 0, "_recorder": 0}],
  "allergies": [{"_code": "penicilina", "Type": "Allergy", "Category": "Medication", "Severity": "High", "Status": "Active",
                 "VerificationStatus": "Confirmed", "_onset_days_ago": 9000}],
  "medications": [{"Name": "Enalapril 10 mg comprimidos", "MedicationCategory": "Generic Product", "_code": "enalapril",
                   "_condition": 0, "_prescriber": 0, "_days_ago": 180, "_encounter": 0,
                   "_request": {"Priority": "Routine"}, "_statement": {"Status": "Active"}}],
  "vitals": [{"Name": "Presión arterial sistólica (mmHg)", "_code": "pas", "LowerBaselineValue": 90, "UpperBaselineValue": 135,
              "_observer": 0, "_points": [[180, 152], [120, 141], [90, 138], [12, 170], [3, 158]]}],
  "immunizations": [{"_code": "gripe", "Status": "Completed", "_days_ago": 160, "_facility": 1, "Manufacturer": "...", "LotNumber": "..."}],
  "procedures": [{"_code": "fondo_ojo", "Status": "Completed", "Outcome": "Successful", "_days_ago": 80, "_facility": 1, "_condition": 1}],
  "referrals": [{"_code": "interconsulta_cardio", "Type": "Order", "Status": "Active", "Priority": "Urgent", "_requester": 0,
                 "_performer": 1, "_condition": 0, "_facility": 1, "_days_ago": 11, "PatientInstruction": "..."}],
  "barriers": [{"Name": "Adherencia irregular a la medicación", "Status": "Open", "Priority": "High", "Description": "..."}],
  "alerts": [{"_code": "penicilina", "Status": "Active", "Categories": "Drug", "CodeDescription": "Alergia severa a penicilina — ...", "_days_ago": 180}],
  "program": {"Name": "Programa Pacientes Crónicos — <Prestador>", "Category": "PatientServices", "Description": "..."},
  "care_tasks": [{"Subject": "Llamar al paciente para reforzar adherencia", "Priority": "High", "_days_ahead": 1, "_requested_by": 0}],
  "case": {"Subject": "...", "Description": "...", "Origin": "Phone"}   // opcional: caso de coordinación sobre el paciente
}
```

## Reglas clínicas de contenido

- **Coherencia:** cada medicación trata una condición (`_condition`); cada derivación nace de una condición; la alerta repite la alergia; el último encuentro es el episodio que dispara la demo, y la serie de signos vitales lo refleja con un pico fuera de rango cerca de esa fecha.
- **Signos vitales:** con `LowerBaselineValue` y `UpperBaselineValue`, el script calcula `ValueInterpretation` (High/Normal/Low) y `HasMetExpectedValue` por punto. Serie principal con ≥5 puntos; el laboratorio puede tener 3. La unidad va en el `Name` (la org no tiene UoM clínicas y la skill no las crea).
- **Profesionales:** nombre con título y especialidad entre paréntesis ("Dra. Valeria Sosa (Clínica Médica)"); la especialidad no es un campo estándar.
- **Localización:** obra social o prepaga (AR), EPS (CO), Isapre/Fonasa (CL), IMSS/aseguradora (MX), en `Description` o en la historia. Nombres y teléfonos del país.
- Nada de datos reales de pacientes: todo ficticio y verosímil.
