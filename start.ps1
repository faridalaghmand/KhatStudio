param([int]$Port = 8030)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'))) {
    throw 'Run setup.ps1 once to install this project in its own virtual environment.'
}
Push-Location $PSScriptRoot
try { & '.\.venv\Scripts\python.exe' -B run.py --port $Port }
finally { Pop-Location }
