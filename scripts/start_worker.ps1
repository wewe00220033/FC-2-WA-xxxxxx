param(
    [int]$AutoReviewMin = 0,
    [switch]$AutoPush
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " WhatsApp_Bridge_Concept - External Terminal Worker (0% IDE Quota)" -ForegroundColor Cyan
Write-Host " Voice: Gemini (voice_transcriber) | Vision & Chat Organizer: Doko <-> Shelby" -ForegroundColor Gray
Write-Host " Press Ctrl+C anytime to pause safely (progress is saved per-item in SQLite)." -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Cyan

$argsList = @('-X', 'utf8', '-u', "$Root\engines\infinite_worker.py")
if ($AutoReviewMin -gt 0) {
    $argsList += @('--auto-review-min', "$AutoReviewMin")
    if ($AutoPush) {
        $argsList += '--auto-push'
    }
}

& python @argsList
