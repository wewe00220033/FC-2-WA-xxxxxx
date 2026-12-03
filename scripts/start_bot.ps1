$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "==========================================================" -ForegroundColor Green
Write-Host " Telegram Smart Sales Bot (@Quotefromyour_bot) - Foreground Terminal" -ForegroundColor Green
Write-Host " Replies via FTS5 + Playbook + ChatGPT_Doko <-> ChatGPT_Shelby | Voice via Gemini" -ForegroundColor Gray
Write-Host " Press Ctrl+C anytime to stop safely." -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Green

& python -X utf8 -u "$Root\telegram_bot\smart_sales_bot.py"
