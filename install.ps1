# Instala/actualiza las skills en ~/.claude/skills (no borra las que ya tengas)
$src = Join-Path $PSScriptRoot 'skills'
$dst = Join-Path $env:USERPROFILE '.claude\skills'
New-Item -ItemType Directory -Force $dst | Out-Null
Get-ChildItem $src -Directory | ForEach-Object {
  Copy-Item $_.FullName $dst -Recurse -Force
  "ok  $($_.Name)"
}
"Listo. Reinicia Claude Code / la app para que las tome."
