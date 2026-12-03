param(
    [switch]$PrioritySmallOnly,
    [switch]$ForceMtp
)
$ErrorActionPreference = "Stop"
$destMedia = "D:\WhatsApp_Bridge_Concept\extracted\w4b\Media"
New-Item -ItemType Directory -Path $destMedia -Force | Out-Null

$env:ADB_LIBUSB = "1"
$adbCandidates = @(
    "F:\Users\pc\AppData\Local\Android\Sdk\platform-tools\adb.exe",
    "D:\SMS\.hRhRhRhRhRhR\tools\adb.exe",
    "D:\اندرويد\adb.exe"
)
$adb = $adbCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($adb -and -not $ForceMtp) {
    $rawLines = @(& $adb devices 2>$null)
    $unauth = $rawLines | Select-String "\tunauthorized$"
    if ($unauth) {
        Write-Host "Phone detected via ADB ($adb with ADB_LIBUSB=1), waiting for authorization!" -ForegroundColor Yellow
        Write-Host "Unlock your Honor phone and tap 'Allow USB debugging' (Always allow from this computer), then re-run this script." -ForegroundColor Yellow
        exit 3
    }
    $devs = $rawLines | Select-String "\tdevice$"
    if ($devs) {
        Write-Host "ADB device authorized ($adb)! Pulling WhatsApp Business/Media at full USB speed..." -ForegroundColor Green
        & $adb pull "/sdcard/Android/media/com.whatsapp.w4b/WhatsApp Business/Media" "D:\WhatsApp_Bridge_Concept\extracted\w4b"
        if ($LASTEXITCODE -eq 0) {
            Write-Host "ADB MEDIA PULL COMPLETE!" -ForegroundColor Green
            exit 0
        }
    }
}

Write-Host "ADB not connected as 'device' -> using chunked MTP CopyHere..." -ForegroundColor Yellow
$shell = New-Object -ComObject Shell.Application
$phone = $shell.NameSpace(17).Items() | Where-Object { $_.Name -eq "z" } | Select-Object -First 1
if (-not $phone) { Write-Host "Phone 'z' not found"; exit 2 }
$storage = $phone.GetFolder.Items() | Select-Object -First 1
function Get-ChildFolder($folderItem, [string]$name) {
    return ($folderItem.GetFolder.Items() | Where-Object { $_.Name -eq $name } | Select-Object -First 1)
}
$w4b = Get-ChildFolder (Get-ChildFolder (Get-ChildFolder (Get-ChildFolder $storage "Android") "media") "com.whatsapp.w4b") "WhatsApp Business"
$med = Get-ChildFolder $w4b "Media"

$smallDirs = @(
    "WhatsApp Business Audio",
    "WhatsApp Business Documents",
    "WhatsApp Business Video Notes",
    "WhatsApp Business Video",
    "WhatsApp Business Quick Reply Attachments",
    "WhatsApp Business Profile Photos"
)
$heavyDirs = @(
    "WhatsApp Business Voice Notes",
    "WhatsApp Business Images"
)
$targets = if ($PrioritySmallOnly) { $smallDirs } else { $smallDirs + $heavyDirs }

$all = @($med.GetFolder.Items())
foreach ($t in $targets) {
    $folder = $all | Where-Object { $_.Name -eq $t } | Select-Object -First 1
    if (-not $folder) { continue }
    $outSub = Join-Path $destMedia $t
    New-Item -ItemType Directory -Path $outSub -Force | Out-Null
    $outNs = $shell.NameSpace($outSub)
    $children = @($folder.GetFolder.Items())
    Write-Host ("MTP copying " + $t + " (" + $children.Count + " top items)...")
    foreach ($c in $children) {
        $outNs.CopyHere($c, 20)
    }
}
Write-Host "MEDIA PULL COMPLETE!"
