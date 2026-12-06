# -*- coding: utf-8 -*-
"""Sprint 10C: voices-only pipeline pass, Cairo 11:00 wake clock, and Drive/Colab voice bundle."""

import datetime
import hashlib
import json
import pathlib
import sqlite3
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli  # noqa: E402
from engines.drive_media_bundle import export_voice_drive_bundle, import_voice_drive_outputs  # noqa: E402
from engines.infinite_worker import seconds_until_next_cairo_time  # noqa: E402
from engines.pipeline_orchestrator import run_queue_batch  # noqa: E402
from engines.store import _CAIRO_TZ  # noqa: E402


def _write_settings(tmp_path: pathlib.Path) -> None:
    base = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "settings.json").write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")


def _make_msgstore(tmp_path: pathlib.Path, media_root: pathlib.Path) -> pathlib.Path:
    db_dir = tmp_path / "extracted" / "w4b" / "decrypted"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = db_dir / "msgstore.db"
    con = sqlite3.connect(str(db_path))
    con.execute("CREATE TABLE chat(_id INTEGER PRIMARY KEY, jid_row_id INTEGER, subject TEXT DEFAULT '', hidden INTEGER DEFAULT 0)")
    con.execute("CREATE TABLE jid(_id INTEGER PRIMARY KEY, user TEXT, server TEXT, raw_string TEXT)")
    con.execute(
        "CREATE TABLE message(_id INTEGER PRIMARY KEY, chat_row_id INTEGER, from_me INTEGER, "
        "timestamp INTEGER, message_type INTEGER, text_data TEXT)"
    )
    con.execute("CREATE TABLE message_media(message_row_id INTEGER PRIMARY KEY, file_path TEXT)")
    con.execute("INSERT INTO jid VALUES (1, '201001112233', 's.whatsapp.net', '201001112233@s.whatsapp.net')")
    con.execute("INSERT INTO chat VALUES (101, 1, '', 0)")
    con.execute("INSERT INTO message VALUES (1, 101, 0, 1700000000000, 0, 'سلام عليكم')")
    con.execute("INSERT INTO message VALUES (2, 101, 0, 1700000001000, 2, '')")
    con.execute("INSERT INTO message VALUES (3, 101, 0, 1700000002000, 1, '')")
    con.execute("INSERT INTO message_media VALUES (2, 'Media/voice_2.opus')")
    con.execute("INSERT INTO message_media VALUES (3, 'Media/image_3.jpg')")
    con.commit()
    con.close()

    (media_root / "Media").mkdir(parents=True, exist_ok=True)
    (media_root / "Media" / "voice_2.opus").write_bytes(b"OPUSDATA-2")
    (media_root / "Media" / "image_3.jpg").write_bytes(b"JPEGDATA-3")
    return db_path


def _prepare_workspace(tmp_path: pathlib.Path) -> pathlib.Path:
    _write_settings(tmp_path)
    media_root = tmp_path / "extracted" / "w4b"
    return _make_msgstore(tmp_path, media_root)


def _voice_fn(path):
    return {"status": "done", "raw": "صوت خام", "polished": "صوت مهذب", "provider": "gemini", "model": "test", "error": ""}


def _vision_fn(path):
    return {"status": "done", "raw": "صورة خام", "polished": "صورة مهذبة", "provider": "doko", "model": "test", "error": ""}


def _status(tmp_path: pathlib.Path, seq_num: int = 1) -> str:
    con = sqlite3.connect(str(tmp_path / "state" / "pipeline.db"))
    try:
        row = con.execute(
            "SELECT status FROM queue_chats WHERE queue_name='media_queue' AND seq_num=?", (seq_num,)
        ).fetchone()
    finally:
        con.close()
    return str(row[0]) if row else ""


def _media_rows(tmp_path: pathlib.Path) -> dict[int, tuple]:
    con = sqlite3.connect(str(tmp_path / "state" / "pipeline.db"))
    try:
        rows = con.execute("SELECT msg_id, media_type, status, provider, raw_text, polished_text FROM media_items").fetchall()
    finally:
        con.close()
    return {int(r[0]): r for r in rows}


def _run(tmp_path, db_path, *, voices_only):
    return run_queue_batch(
        tmp_path,
        queue_name="media_queue",
        batch_size=5,
        dry_run=False,
        allow_api_calls=True,
        voice_fn=_voice_fn,
        vision_fn=_vision_fn,
        chat_organize_fn=lambda text: {"status": "skipped", "organized": {}, "provider": "test"},
        db_path=db_path,
    ) if not voices_only else run_queue_batch(
        tmp_path,
        queue_name="media_queue",
        batch_size=5,
        dry_run=False,
        allow_api_calls=True,
        voice_fn=_voice_fn,
        vision_fn=_vision_fn,
        chat_organize_fn=lambda text: {"status": "skipped", "organized": {}, "provider": "test"},
        db_path=db_path,
        voices_only=True,
    )


