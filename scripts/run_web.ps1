$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot
$env:PYTHONPATH = Join-Path $ProjectRoot "src"

Write-Host "Starting SecLens-MSP at http://127.0.0.1:8501"
python -m seclens web --host 127.0.0.1 --port 8501

