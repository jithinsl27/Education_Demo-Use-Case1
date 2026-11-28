# Education Demo Kit - setup for Windows (PowerShell)
#   powershell -ExecutionPolicy Bypass -File setup\setup.ps1          # models for your RAM
#   powershell -ExecutionPolicy Bypass -File setup\setup.ps1 -All     # also the 2nd model
param([switch]$All)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Say($m) { Write-Host "`n$m" -ForegroundColor Cyan }

Say "1/4 Checking Python"
# Prefer the "py" launcher; skip the fake python.exe that only opens the Microsoft Store.
$pyExe = $null; $pyArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) { $pyExe = "py"; $pyArgs = @("-3") }
else {
  $c = Get-Command python -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike "*WindowsApps*" } | Select-Object -First 1
  if ($c) { $pyExe = $c.Source }
}
if ($pyExe) { & $pyExe @pyArgs -c "import sys; sys.exit(sys.version_info < (3,10))" 2>$null }
if (-not $pyExe -or $LASTEXITCODE -ne 0) {
  Write-Host "Python 3.10+ not found. Install it with:" -ForegroundColor Yellow
  Write-Host "   winget install -e --id Python.Python.3.12"
  Write-Host "then CLOSE this window, open a new PowerShell and run this script again."
  exit 1
}
& $pyExe @pyArgs --version

Say "2/4 Checking Ollama"
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  $w = Get-Command winget -ErrorAction SilentlyContinue
  if ($w -and (Read-Host "Ollama not found. Install with winget? [Y/n]") -ne "n") {
    winget install -e --id Ollama.Ollama
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
  } else { Write-Host "Install Ollama from https://ollama.com/download then re-run."; exit 1 }
}
try { Invoke-RestMethod http://localhost:11434/api/version -TimeoutSec 3 | Out-Null }
catch { Write-Host "Starting Ollama..."; Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden; Start-Sleep 4 }
ollama --version

Say "3/4 Downloading the offline model(s) for your RAM"
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
$models = if ($ram -ge 15) { @("gemma3:4b","llama3.2:3b") } else { @("gemma3:1b","llama3.2:1b") }
Write-Host "RAM: $ram GB -> $($models -join ', ')"
ollama pull $models[0]
if ($All) { ollama pull $models[1] } else { Write-Host "(add -All to also pull $($models[1]))" }

Say "4/4 Config"
if (-not (Test-Path config.env)) { Copy-Item config.example.env config.env; Write-Host "Created config.env (add ONLINE_API_KEY for online mode)" }
else { Write-Host "config.env already exists" }

$ErrorActionPreference = "Continue"
& $pyExe @pyArgs setup\check_setup.py
Write-Host "`nRun the demos with:  $pyExe $($pyArgs -join ' ') demos\01_chat_offline.py" -ForegroundColor Green