def test_voices_only_pass_parks_chat_and_leaves_image_untouched(tmp_path):
    db_path = _prepare_workspace(tmp_path)
    res = _run(tmp_path, db_path, voices_only=True)
    assert res["processed_count"] >= 1
    assert _status(tmp_path) == "voices_done_images_pending"
    rows = _media_rows(tmp_path)
    assert rows[2][2] == "done" and rows[2][1] == "voice"
    assert 3 not in rows or rows[3][2] != "done"


def test_voices_only_never_calls_vision_fn(tmp_path):
    db_path = _prepare_workspace(tmp_path)
    calls = []

    def spy_vision(path):
        calls.append(str(path))
        return _vision_fn(path)

    run_queue_batch(
        tmp_path,
        queue_name="media_queue",
        batch_size=5,
        dry_run=False,
        allow_api_calls=True,
        voice_fn=_voice_fn,
        vision_fn=spy_vision,
        chat_organize_fn=lambda text: {"status": "skipped", "organized": {}, "provider": "test"},
        db_path=db_path,
        voices_only=True,
    )
    assert calls == []


def test_full_pass_after_voices_only_completes_the_chat(tmp_path):
    db_path = _prepare_workspace(tmp_path)
    _run(tmp_path, db_path, voices_only=True)
    assert _status(tmp_path) == "voices_done_images_pending"
    _run(tmp_path, db_path, voices_only=False)
    assert _status(tmp_path) == "complete"
    rows = _media_rows(tmp_path)
    assert rows[3][2] == "done" and rows[3][1] == "image"


def test_seconds_until_next_cairo_time_before_and_after_eleven():
    before = datetime.datetime(2026, 12, 6, 9, 30, tzinfo=_CAIRO_TZ)
    assert seconds_until_next_cairo_time(11, 0, now_dt=before) == pytest.approx(1.5 * 3600)
    after = datetime.datetime(2026, 12, 6, 11, 0, 30, tzinfo=_CAIRO_TZ)
    secs = seconds_until_next_cairo_time(11, 0, now_dt=after)
    assert 23 * 3600 < secs <= 24 * 3600
    exact = datetime.datetime(2026, 12, 6, 11, 0, 0, tzinfo=_CAIRO_TZ)
    assert seconds_until_next_cairo_time(11, 0, now_dt=exact) == pytest.approx(24 * 3600)
    custom = seconds_until_next_cairo_time(11, 5, now_dt=before)
    assert custom == pytest.approx(1.5 * 3600 + 300)


def test_export_voice_drive_bundle_dry_run_writes_nothing(tmp_path):
    _prepare_workspace(tmp_path)
    db_path = tmp_path / "extracted" / "w4b" / "decrypted" / "msgstore.db"
    run_queue_batch(tmp_path, queue_name="media_queue", batch_size=5, dry_run=True, db_path=db_path)
    out_dir = tmp_path / "workspaces" / "bundle"
    res = export_voice_drive_bundle(tmp_path, out_dir=out_dir, dry_run=True)
    assert res["ok"] and res["dry_run"] is True
    assert res["selected_count"] == 1 and res["exported_count"] == 0
    assert not out_dir.exists()


