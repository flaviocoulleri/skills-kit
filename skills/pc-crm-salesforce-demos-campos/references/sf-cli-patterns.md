# Patrones de `sf` CLI (Windows)

Mismo criterio que `pc-crm-salesforce-demo-sales` y `pc-crm-salesforce-field-creator`.

## Bash vs. PowerShell

- **PowerShell disponible** → invocá `sf` **directo**, sin workaround:

  ```powershell
  sf data query -q "SELECT QualifiedApiName FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName='Lead'" -o demos2026 --json | ConvertFrom-Json
  ```

- **Solo Bash (git bash)** → `sf` vive en una ruta con espacios y el hop
  bash→cmd rompe el escaping de SOQL. Escribí un `.bat` temporal y corré
  `cmd //c`:

  ```bash
  cat > /tmp/sf_q.bat << 'EOF'
  @echo off
  sf data query -q "SELECT QualifiedApiName FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName='Lead'" -o demos2026 --json
  EOF
  cmd //c /tmp/sf_q.bat 2>/dev/null | python -c "import sys,json; d=json.load(sys.stdin); [print(r['QualifiedApiName']) for r in d['result']['records']]"
  ```

**Nunca vuelques JSON crudo** al chat — pipealo por `python -c` o `ConvertFrom-Json`
y sacá solo lo necesario.

---

## 1. Selección de org

```bash
sf org list --json 2>/dev/null | python -c "
import sys,json
d=json.load(sys.stdin)
for t in ('nonScratchOrgs','scratchOrgs'):
    for o in d.get('result',{}).get(t,[]):
        if o.get('connectedStatus')=='Connected':
            print(o.get('alias','—'), '|', o.get('username','—'))
"
```

Default de referencia: **`demos2026`**. Confirmalo, no lo asumas. Si la corrida es
en otro org, los links de Setup del reporte final cambian de `mydomain`.

---

## 2. ¿El objeto existe? (liviano — NO usar `sf sobject describe`)

`sf sobject describe` devuelve 300+ campos de JSON. Para lo que necesita este
skill alcanza con `EntityDefinition` / `FieldDefinition`:

```bash
# El objeto existe y es accesible
sf data query -q "SELECT QualifiedApiName, Label FROM EntityDefinition WHERE QualifiedApiName='Lead'" -o demos2026 --json

# Campos existentes de un objeto (para el chequeo de duplicados de la Fase 2)
sf data query -q "SELECT QualifiedApiName FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName='Lead' AND QualifiedApiName IN ('Marca_trade_in__c','Kilometraje__c')" -o demos2026 --json

# Contar campos custom del objeto (límite 800/900 por objeto)
sf data query -q "SELECT COUNT() FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName='Lead' AND QualifiedApiName LIKE '%__c'" -o demos2026 --json
```

Si `EntityDefinition` no devuelve nada → el objeto no existe con ese API name.
Avisá y pedí el correcto (ojo Lead vs `Lead__c`, objeto custom con label ≠ API name).

---

## 3. Valores reales de un picklist (si un campo nuevo tiene que alinear)

```bash
sf data query -q "SELECT Value FROM PicklistValueInfo WHERE EntityParticle.EntityDefinition.QualifiedApiName='Lead' AND EntityParticle.QualifiedApiName='LeadSource' AND IsActive=true" -o demos2026 --json
```

Si `PicklistValueInfo` no está disponible en el org, como fallback puntual sí
`sf sobject describe -s Lead` y filtrá el campo — pero es la excepción, no la regla.

---

## 4. Deploy

```bash
# 1) dry-run SIEMPRE primero
sf project deploy start --source-dir force-app --dry-run -o demos2026

# 2) deploy real (recién con el OK de la Fase 3)
sf project deploy start --source-dir force-app -o demos2026

# 3) asignar el Permission Set al usuario que corre
sf org assign permset -n PC_Demos_Campos -o demos2026
```

Errores frecuentes en el dry-run:

- `Cannot find folder` / objeto mal escrito → revisá la carpeta
  `objects/<Objeto>/fields/`.
- `duplicate value found` en el Permission Set → el `fieldPermissions` ya estaba;
  usá el flujo de retrieve + unión (`fls-and-layouts.md`).
- `In field: field - no CustomField named X` en un Layout → el layout se está
  deployando antes que el campo; deployá todo junto en el mismo `--source-dir`.
- `required` + `fieldPermissions` para el mismo campo → sacá el `fieldPermissions`
  de los campos requeridos.

Retrieve de layouts / permission set existentes:

```bash
sf project retrieve start -m "PermissionSet:PC_Demos_Campos" -o demos2026
sf project retrieve start -m "Layout:Lead-Lead Layout" -o demos2026
```

---

## 5. Verificación post-write (Fase 6)

```bash
# el campo existe
sf data query -q "SELECT QualifiedApiName FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName='Lead' AND QualifiedApiName IN ('Marca_trade_in__c')" -o demos2026 --json

# FLS en el Permission Set
sf data query -q "SELECT Field, PermissionsRead, PermissionsEdit FROM FieldPermissions WHERE Parent.Name='PC_Demos_Campos' AND SobjectType='Lead'" -o demos2026 --json
```

Si el campo no aparece en `FieldDefinition`, o `PermissionsRead` viene `false`, el
campo **no está creado a los fines de la demo** — reportá qué falló.
