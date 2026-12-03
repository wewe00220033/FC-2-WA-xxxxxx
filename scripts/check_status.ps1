$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "=== 1. Active Project Python Processes ===" -ForegroundColor Cyan
$procs = Get-CimInstance Win32_Process -Filter "name='python.exe' or name='pythonw.exe'" |
    Where-Object { $_.CommandLine -like '*WhatsApp_Bridge_Concept*' } |
    Select-Object ProcessId, Name, CommandLine
if ($procs) {
    $procs | Format-List
} else {
    Write-Host "No background WhatsApp_Bridge_Concept processes running (0% quota)." -ForegroundColor Yellow
}

Write-Host "=== 2. Worker Heartbeat & Live DB Counts ===" -ForegroundColor Cyan
$env:WB_ROOT = $Root
@'
import os, pathlib, sqlite3
root = pathlib.Path(os.environ["WB_ROOT"])
ws = root / "state" / "worker_status.json"
if ws.is_file():
    print("worker_status.json:", ws.read_text(encoding="utf-8").strip())
db = root / "state" / "pipeline.db"
if db.is_file():
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    tq = con.execute("SELECT COUNT(*), SUM(CASE WHEN status IN ('complete','empty_closed') THEN 1 ELSE 0 END) FROM queue_chats WHERE queue_name='text_queue'").fetchone()
    mq = con.execute("SELECT COUNT(*), SUM(CASE WHEN status IN ('complete','empty_closed') THEN 1 ELSE 0 END) FROM queue_chats WHERE queue_name='media_queue'").fetchone()
    v_done = con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='voice' AND status='done'").fetchone()[0]
    i_done = con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='image' AND status='done'").fetchone()[0]
    ai_done = con.execute("SELECT COUNT(*) FROM chat_memories WHERE ai_organized_json LIKE '%\"status\": \"done\"%'").fetchone()[0]
    print(f"text_queue: {tq[1]}/{tq[0]} | media_queue: {mq[1]}/{mq[0]} (remaining={mq[0]-mq[1]}) | voices_done={v_done} | images_done={i_done} | ai_organized_chats={ai_done}")
    con.close()
'@ | python -X utf8 -

Write-Host "=== 3. VAD Runtime (Python 3.12 subprocess: onnxruntime) ===" -ForegroundColor Cyan
py -3.12 -c "import onnxruntime;print('VAD runtime onnxruntime', onnxruntime.__version__)"

Write-Host "=== 4. Public Repo Security Gate ===" -ForegroundColor Cyan
python -X utf8 "$Root\cli.py" verify --public-repo
