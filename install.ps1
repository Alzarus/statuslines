param(
  [switch]$Claude,
  [switch]$Agy,
  [switch]$All
)

$ErrorActionPreference = "Stop"

if (-not $Claude -and -not $Agy -and -not $All) {
  $All = $true
}
if ($All) {
  $Claude = $true
  $Agy = $true
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Today = Get-Date -Format "yyyyMMdd"

function Set-StatusLineJson {
  param(
    [string]$SettingsPath,
    [hashtable]$StatusLineConfig
  )

  if (Test-Path $SettingsPath) {
    Copy-Item $SettingsPath "$SettingsPath.bak-$Today" -Force
    $raw = Get-Content $SettingsPath -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) { $raw = "{}" }
    $json = $raw | ConvertFrom-Json
  } else {
    $json = [pscustomobject]@{}
  }

  $json | Add-Member -NotePropertyName "statusLine" -NotePropertyValue ([pscustomobject]$StatusLineConfig) -Force
  $json | ConvertTo-Json -Depth 10 | Set-Content -Path $SettingsPath -Encoding UTF8
}

if ($Claude) {
  if (-not (Get-Command jq -ErrorAction SilentlyContinue)) {
    Write-Warning "'jq' nao encontrado. Instale com: winget install jqlang.jq"
  }
  $claudeDir = Join-Path $env:USERPROFILE ".claude"
  New-Item -ItemType Directory -Path $claudeDir -Force | Out-Null
  Copy-Item (Join-Path $ScriptDir "claude\statusline-command.sh") (Join-Path $claudeDir "statusline-command.sh") -Force
  Set-StatusLineJson -SettingsPath (Join-Path $claudeDir "settings.json") -StatusLineConfig @{
    type    = "command"
    command = "bash ~/.claude/statusline-command.sh"
  }
  Write-Host "OK: statusline do Claude Code instalada em $claudeDir\statusline-command.sh"
}

if ($Agy) {
  if (-not (Get-Command python3 -ErrorAction SilentlyContinue) -and -not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Warning "Python 3 nao encontrado. A statusline do Antigravity CLI requer Python 3."
  }
  $agyDir = Join-Path $env:USERPROFILE ".gemini\antigravity-cli"
  New-Item -ItemType Directory -Path $agyDir -Force | Out-Null
  Copy-Item (Join-Path $ScriptDir "agy\statusline.py") (Join-Path $agyDir "statusline.py") -Force
  Set-StatusLineJson -SettingsPath (Join-Path $agyDir "settings.json") -StatusLineConfig @{
    type    = "command"
    command = "python3 ~/.gemini/antigravity-cli/statusline.py"
    enabled = $true
  }
  Write-Host "OK: statusline do Antigravity CLI instalada em $agyDir\statusline.py"
}