def test_export_voice_drive_bundle_real_copies_batch_manifest_and_no_secrets(tmp_path):
    _prepare_workspace(tmp_path)
    db_path = tmp_path / "extracted" / "w4b" / "decrypted" / "msgstore.db"
    run_queue_batch(tmp_path, queue_name="media_queue", batch_size=5, dry_run=True, db_path=db_path)
    (tmp_path / "voice_transcriber").mkdir(parents=True, exist_ok=True)
    (tmp_path / "voice_transcriber" / "glossary.json").write_text("{}", encoding="utf-8")
    (tmp_path / "voice_transcriber" / "roles.json").write_text("{}", encoding="utf-8")
    (tmp_path / "voice_transcriber" / "glossary.py").write_text("# glossary\n", encoding="utf-8")
    (tmp_path / "voice_transcriber" / "keys.json").write_text('{"keys": ["TOP_SECRET"]}', encoding="utf-8")
    (tmp_path / "voice_transcriber" / ".env").write_text("GEMINI_API_KEYS=secret", encoding="utf-8")
    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts" / "colab_transcribe_drive.py").write_text("# colab\n", encoding="utf-8")

    out_dir = tmp_path / "workspaces" / "bundle"
    res = export_voice_drive_bundle(tmp_path, out_dir=out_dir, dry_run=False)
    assert res["exported_count"] == 1
    copied = out_dir / "batch_001" / "seq_00001__chat_101__msg_2.opus"
    assert copied.is_file() and copied.read_bytes() == b"OPUSDATA-2"
    assert (out_dir / "glossary.json").is_file()
    assert (out_dir / "roles.json").is_file()
    assert (out_dir / "glossary.py").is_file()
    assert (out_dir / "colab_transcribe_drive.py").is_file()
    assert (out_dir / "README_COLAB_UPLOAD.md").is_file()
    assert not list(out_dir.rglob("keys.json"))
    assert not list(out_dir.rglob(".env"))

    manifest = [json.loads(l) for l in (out_dir / "manifest.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(manifest) == 1
    assert manifest[0]["sha256"] == hashlib.sha256(b"OPUSDATA-2").hexdigest()
    assert manifest[0]["bundle_rel_path"] == "batch_001/seq_00001__chat_101__msg_2.opus"


def _export_for_import(tmp_path):
    _prepare_workspace(tmp_path)
    db_path = tmp_path / "extracted" / "w4b" / "decrypted" / "msgstore.db"
    run_queue_batch(tmp_path, queue_name="media_queue", batch_size=5, dry_run=True, db_path=db_path)
    out_dir = tmp_path / "workspaces" / "bundle"
    export_voice_drive_bundle(tmp_path, out_dir=out_dir, dry_run=False)
    (out_dir / "outputs").mkdir(parents=True, exist_ok=True)
    return out_dir


def test_import_voice_drive_outputs_applies_raw_polished_and_is_idempotent(tmp_path):
    out_dir = _export_for_import(tmp_path)
    sha = hashlib.sha256(b"OPUSDATA-2").hexdigest()
    (out_dir / "outputs" / "seq_00001__chat_101__msg_2.json").write_text(
        json.dumps({"msg_id": 2, "status": "done", "raw_text": "كلام خام", "polished_text": "كلام مهذب", "sha256": sha}, ensure_ascii=False),
        encoding="utf-8",
    )
    res = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res["ok"] and res["imported_count"] == 1 and res["errors"] == []
    rows = _media_rows(tmp_path)
    assert rows[2][2] == "done" and rows[2][3] == "drive_colab"
    assert rows[2][4] == "كلام خام" and rows[2][5] == "كلام مهذب"

    res2 = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res2["imported_count"] == 1
    con = sqlite3.connect(str(tmp_path / "state" / "pipeline.db"))
    try:
        cnt = int(con.execute("SELECT COUNT(*) FROM media_items WHERE msg_id = 2").fetchone()[0])
    finally:
        con.close()
    assert cnt == 1


def test_import_voice_drive_outputs_fills_missing_polished_via_glossary(tmp_path):
    out_dir = _export_for_import(tmp_path)
    (out_dir / "outputs" / "seq_00001__chat_101__msg_2.json").write_text(
        json.dumps({"msg_id": 2, "status": "done", "raw_text": "كوينز بلايستيشن", "polished_text": "", "sha256": hashlib.sha256(b"OPUSDATA-2").hexdigest()}, ensure_ascii=False),
        encoding="utf-8",
    )
    res = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res["ok"] and res["imported_count"] == 1
    rows = _media_rows(tmp_path)
    assert rows[2][5].strip() != ""


def test_import_voice_drive_outputs_rejects_broken_sha256(tmp_path):
    out_dir = _export_for_import(tmp_path)
    (out_dir / "outputs" / "seq_00001__chat_101__msg_2.json").write_text(
        json.dumps({"msg_id": 2, "status": "done", "raw_text": "x", "polished_text": "y", "sha256": "deadbeef"}, ensure_ascii=False),
        encoding="utf-8",
    )
    res = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res["ok"] is False
    assert any("sha256 mismatch" in e for e in res["errors"])
    assert res["imported_count"] == 0
    rows = _media_rows(tmp_path)
    assert 2 not in rows or rows[2][3] != "drive_colab"


def test_cli_export_and_import_voice_drive_commands(tmp_path, monkeypatch, capsys):
    _prepare_workspace(tmp_path)
    db_path = tmp_path / "extracted" / "w4b" / "decrypted" / "msgstore.db"
    run_queue_batch(tmp_path, queue_name="media_queue", batch_size=5, dry_run=True, db_path=db_path)
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    out_dir = tmp_path / "workspaces" / "cli_bundle"

    rc = cli.main(["export-voice-drive", "--out-dir", str(out_dir), "--limit", "5", "--batch-size", "500"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["exported_count"] == 1
    assert (out_dir / "batch_001" / "seq_00001__chat_101__msg_2.opus").is_file()

    sha = hashlib.sha256(b"OPUSDATA-2").hexdigest()
    (out_dir / "outputs").mkdir(parents=True, exist_ok=True)
    (out_dir / "outputs" / "seq_00001__chat_101__msg_2.json").write_text(
        json.dumps({"msg_id": 2, "status": "done", "raw_text": "a", "polished_text": "b", "sha256": sha}, ensure_ascii=False),
        encoding="utf-8",
    )
    rc2 = cli.main(["import-voice-drive", "--input-dir", str(out_dir)])
    assert rc2 == 0
    payload2 = json.loads(capsys.readouterr().out)
    assert payload2["imported_count"] == 1


def test_register_11am_task_script_is_manual_and_uses_voices_only_flags():
    script = (ROOT / "scripts" / "register_11am_voice_task.ps1").read_text(encoding="utf-8")
    assert "-VoicesOnly" in script and "-SleepUntil11Am" in script
    assert "11:05" in script
    worker = (ROOT / "scripts" / "start_worker.ps1").read_text(encoding="utf-8")
    for flag in ("$VoicesOnly", "$SleepUntil11Am", "$ExitOnQuota"):
        assert flag in worker
