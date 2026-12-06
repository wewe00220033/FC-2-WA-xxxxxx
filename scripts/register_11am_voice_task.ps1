# Manual helper: register or remove a daily Windows Task Scheduler job that starts the
# voices-only worker at 11:05 (Cairo quota reset + 5 min). Never run automatically from chat.
param(
    [switch]$Register,
    [switch]$Unregister,
    [string]$TaskName = 'WhatsAppBridge_VoicesOnly_1105',
    [string]$At = '11:05'
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$StartScript = Join-Path $PSScriptRoot 'start_worker.ps1'

if ($Register -and $Unregister) {
    Write-Host "Use either -Register or -Unregister, not both." -ForegroundColor Red
    exit 2
}

if ($Unregister) {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "Removed scheduled task '$TaskName'." -ForegroundColor Green
    } else {
        Write-Host "Task '$TaskName' not found; nothing to remove." -ForegroundColor Yellow
    }
    exit 0
}

if (-not $Register) {
    Write-Host "Usage:" -ForegroundColor Cyan
    Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\register_11am_voice_task.ps1 -Register [-At 11:05]"
    Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\register_11am_voice_task.ps1 -Unregister"
    Write-Host "The task runs: start_worker.ps1 -VoicesOnly -SleepUntil11Am (daily, local machine time = Cairo)."
    exit 0
}

$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$StartScript`" -VoicesOnly -SleepUntil11Am" `
    -WorkingDirectory $Root
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 23)

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Description 'WhatsApp_Bridge_Concept voices-only worker (sleeps until next 11:00 Cairo on Gemini quota).' -Force | Out-Null
Write-Host "Registered '$TaskName' daily at $At -> $StartScript -VoicesOnly -SleepUntil11Am" -ForegroundColor Green
