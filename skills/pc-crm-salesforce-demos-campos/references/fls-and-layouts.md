# El hueco del deploy por metadata: FLS y layouts

El asistente "Nuevo campo personalizado" de Setup hace tres cosas en los pasos 3 y
4 que un `sf project deploy` de un `.field-meta.xml` **no** hace solo. Este skill
las cubre a mano.

| Paso del asistente | Qué hace la UI | Qué hace el deploy por metadata |
|---|---|---|
| Paso 3 — Seguridad a nivel de campo | Deja el campo **Visible** en un set grande de perfiles (pre-tildado) | El campo queda **oculto para todos** los perfiles y permission sets |
| Paso 4 — Agregar a formatos de página | Agrega el campo a los layouts elegidos (todos, pre-tildados) | El campo **no aparece en ningún layout** |
| Paso 2 — "Agregar a tipos de informe" | Suma el campo a los report types que ya incluyen la entidad | **Sin equivalente** en Metadata API |

---

## 1. FLS — vía Permission Set (recomendado para demos)

En vez de tocar decenas de perfiles, este skill mete la FLS en **un Permission
Set** (`PC_Demos_Campos` por defecto) y lo asigna al usuario que corre la demo.
Ventajas: encapsulado, reversible, no ensucia perfiles compartidos del org.

XML por campo (no requerido):

```xml
<PermissionSet xmlns="http://soap.sforce.com/2006/04/metadata">
    <label>PC Demos Campos</label>
    <hasActivationRequired>false</hasActivationRequired>
    <fieldPermissions>
        <field>Lead.Marca_trade_in__c</field>
        <editable>true</editable>
        <readable>true</readable>
    </fieldPermissions>
</PermissionSet>
```

- Los campos con `required=true` **no** llevan `fieldPermissions` (Salesforce
  rechaza el deploy — el acceso es implícito).
- **Si el Permission Set ya existe en el org**: deployar un archivo con solo los
  campos nuevos **pisa** el resto de permisos del set. Primero:

  ```bash
  sf project retrieve start -m "PermissionSet:PC_Demos_Campos" -o <alias>
  ```

  y pasá el archivo recuperado a `build_fields.py` como base
  (`"existing_permset": "force-app/.../PC_Demos_Campos.permissionset-meta.xml"`),
  que hace la **unión** de `fieldPermissions` sin borrar nada.
- Post-deploy: `sf org assign permset -n PC_Demos_Campos -o <alias>`.

### Variante "visible para todos los perfiles"

Si el usuario quiere el efecto del asistente (campo visible en todos lados),
preguntale a qué perfiles y agregá `<fieldPermissions>` a cada
`Profile`.profile-meta.xml — pero eso es **metadata compartida**: retrieve de cada
perfil, unión, redeploy, y avisá que puede haber conflictos con otros cambios en
curso. Para un org de demo casi nunca hace falta: alcanza con el Permission Set.

---

## 2. Page layouts — replicar "tildar todos"

El asistente pre-tilda **todos** los layouts del objeto. Para reproducirlo:

1. Listar los layouts del objeto:

   ```bash
   sf data query -q "SELECT Name FROM Layout WHERE EntityDefinition.QualifiedApiName='Lead'" -o <alias> --json
   ```

   (o `sf project retrieve start -m "Layout"` filtrando por el prefijo `<Objeto>-`).

2. `sf project retrieve start -m "Layout:Lead-AutoIDO - Lead" -m "Layout:Lead-Lead Layout" ...`
   — traé cada layout del objeto.

3. En cada `.layout-meta.xml`, agregá un `layoutItem` por campo en la **última**
   `layoutSections` (misma ubicación que usa el asistente: "última de la primera
   sección de dos columnas"):

   ```xml
   <layoutSections>
       ...
       <layoutColumns>
           <layoutItems>
               <behavior>Edit</behavior>
               <field>Marca_trade_in__c</field>
           </layoutItems>
       </layoutColumns>
   </layoutSections>
   ```

4. Sumá los layouts al `--source-dir` del deploy de la Fase 5.

**Confirmá la lista de layouts en la Fase 3.** El usuario puede querer solo
algunos (p. ej. los `SDO -` o los del objeto para la app de demo puntual) o
ninguno.

---

## 3. Report types — pendiente manual

No hay forma por Metadata API de sumar un campo a los **report types existentes**.
Si la demo lo necesita, va a "Pendientes manuales" del reporte final: el usuario
entra a Setup → Report Types → cada report type → Edit Layout → arrastra el campo.
