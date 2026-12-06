# Mapa de escritura (contrato Q07)

Qué metadata toca este skill y su obligatoriedad. Es la fuente de verdad para el
**gate pre-write** (Fase 3 del SKILL.md) y la **verificación post-write** (Fase 6).

Convenciones:

- **Obligatorio**: `T` = técnico (Metadata API lo exige para ese tipo de campo),
  `N` = de negocio (lo exige este skill), `—` = opcional real.
- Los valores son orientativos, nunca contractuales. El API name del objeto y los
  valores de picklist mandan del schema real (`sf` queries de la Fase 2).

---

## 1. `CustomField` — uno por campo pedido

Ruta: `force-app/main/default/objects/<Objeto>/fields/<ApiName>.field-meta.xml`

| Elemento | Obligatorio | Nota |
|---|---|---|
| `fullName` | T | API name derivado del label, sufijo `__c` (`references/api-name-rules.md`) |
| `label` | T | El label tal cual lo pidió el usuario |
| `type` | T | `Text`, `Number`, `Picklist`, … (`references/field-types.md`) |
| `length` | T para `Text` / `LongTextArea` | Default `255` en `Text` |
| `precision` + `scale` | T para `Number` / `Currency` / `Percent` | Default `18` / `0` |
| `valueSet` | T para `Picklist` | Valores confirmados en la Fase 2, nunca inventados |
| `referenceTo` + `relationshipLabel` + `relationshipName` | T para `Lookup` / `MasterDetail` | El objeto relacionado debe existir (validar en Fase 2) |
| `formula` + `formulaTreatBlanksAs` | T para campos fórmula | La definición la da el usuario |
| `description` | — | Vacío por defecto (proceso del usuario) |
| `inlineHelpText` | — | Vacío por defecto |
| `required` | — | `false` por defecto; si `true`, el campo **no** admite FLS explícita en el Permission Set |
| `unique` / `externalId` | — | `false` por defecto |

**No** se setea `trackHistory`, `trackFeedHistory` ni `defaultValue` salvo pedido
explícito.

## 2. `PermissionSet` — uno por tanda (default `PC_Demos_Campos`)

Ruta: `force-app/main/default/permissionsets/<Nombre>.permissionset-meta.xml`

| Elemento | Obligatorio | Nota |
|---|---|---|
| `label` | T | Legible, p. ej. "PC Demos Campos" |
| `hasActivationRequired` | N | `false` |
| `fieldPermissions` (uno por campo no requerido) | N (crítico) | `field` = `<Objeto>.<ApiName>`, `readable=true`, `editable=true` |

Sin este Permission Set el campo queda **invisible para todos** tras el deploy
(diferencia clave contra el asistente de Setup — ver `fls-and-layouts.md`). Si el
Permission Set ya existe en el org: retrieve → unión de `fieldPermissions` →
redeploy. Nunca lo reemplaces con un archivo que solo tenga los campos nuevos.

Post-deploy: `sf org assign permset -n <Nombre>` al usuario que corre.

## 3. `Layout` — opcional, ON por defecto (replica el paso 4 del asistente)

Ruta: `force-app/main/default/layouts/<Objeto>-<NombreLayout>.layout-meta.xml`

| Elemento | Obligatorio | Nota |
|---|---|---|
| `layoutItems` (uno por campo, en la última `layoutSections`) | N | `behavior=Edit`, `field=<ApiName>` |

Se retrieve **todos** los layouts del objeto, se les agrega el campo, se
redeployan. Es edición de metadata compartida: listar los layouts afectados en la
Fase 3 y confirmar. El usuario puede pedir un subconjunto o saltear este paso.

---

## Sin equivalente en Metadata API

El check **"Agregar automáticamente a tipos de informe personalizados existentes"**
del asistente de Setup no se puede reproducir por deploy. Si los campos tienen que
aparecer en report types ya creados, es un paso manual — dejarlo en "Pendientes
manuales" del reporte final.

---

## Gate pre-write (Fase 3)

No se genera ni se deploya nada hasta que:

1. Cada campo tiene `type`, `object` y todos sus obligatorios técnicos.
2. Ningún API name derivado colisiona con un campo existente (Fase 2).
3. El usuario vio la tabla completa (campos + Permission Set + layouts) y dio un
   "sí" explícito.

## Verificación post-write (Fase 6)

1. `FieldDefinition` — el campo existe con ese `QualifiedApiName`.
2. `FieldPermissions` — `PermissionsRead` / `PermissionsEdit` en el Permission Set
   para cada campo no requerido.
3. `Layout` (si aplicaba) — el `layoutItem` quedó.

Cualquier campo que no pase los tres puntos **no se reporta como creado**.
