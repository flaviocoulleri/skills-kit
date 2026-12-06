---
name: pc-crm-salesforce-demo-health
metadata:
  version: 0.1.0
  last_modified: 2026-10-08
description: >
  Crea un escenario de demo de Salesforce Health Cloud con objetos clínicos
  estándar: un paciente (Person Account) con identificadores, sedes
  (HealthcareFacility) y médicos (HealthcareProvider) del prestador,
  encuentros clínicos pasados y un turno futuro, condiciones, alergias,
  medicación prescrita y en curso, una serie de signos vitales con tendencia,
  vacunas, procedimientos, una derivación, una barrera de cuidado, una alerta
  clínica, la inscripción en un programa de cuidado y tareas de cuidado. Se
  acopla con pc-crm-salesforce-demo-sales: reusa la Account del prestador
  (clínica, sanatorio, hospital o prepaga) de su bloque "Contexto
  reutilizable"; si no hay corrida previa, pide el link de esa cuenta y notas
  del analista. Activar con "arma una demo de Health Cloud", "demo para una
  clínica / sanatorio / hospital / prepaga", "crea un paciente con historia
  clínica", "escenario de paciente crónico", "demo de care management",
  "mostrar condiciones, medicación y signos vitales", o pedidos de datos
  clínicos realistas para un prospecto de salud. Reusa CodeSets, sedes, médicos
  y programas existentes. Nunca toca layouts ni páginas compartidas. Español e
  inglés.
---

<!--
Nota de gobernanza de nombre: igual que `pc-crm-salesforce-demo-service`, el token final ("health") no es una
acción. Se mantiene por consistencia con la familia demo-sales / demo-service. Si la familia migra a un patrón
compliant (`...-demo-health-builder`), esta skill migra junto con sus hermanas.
-->

# SF Demo Health Cloud

Arma la historia clínica de un paciente demo con los objetos estándar de Health Cloud, para mostrarla frente a un prestador de salud. **Los scripts de `scripts/` hacen todo lo mecánico**: Claude solo decide la historia clínica y la escribe en un JSON. No escribas Apex anónimo ni hagas describes a mano. Si algo falla, arréglalo en el script una sola vez y anótalo en `CHANGELOG.md`.

Org por defecto: `demos2026`. La skill **escribe registros** y sigue el contrato de `references/write-map.md`: gate antes de escribir (Fase 3) y verificación después (Fase 4).

**Nunca crea ni modifica configuración compartida**: la Account del prestador, layouts, Lightning pages, apps, unidades de medida, ActionPlanTemplates ni permisos. El catálogo clínico (CodeSet, CodeSetBundle, Medication) se **reusa** si ya existe con el mismo código; si no existe, se crea y queda disponible para las corridas siguientes.

## Fase 1 — Contexto e historia clínica

Pregunta en un solo mensaje: **¿corriste `pc-crm-salesforce-demo-sales` para este prestador?**

- **Con bloque de Sales (preferido):** pide que lo pegue. De ahí salen la org, la Account del prestador (Id y nombre), la temática y el país. No vuelvas a preguntarlos.
- **Sin corrida previa:** pide (1) para quién es la demo, (2) notas del analista y (3) el link de la Account del prestador. Si no existe, pide que la cree con `pc-crm-salesforce-demo-sales`: esta skill no crea Accounts de empresa.

Después propone **la historia del paciente** en 3-4 líneas: perfil (edad, ciudad, obra social o prepaga), condiciones, el episodio que dispara la demo (guardia, internación, descompensación, cirugía) y lo que viene (turno, derivación, programa). Elige un perfil acorde a la especialidad del prestador:
- clínica general / prepaga → crónico (HTA + DM2, EPOC, insuficiencia cardíaca);
- traumatología / cirugía → posquirúrgico con kinesiología y controles;
- oncología → paciente en tratamiento con un programa de acompañamiento;
- materno-infantil → embarazo de control con vacunas y estudios.

Cierra con: "Voy a armar el paciente [nombre] en [prestador] ([historia en una línea]). ¿Confirmas?". No sigas sin ese OK.

## Fase 2 — Schema y catálogo desde la caché (1 comando)

`python scripts/org_profile.py --org <alias>` imprime en unas 15 líneas:
- si los objetos clínicos se pueden crear (si alguno sale **NO CREABLE**, Health Cloud está apagado o falta permiso: avisa y para);
- record types de Person Account y picklists clave;
- sedes, médicos y programas de cuidado que ya existen (reusables con `_id`);
- la cantidad de CodeSets y las unidades de medida.

Usa la caché `cache/<alias>.json`, que se regenera sola a los 7 días (`--refresh` si la org cambió). `--codes "I10,E11"` muestra qué códigos ya existen.

Si el prestador ya tiene sedes y médicos de una corrida anterior, **reúsalos con `_id`** en lugar de duplicarlos.

