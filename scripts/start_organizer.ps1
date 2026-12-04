param(
    [int]$BatchSize = 30,
    [int]$MaxBatches = 0,
    [switch]$IncludePendingMedia,
    [int]$WatchSec = 0
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " WhatsApp_Bridge_Concept - Dual Organizer (0% IDE Quota)" -ForegroundColor Cyan
Write-Host " Parallel Providers: ChatGPT_Doko <-> ChatGPT_Shelby" -ForegroundColor Gray
Write-Host " Real HTTP Bandwidth Metering + SQLite WAL Checkpoints" -ForegroundColor Gray
Write-Host " Press Ctrl+C anytime to pause cleanly without losing progress." -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Cyan

$argsList = @('-X', 'utf8', '-u', "$Root\cli.py", 'run-organizer', '--batch-size', "$BatchSize")
if ($MaxBatches -gt 0) {
    $argsList += @('--max-batches', "$MaxBatches")
}
if ($IncludePendingMedia) {
    $argsList += '--include-pending-media'
}
if ($WatchSec -gt 0) {
    $argsList += @('--watch-sec', "$WatchSec")
}

& python @argsList
