# Derivación y validación del API name

El asistente de Setup autocompleta "Nombre de campo" a partir de "Etiqueta de
campo". Este skill reproduce esa derivación con `scripts/derive_api_name.py`.

## Algoritmo

Sobre el label, en orden:

1. `trim` de espacios al inicio y al final.
2. Reemplazar cada corrida de caracteres **no alfanuméricos** por un solo `_`
   (espacios, guiones, `/`, `.`, `°`, `#`, etc.).
3. Transliterar acentos y `ñ` a ASCII (`á`→`a`, `ñ`→`n`, `ü`→`u`) para un API
   name estable.
4. Colapsar `__` repetidos a `_` y recortar `_` de las puntas.
5. Si queda vacío → `campo`.
6. Si empieza con dígito → anteponer `X`.
7. Recortar a **40 caracteres** (sin contar el sufijo); volver a recortar `_`
   final si quedó.
8. Agregar sufijo **`__c`**.

Se **conserva la capitalización del label** (no se pasa a lower ni a camelCase) —
así lo hace el asistente.

## Ejemplos

| Label | API name |
|---|---|
| `Marca trade-in` | `Marca_trade_in__c` |
| `Año del vehículo` | `Ano_del_vehiculo__c` |
| `N° de póliza` | `N_de_poliza__c` |
| `¿Tiene seguro?` | `Tiene_seguro__c` |
| `Precio (USD)` | `Precio_USD__c` |
| `2da visita` | `X2da_visita__c` |

## Validaciones (rechazar y volver a la Fase 1)

- **Genéricos**: `campo`, `campo1`, `test`, `dato`, `dato1`, `aux`, `tmp`, `x`,
  `field1`. Pedí un label descriptivo.
- **Reservados**: `Id`, `Name`, `Type`, `Owner`/`OwnerId`, `Email`, `Phone`,
  `Fax`, `Title`, `CurrencyIsoCode`, `RecordTypeId`, `CreatedDate`,
  `LastModifiedDate`, `IsDeleted`, `ParentId`, `SystemModstamp`. Salesforce
  rechaza el deploy.
- **Colisión**: el API name ya existe en el objeto (consulta `FieldDefinition` de
  la Fase 2). Preguntá si se reusa el campo existente, se renombra el nuevo, o se
  omite.
- **Longitud > 40**: se truncó — mostrá el nombre truncado y confirmá que sigue
  siendo claro, o pedí un label más corto.
- **Dos labels de la tanda derivan al mismo API name** (p. ej. `Precio (USD)` y
  `Precio USD`): avisá y pedí desambiguar.

## Uso del script

```bash
python scripts/derive_api_name.py "Marca trade-in" "Año del vehículo"
# 'Marca trade-in' -> Marca_trade_in__c
# 'Año del vehículo' -> Ano_del_vehiculo__c
```

Salida con `[!]` cuando hay warning (genérico, reservado, truncado).
