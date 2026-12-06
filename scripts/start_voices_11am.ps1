$ErrorActionPreference = 'Stop'
$WorkerScript = Join-Path $PSScriptRoot 'start_worker.ps1'

& $WorkerScript -VoicesOnly -SleepUntil11Am
exit $LASTEXITCODE
