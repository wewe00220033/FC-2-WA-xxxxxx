# -*- coding: utf-8 -*-
"""Sprint 13: scheduled Google Drive (4 account lanes) import without manifest.jsonl via msgstore fallback."""

import hashlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.drive_media_bundle import import_media_drive_outputs, import_voice_drive_outputs  # noqa: E402
from engines.pipeline_orchestrator import run_queue_batch  # noqa: E402
from tests.test_sprint10_voice_drive import _export_for_import, _media_rows, _prepare_workspace  # noqa: E402

VN_NAME = "PTT-20260101-WA0001"
VN_REL = f"Media/WhatsApp Business Voice Notes/{VN_NAME}.opus"
MERGED_REL = "Media/PTT-merged-5.opus"


def _fallback_ws(tmp_path: pathlib.Path) -> pathlib.Path:
    db_path = _prepare_workspace(tmp_path)
    run_queue_batch(tmp_path, queue_name="media_queue", batch_size=5, dry_run=True, db_path=db_path)
    con = sqlite3.connect(str(db_path))
    con.execute("INSERT INTO message VALUES (4, 101, 0, 1700000003000, 2, '')")
    con.execute("INSERT INTO message_media VALUES (4, ?)", (VN_REL,))
    con.execute("INSERT INTO message VALUES (5, 202, 0, 1700000004000, 2, '')")
    con.execute("INSERT INTO message_media VALUES (5, ?)", (MERGED_REL,))
    con.commit()
    con.close()
    w4b = tmp_path / "extracted" / "w4b"
    (w4b / VN_REL).parent.mkdir(parents=True, exist_ok=True)
    (w4b / VN_REL).write_bytes(b"OPUSDATA-4")
    (w4b / MERGED_REL).write_bytes(b"OPUSDATA-5")
    in_dir = tmp_path / "gdrive" / "scheduled"
    (in_dir / "outputs").mkdir(parents=True, exist_ok=True)
    return in_dir


def _out(in_dir: pathlib.Path, name: str, payload: dict) -> None:
    (in_dir / "outputs" / name).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _seq_of(tmp_path: pathlib.Path, msg_id: int) -> int:
    con = sqlite3.connect(str(tmp_path / "state" / "pipeline.db"))
    try:
        return int(con.execute("SELECT queue_seq_num FROM media_items WHERE msg_id = ?", (msg_id,)).fetchone()[0])
    finally:
        con.close()


def test_legacy_manifest_mode_unchanged_and_reports_new_fields(tmp_path):
    out_dir = _export_for_import(tmp_path)
    sha = hashlib.sha256(b"OPUSDATA-2").hexdigest()
    _out(out_dir, "seq_00001__chat_101__msg_2.json", {"msg_id": 2, "status": "done", "raw_text": "a", "polished_text": "b", "sha256": sha})
    res = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res["ok"] and res["imported_count"] == 1 and res["mode"] == "manifest"
    assert res["md_fallback_count"] == 0 and res["by_account_lane"] == {"unassigned": 1}
    assert _media_rows(tmp_path)[2][3] == "drive_colab"


def test_fallback_resolves_by_msg_id_with_scheduled_provider(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "anything.json", {"msg_id": 2, "status": "done", "raw_text": "\u062e\u0627\u0645", "polished_text": "\u0645\u0647\u0630\u0628", "account_lane": "acc1"})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["mode"] == "msgstore_fallback" and res["imported_count"] == 1
    assert res["by_account_lane"] == {"acc1": 1}
    row = _media_rows(tmp_path)[2]
    assert row[2] == "done" and row[3] == "drive_scheduled" and row[4] == "\u062e\u0627\u0645"
    assert _seq_of(tmp_path, 2) == 1


def test_fallback_resolves_by_rel_path_with_voice_notes_prefix(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "x1.json", {"status": "done", "raw_text": "r", "polished_text": "p", "rel_path": f"{VN_NAME}.opus", "account_lane": "acc2"})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["imported_count"] == 1
    assert 4 in _media_rows(tmp_path)


def test_fallback_resolves_by_exact_rel_path(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "x2.json", {"status": "done", "raw_text": "r", "polished_text": "p", "rel_path": VN_REL})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["imported_count"] == 1 and 4 in _media_rows(tmp_path)


def test_fallback_resolves_by_file_stem_from_filename(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, f"{VN_NAME}.json", {"status": "done", "raw_text": "r", "polished_text": "p", "account_lane": "acc3"})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["imported_count"] == 1
    assert _media_rows(tmp_path)[4][3] == "drive_scheduled"
    assert _seq_of(tmp_path, 4) == 1


def test_fallback_unresolved_item_is_skipped_not_error(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "PTT-unknown-999.json", {"status": "done", "raw_text": "r", "polished_text": "p"})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["imported_count"] == 0 and res["skipped_count"] == 1


def test_fallback_queue_seq_via_merged_lids_json_or_zero(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "m5.json", {"msg_id": 5, "status": "done", "raw_text": "r", "polished_text": "p", "account_lane": "acc4"})
    import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert _seq_of(tmp_path, 5) == 0
    con = sqlite3.connect(str(tmp_path / "state" / "pipeline.db"))
    con.execute("UPDATE queue_chats SET merged_lids_json = ? WHERE seq_num = 1", (json.dumps({"chat_row_ids": [101, 202]}),))
    con.commit()
    con.close()
    import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert _seq_of(tmp_path, 5) == 1


