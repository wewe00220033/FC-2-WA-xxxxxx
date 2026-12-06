param(
    [int]$AutoReviewMin = 0,
    [switch]$AutoPush,
    [switch]$VoicesOnly,
    [switch]$SleepUntil11Am,
    [switch]$ExitOnQuota
)

$ErrorActionPreference = 'Stop'
if ($SleepUntil11Am -and $ExitOnQuota) {
    Write-Host "Use either -SleepUntil11Am or -ExitOnQuota, not both." -ForegroundColor Red
    exit 2
}

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " WhatsApp_Bridge_Concept - External Terminal Worker (0% IDE Quota)" -ForegroundColor Cyan
Write-Host " Voice: Gemini (voice_transcriber) | Vision & Chat Organizer: Doko <-> Shelby" -ForegroundColor Gray
if ($VoicesOnly) {
    Write-Host " Mode: VOICES ONLY (images parked as voices_done_images_pending)" -ForegroundColor Magenta
}
Write-Host " Press Ctrl+C anytime to pause safely (progress is saved per-item in SQLite)." -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Cyan

$argsList = @('-X', 'utf8', '-u', "$Root\engines\infinite_worker.py")
if ($AutoReviewMin -gt 0) {
    $argsList += @('--auto-review-min', "$AutoReviewMin")
    if ($AutoPush) {
        $argsList += '--auto-push'
    }
}
if ($VoicesOnly) {
    $argsList += '--voices-only'
}
if ($SleepUntil11Am) {
    $argsList += '--sleep-until-11am'
}
if ($ExitOnQuota) {
    $argsList += '--exit-on-quota'
}

& python @argsList
exit $LASTEXITCODE
