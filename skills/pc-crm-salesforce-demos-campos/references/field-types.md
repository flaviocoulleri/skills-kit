# Tipos de campo — XML y defaults

Plantillas de `CustomField` (Metadata API) por tipo. **`Text` y `Number` son el
caso principal** de este skill; el resto está para cuando la demo lo pida.

Todos los archivos arrancan con:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<CustomField xmlns="http://soap.sforce.com/2006/04/metadata">
    ...
</CustomField>
```

y siempre llevan `fullName`, `label` y `type`. Lo de abajo es lo específico de
cada tipo. Los defaults salen del proceso real del usuario (asistente de Setup,
tipo Texto).

---

## Text (default)

```xml
    <fullName>Marca_trade_in__c</fullName>
    <label>Marca trade-in</label>
    <type>Text</type>
    <length>255</length>
```

- `length` default **255** (máximo 255). Si el usuario no dice nada, va 255.

## Number

```xml
    <fullName>Kilometraje__c</fullName>
    <label>Kilometraje</label>
    <type>Number</type>
    <precision>18</precision>
    <scale>0</scale>
```

- `precision` = dígitos totales, `scale` = decimales. `precision` incluye a
  `scale`. Default **18 / 0** (entero grande). Para 2 decimales: `precision=18`,
  `scale=2` (16 enteros + 2 decimales).

## TextArea (una línea larga, sin rich text)

```xml
    <type>TextArea</type>
```

- Sin `length` (fijo 255). Sin `visibleLines`.

## LongTextArea

```xml
    <type>LongTextArea</type>
    <length>32768</length>
    <visibleLines>5</visibleLines>
```

- `length` obligatorio (256–131072). `visibleLines` obligatorio.

## Checkbox

```xml
    <type>Checkbox</type>
    <defaultValue>false</defaultValue>
```

- `defaultValue` obligatorio (`true` / `false`).

## Date / DateTime

```xml
    <type>Date</type>
```

- Sin elementos extra. `DateTime` igual, cambia el `type`.

## Picklist

```xml
    <type>Picklist</type>
    <valueSet>
        <valueSetDefinition>
            <sorted>false</sorted>
            <value>
                <fullName>Nuevo</fullName>
                <label>Nuevo</label>
                <default>false</default>
            </value>
            <value>
                <fullName>Usado</fullName>
                <label>Usado</label>
                <default>false</default>
            </value>
        </valueSetDefinition>
    </valueSet>
```

- Los valores los da el usuario o se alinean a un campo existente (Fase 2). Nunca
  inventarlos. Para multi-select: `<type>MultiselectPicklist</type>` +
  `<visibleLines>N</visibleLines>`.

## Currency / Percent

```xml
    <type>Currency</type>
    <precision>18</precision>
    <scale>2</scale>
```

- Igual que `Number`. `Currency` default `scale=2`; `Percent` default `scale=0`.

## Email / Phone / Url

```xml
    <type>Email</type>
```

- Sin elementos extra.

## Lookup

```xml
    <type>Lookup</type>
    <referenceTo>Account</referenceTo>
    <relationshipLabel>Casos de demo</relationshipLabel>
    <relationshipName>Casos_de_demo</relationshipName>
    <deleteConstraint>SetNull</deleteConstraint>
```

- `referenceTo` debe existir en el org (validar en Fase 2). `relationshipName` sin
  `__c` y único en el objeto padre.

## Formula

```xml
    <type>Text</type>
    <formula>TEXT(Marca_trade_in__c) &amp; " / " &amp; TEXT(Kilometraje__c)</formula>
    <formulaTreatBlanksAs>BlankAsZero</formulaTreatBlanksAs>
```

- El `type` es el tipo de retorno (`Text`, `Number`, `Checkbox`, `Date`…). La
  fórmula la da el usuario tal cual; escapá `&`, `<`, `>` en el XML.

---

## Campos que este skill NO crea

Rollup summary (necesita Master-Detail y contexto de negocio), Geolocation,
Auto Number (cambia numeración del objeto), Encrypted Text (Shield). Si la demo
los necesita, derivá a `pc-crm-salesforce-field-creator`.
