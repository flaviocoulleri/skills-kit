# Helpers probados en cg2 (2026-10-05) para escribir en Consumer Goods Cloud desde PowerShell.
# Uso:  . "<ruta-skill>\scripts\cg_helpers.ps1" ; $global:CgOrg = 'cg2'
#
# Por qué existen (todos son gotchas reales de corridas anteriores):
# - El tool Bash no puede invocar `sf` en esta máquina ("C:\Program" no se reconoce): usar PowerShell.
# - `sf` imprime un warning de actualización por stderr: se descarta con 2>$null y se une el stdout antes de ConvertFrom-Json.
# - `sf api request rest --body <archivo>` toma el path como texto literal: el body va por stdin con `--body -`.
# - `sf` lee el body como Latin-1: todo carácter no-ASCII se escapa como \uXXXX ANTES de mandarlo (CgEscape).
#   El tool Write convierte los \uXXXX que escribas a mano en caracteres reales, por eso el escape se hace acá, en runtime.
# - Un `&` en la URL rompe la llamada (pasa por cmd): no usar query strings con varios parámetros; borrar de a un registro.
# - `$pid` es variable reservada de PowerShell: no usarla como variable de loop.

if (-not $global:CgOrg) { $global:CgOrg = 'cg2' }

function CgEscape([string]$json) {
  [regex]::Replace($json, '[^\x00-\x7f]', { param($m) '\u{0:x4}' -f [int][char]$m.Value })
}

# SOQL -> registros (o lanza el mensaje de error).
function CgQuery([string]$soql, [switch]$Tooling) {
  $args2 = @('data','query','-o',$global:CgOrg,'-q',$soql,'--json')
  if ($Tooling) { $args2 += '-t' }
  $raw = (& sf @args2 2>$null) -join "`n"
  $o = $raw | ConvertFrom-Json
  if ($o.status -ne 0) { throw "SOQL: $($o.message)" }
  , @($o.result.records)
}

# Llamada REST genérica con body como objeto PowerShell (hashtable/array). Devuelve el JSON parseado.
function CgRest([string]$method, [string]$path, $body) {
  if ($null -ne $body) {
    $json = CgEscape ($body | ConvertTo-Json -Depth 8 -Compress)
    $out = ($json | sf api request rest $path --method $method --body - -o $global:CgOrg 2>$null | Out-String)
  } else {
    $out = (sf api request rest $path --method $method -o $global:CgOrg 2>$null | Out-String)
  }
  if ($out.Trim()) { $out | ConvertFrom-Json } else { $null }
}

# Inserta un registro. Devuelve el Id o lanza el error.
function CgInsert([string]$sobject, [hashtable]$fields) {
  $r = CgRest 'POST' "/services/data/v62.0/sobjects/$sobject" $fields
  if ($r.id) { return $r.id }
  throw "INSERT $sobject : " + ((@($r) | % { $_.message }) -join ' / ')
}

# Composite (hasta 200 registros). $records = lista de hashtables, cada una con 'attributes'=@{type=...}.
# Devuelve la lista de resultados (id/success/errors) en el mismo orden.
function CgComposite([string]$method, [array]$records, [bool]$allOrNone = $false) {
  $r = CgRest $method '/services/data/v62.0/composite/sobjects' @{ allOrNone = $allOrNone; records = $records }
  , @($r)
}

function CgRec([string]$type, [hashtable]$fields) { $h = @{ attributes = @{ type = $type } }; $fields.Keys | % { $h[$_] = $fields[$_] }; $h }

# Borra de a un registro (el DELETE composite con ?ids=...&allOrNone= se rompe por el &).
function CgDelete([string]$sobject, [string]$id) {
  $o = ((sf data delete record -s $sobject -i $id -o $global:CgOrg --json 2>$null) -join "`n") | ConvertFrom-Json
  $o.status -eq 0
}

# Sube un archivo local y lo vincula a uno o más registros. Devuelve el ContentDocumentId.
function CgUploadFile([string]$path, [string]$title, [string[]]$linkTo) {
  $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($path))
  $cv = CgInsert 'ContentVersion' @{ Title = $title; PathOnClient = [IO.Path]::GetFileName($path); VersionData = $b64; FirstPublishLocationId = $linkTo[0] }
  $doc = (CgQuery "SELECT ContentDocumentId FROM ContentVersion WHERE Id='$cv'")[0].ContentDocumentId
  foreach ($t in ($linkTo | Select-Object -Skip 1)) { [void](CgInsert 'ContentDocumentLink' @{ ContentDocumentId = $doc; LinkedEntityId = $t; ShareType = 'V' }) }
  $doc
}

# Verifica que un texto con tildes quedó bien guardado: compara largo esperado vs guardado.
# Si el guardado es más largo, se corrompió (cada tilde pasó a 2 caracteres tipo "Ã³").
function CgCheckText([string]$expected, [string]$stored) { $expected.Length -eq $stored.Length }
