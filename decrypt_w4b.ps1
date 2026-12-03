$ErrorActionPreference = "Stop"
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host " WhatsApp Business Crypt15 Offline Decrypter & Exporter  " -ForegroundColor Cyan
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Paste or type your 64-digit encryption key below (input is masked, never saved to disk):" -ForegroundColor Yellow
$sec = Read-Host -Prompt "64-digit key" -AsSecureString
$bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
try {
    $plain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
    $env:WA_64_KEY = $plain
    python -X utf8 "D:\WhatsApp_Bridge_Concept\cli.py" decrypt-w4b --key-env WA_64_KEY --export
} finally {
    $env:WA_64_KEY = $null
    [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}