## Fase 3 — Spec JSON + plan (gate bloqueante)

1. Escribe el spec en el scratchpad siguiendo `references/spec-format.md` (`examples/smoke-test.json` es un ejemplo completo y verificado). El escenario base incluye:
   - el paciente con 2 identificadores (historia clínica y documento);
   - 1-2 sedes y 2-3 profesionales;
   - ≥3 encuentros pasados y 1 turno futuro (`Planned`);
   - 2 condiciones con código real (CIE-10 / SNOMED), 1 alergia y 2 medicaciones;
   - 1 serie de signos vitales con ≥5 puntos y tendencia visible fuera de rango;
   - 1 vacuna, 1 procedimiento, 1 derivación, 1 barrera de cuidado y 1 alerta clínica;
   - el programa de cuidado y 2-3 tareas de cuidado.

   Todo coherente con la historia, el país y el sistema de salud local (obra social, prepaga, EPS, Isapre), con códigos clínicos reales y sin placeholders.
2. `python scripts/build_health_demo.py --org <alias> --spec <file> --validate-only`. No escribe nada: imprime la tabla del plan y los errores. Corrige el spec hasta que diga `VALID`.
3. Muestra la tabla al usuario y **espera un "sí" explícito** antes de escribir.

## Fase 4 — Creación + verificación (1 comando)

`python scripts/build_health_demo.py --org <alias> --spec <file>`

Crea todo en orden de dependencias: paciente → identificadores → sedes y profesionales → catálogo de códigos (reusa o crea) → encuentros y profesionales por encuentro → condiciones, diagnósticos y motivos de cada encuentro → alergias → medicación (Medication → MedicationRequest → MedicationStatement) → signos vitales → vacunas, procedimientos y derivaciones → barreras y alertas → programa e inscripción → Task + CareTask → Event del turno futuro. En unos 25 segundos.

Después vuelve a contar todo por paciente (`verify()`) e imprime un JSON con `errors`, `warnings`, `counts_created`, `counts_in_org` y `links`. El resultado queda en `runs/<PatientId>.json`.

- Si `errors` no está vacío, repórtalo tal cual, sin ocultarlo.
- Para borrar una corrida (por ejemplo, una prueba): `python scripts/build_health_demo.py --org <alias> --teardown runs/<PatientId>.json`. Borra lo creado en esa corrida y **conserva el catálogo** (CodeSet, CodeSetBundle, Medication). Pide confirmación antes de correrlo.

## Fase 5 — Reporte final

Abre con un resumen narrativo de 3-5 oraciones con los datos reales: quién es el paciente, qué tiene, qué pasó en el último encuentro, qué muestra la tendencia de los signos vitales, y qué viene (turno, derivación, programa).

Después, markdown real (**nunca dentro de un bloque de código**):

## Health Cloud
### Paciente
### Prestador
### Encuentros clínicos
### Condiciones
### Medicación
### Signos vitales
### Derivación
### Programa de cuidado
### Alertas y barreras

(cada sección con sus links del JSON `links`; para los signos vitales, la list view `list_CareObservation`)

Cierra con:
- **Limitación conocida:** la ficha del Person Account no muestra listas relacionadas de Health Cloud, y la skill no toca layouts compartidos. Para ver la historia clínica en la ficha, ofrece armar una tarjeta "Ficha clínica 360" con `pc-crm-salesforce-demos-lwc-builder` (consulta HealthCondition, MedicationStatement, CareObservation y ClinicalEncounter por `PatientId`).
- un **guion de 5 pasos** para la demo: paciente → alerta de alergia → último encuentro con su diagnóstico → tendencia de presión o glucemia fuera de rango → derivación y turno futuro → programa y tareas del equipo de cuidado;
- encadenamientos opcionales: `pc-crm-salesforce-demos-marketing` (campaña de recordatorio del turno), `pc-crm-salesforce-demo-agentes-builder` (asistente que confirma turnos) y `pc-crm-salesforce-demo-service` (caso de reclamo del paciente);
- el bloque **Contexto reutilizable** (org, Account del prestador, paciente, sedes, profesionales, programa e Ids de encuentros), con valores reales.

El output es texto en el chat: esta skill no produce entregables HTML.

## Referencias

- `references/spec-format.md`: formato del spec y reglas clínicas (lo único que hay que leer en una corrida normal).
- `references/write-map.md`: contrato de campos (Q07), qué no se crea nunca y gotchas verificados.
- `examples/smoke-test.json`: paciente crónico (HTA + DM2) verificado de punta a punta en demos2026.
- Scripts: `org_profile.py` (caché de schema y catálogo), `build_health_demo.py` (validar, crear, verificar y desarmar), `sf_org.py` (cliente REST con la auth del sf CLI).
