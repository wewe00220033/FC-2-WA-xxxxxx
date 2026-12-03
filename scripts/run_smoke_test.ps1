param(
    [switch]$OfflineOnly
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "=== 1. Running Unit Tests ===" -ForegroundColor Cyan
python -X utf8 -m unittest discover -s "$Root\tests" -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n=== 2. Running End-to-End Smoke Check (Voice + Doko/Shelby Vision + Chat Organizer + Bot + Guard) ===" -ForegroundColor Cyan
if ($OfflineOnly) {
    python -X utf8 "$Root\cli.py" smoke-live --skip-live-api
} else {
    python -X utf8 "$Root\cli.py" smoke-live
}
