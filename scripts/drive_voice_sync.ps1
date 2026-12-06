param(
    [ValidateSet('export', 'import')]
    [string]$Action = 'export',
    [string]$BundleDir = '',
    [int]$Limit = 0,
    [int]$BatchSize = 500,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
if (-not $BundleDir) {
    $BundleDir = Join-Path $Root 'workspaces\drive_voice_bundle'
}
Set-Location $Root

if ($Action -eq 'export') {
    $argsList = @('-X', 'utf8', "$Root\cli.py", 'export-voice-drive', '--out-dir', $BundleDir, '--limit', "$Limit", '--batch-size', "$BatchSize")
    if ($DryRun) {
        $argsList += '--dry-run'
    }
} else {
    if ($DryRun) {
        Write-Host '-DryRun is available for export only.' -ForegroundColor Red
        exit 2
    }
    $argsList = @('-X', 'utf8', "$Root\cli.py", 'import-voice-drive', '--input-dir', $BundleDir)
}

& python @argsList
$rc = $LASTEXITCODE
if ($rc -eq 0 -and $Action -eq 'export' -and -not $DryRun) {
    Write-Host ""
    Write-Host "Bundle ready at: $BundleDir" -ForegroundColor Green
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Upload that folder to Google Drive (MyDrive)." -ForegroundColor Gray
    Write-Host "  2. Open Google Colab and run the cells from RUN_GUIDE.md (or README_COLAB_UPLOAD.md inside the folder)." -ForegroundColor Gray
    Write-Host "  3. Download 'outputs/' back into '$BundleDir\outputs' and run: .\scripts\drive_voice_sync.ps1 -Action import" -ForegroundColor Gray
}
exit $rc