def test_control_files_ignored_silently(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    for name in ("run_state.json", "_voices_index.json", "manifest.json"):
        _out(in_dir, name, {"status": "done", "msg_id": 2, "raw_text": "should-not-import"})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["errors"] == []
    assert res["imported_count"] == 0 and res["skipped_count"] == 0


def _md(msg_id: int, lane: str) -> str:
    return (
        "### METADATA\n```json\n" + json.dumps({"msg_id": msg_id, "account_lane": lane}) + "\n```\n\n"
        "### RAW_TRANSCRIPT\n\u0646\u0635 \u062e\u0627\u0645 \u0645\u0646 \u0627\u0644\u0645\u0627\u0631\u0643\u062f\u0627\u0648\u0646\n\n"
        "### POLISHED_TRANSCRIPT\n\u0646\u0635 \u0645\u0647\u0630\u0628 \u0645\u0646 \u0627\u0644\u0645\u0627\u0631\u0643\u062f\u0627\u0648\u0646\n"
    )


def test_md_fallback_imported_when_no_json(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    (in_dir / "outputs" / f"{VN_NAME}.md").write_text(_md(4, "acc2"), encoding="utf-8")
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["imported_count"] == 1 and res["md_fallback_count"] == 1
    row = _media_rows(tmp_path)[4]
    assert row[4] == "\u0646\u0635 \u062e\u0627\u0645 \u0645\u0646 \u0627\u0644\u0645\u0627\u0631\u0643\u062f\u0627\u0648\u0646"
    assert row[5] == "\u0646\u0635 \u0645\u0647\u0630\u0628 \u0645\u0646 \u0627\u0644\u0645\u0627\u0631\u0643\u062f\u0627\u0648\u0646"
    assert row[3] == "drive_scheduled"


def test_md_ignored_when_json_with_same_stem_exists(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    (in_dir / "outputs" / f"{VN_NAME}.md").write_text(_md(4, "acc2"), encoding="utf-8")
    _out(in_dir, f"{VN_NAME}.json", {"msg_id": 4, "status": "done", "raw_text": "json-raw", "polished_text": "json-pol", "account_lane": "acc2"})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["imported_count"] == 1 and res["md_fallback_count"] == 0 and res["skipped_count"] == 0
    assert _media_rows(tmp_path)[4][4] == "json-raw"


def test_fallback_sha256_checked_against_real_audio_file(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "bad.json", {"msg_id": 4, "status": "done", "raw_text": "r", "polished_text": "p", "sha256": "0" * 64})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] is False and res["imported_count"] == 0
    assert any("sha256 mismatch msg_id=4" in e for e in res["errors"])
    assert 4 not in _media_rows(tmp_path)
    _out(in_dir, "bad.json", {"msg_id": 4, "status": "done", "raw_text": "r", "polished_text": "p",
                              "sha256": hashlib.sha256(b"OPUSDATA-4").hexdigest().upper()})
    res2 = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res2["ok"] and res2["imported_count"] == 1


def test_four_account_lanes_aggregated_and_no_lane_keeps_drive_colab(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "a.json", {"msg_id": 2, "status": "done", "raw_text": "r", "account_lane": "acc1"})
    _out(in_dir, "b.json", {"msg_id": 4, "status": "done", "raw_text": "r", "account_lane": "acc2"})
    _out(in_dir, "c.json", {"msg_id": 5, "status": "done", "raw_text": "r", "account_lane": "  "})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["imported_count"] == 3
    assert res["by_account_lane"] == {"acc1": 1, "acc2": 1, "unassigned": 1}
    rows = _media_rows(tmp_path)
    assert rows[2][3] == "drive_scheduled" and rows[4][3] == "drive_scheduled" and rows[5][3] == "drive_colab"


def test_fallback_failed_status_skipped(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "f.json", {"msg_id": 2, "status": "failed", "account_lane": "acc1"})
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["imported_count"] == 0 and res["skipped_count"] == 1


def test_msgstore_opened_read_only_uri():
    src = (ROOT / "engines" / "drive_media_bundle.py").read_text(encoding="utf-8")
    assert src.count("?mode=ro") >= 2


def test_fallback_import_under_puzzle_force_stdlib(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    _out(in_dir, "a.json", {"msg_id": 2, "status": "done", "raw_text": "r", "polished_text": "p", "account_lane": "acc1"})
    env = dict(os.environ, PUZZLE_FORCE_STDLIB="1", PYTHONPATH=str(ROOT))
    code = (
        "import json, sys\n"
        "from engines.drive_media_bundle import import_media_drive_outputs\n"
        "r = import_media_drive_outputs(sys.argv[1], input_dir=sys.argv[2])\n"
        "print(json.dumps({k: r[k] for k in ('ok', 'mode', 'imported_count', 'by_account_lane')}))\n"
    )
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", code, str(tmp_path), str(in_dir)],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert payload == {"ok": True, "mode": "msgstore_fallback", "imported_count": 1, "by_account_lane": {"acc1": 1}}


def test_md_fallback_with_string_null_msg_id_resolves_via_stem(tmp_path):
    in_dir = _fallback_ws(tmp_path)
    md_txt = (
        "### METADATA\n"
        f"- file_stem: {VN_NAME}\n"
        "- msg_id: null\n"
        "- account_lane: pijsal1 | 0%\n\n"
        "### RAW_TRANSCRIPT\nخام نص ماركداون\n\n"
        "### POLISHED_TRANSCRIPT\nمنظم نص ماركداون\n"
    )
    (in_dir / "outputs" / f"{VN_NAME}.md").write_text(md_txt, encoding="utf-8")
    res = import_media_drive_outputs(tmp_path, input_dir=in_dir)
    assert res["ok"] and res["imported_count"] == 1 and res["md_fallback_count"] == 1
    assert _media_rows(tmp_path)[4][3] == "drive_scheduled"
