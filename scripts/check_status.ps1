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

Write-Host "=== 2. Worker Heartbeat, Organizer & Live DB Counts + Network MB ===" -ForegroundColor Cyan
$env:WB_ROOT = $Root
@'
import json, os, pathlib, sqlite3, sys
root = pathlib.Path(os.environ["WB_ROOT"])
sys.path.insert(0, str(root))
from engines.backfill_organizer import count_remaining_organizable_chats
from engines.net_meter import get_network_usage_summary

ws = root / "state" / "worker_status.json"
if ws.is_file():
    print("worker_status.json:", ws.read_text(encoding="utf-8").strip())
os_p = root / "state" / "organizer_status.json"
if os_p.is_file():
    print("organizer_status.json:", os_p.read_text(encoding="utf-8").strip())
db = root / "state" / "pipeline.db"
if db.is_file():
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    con.execute("PRAGMA busy_timeout=15000;")
    tq = con.execute("SELECT COUNT(*), SUM(CASE WHEN status IN ('complete','empty_closed') THEN 1 ELSE 0 END) FROM queue_chats WHERE queue_name='text_queue'").fetchone()
    mq = con.execute("SELECT COUNT(*), SUM(CASE WHEN status IN ('complete','empty_closed') THEN 1 ELSE 0 END) FROM queue_chats WHERE queue_name='media_queue'").fetchone()
    v_done = con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='voice' AND status='done'").fetchone()[0]
    i_done = con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='image' AND status='done'").fetchone()[0]
    ai_done = con.execute("SELECT COUNT(*) FROM chat_memories WHERE json_valid(ai_organized_json) AND json_extract(ai_organized_json, '$.status') = 'done'").fetchone()[0]
    con.close()
    org_rem = count_remaining_organizable_chats(root)
    print(f"text_queue: {tq[1]}/{tq[0]} | media_queue: {mq[1]}/{mq[0]} (remaining={mq[0]-mq[1]}) | voices_done={v_done} | images_done={i_done} | ai_organized_chats={ai_done} (organizable_done={org_rem['done']}/{org_rem['total_organizable']}, remaining={org_rem['remaining']})")
net = get_network_usage_summary(root)
print("network_usage:", json.dumps(net, ensure_ascii=False))
'@ | python -X utf8 -

Write-Host "=== 3. VAD Runtime (Python 3.12 subprocess: onnxruntime) ===" -ForegroundColor Cyan
py -3.12 -c "import onnxruntime;print('VAD runtime onnxruntime', onnxruntime.__version__)"

Write-Host "=== 4. Public Repo Security Gate ===" -ForegroundColor Cyan
python -X utf8 "$Root\cli.py" verify --public-repo
