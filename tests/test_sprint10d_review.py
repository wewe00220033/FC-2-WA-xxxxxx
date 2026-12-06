# -*- coding: utf-8 -*-
"""Sprint 10D: review fixes for Drive import, Colab key rotation, deal-flow guards, and secret redaction."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.deal_flow import _extract_backup_codes, advance_deal_flow  # noqa: E402
from engines.drive_media_bundle import import_voice_drive_outputs  # noqa: E402
from telegram_bot.simulator import generate_smart_reply  # noqa: E402
from tests.test_sprint10_deal_flow import _full_slots, _root  # noqa: E402
from tests.test_sprint10_voice_drive import _export_for_import, _media_rows  # noqa: E402


# ---------- #1 import skips non-done / empty outputs ----------

def _write_output(out_dir: pathlib.Path, payload: dict) -> None:
    (out_dir / "outputs" / "seq_00001__chat_101__msg_2.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_import_skips_failed_status_without_error(tmp_path):
    out_dir = _export_for_import(tmp_path)
    sha = hashlib.sha256(b"OPUSDATA-2").hexdigest()
    _write_output(out_dir, {"msg_id": 2, "status": "failed", "error": "quota", "sha256": sha})
    res = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res["ok"] is True and res["imported_count"] == 0 and res["skipped_count"] == 1
    rows = _media_rows(tmp_path)
    assert 2 not in rows or rows[2][3] != "drive_colab"


def test_import_skips_done_with_empty_text(tmp_path):
    out_dir = _export_for_import(tmp_path)
    sha = hashlib.sha256(b"OPUSDATA-2").hexdigest()
    _write_output(out_dir, {"msg_id": 2, "status": "done", "raw_text": "  ", "polished_text": "", "sha256": sha})
    res = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res["imported_count"] == 0 and res["skipped_count"] == 1 and res["errors"] == []


# ---------- #3 sha256 required when manifest carries one ----------

def test_import_rejects_missing_sha256_when_manifest_has_it(tmp_path):
    out_dir = _export_for_import(tmp_path)
    _write_output(out_dir, {"msg_id": 2, "status": "done", "raw_text": "x", "polished_text": "y"})
    res = import_voice_drive_outputs(tmp_path, input_dir=out_dir)
    assert res["ok"] is False and res["imported_count"] == 0
    assert any("sha256" in e for e in res["errors"])


# ---------- #4 Colab key rotation on quota ----------

def _load_colab_module():
    spec = importlib.util.spec_from_file_location("colab_transcribe_drive", ROOT / "scripts" / "colab_transcribe_drive.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _make_bundle(tmp_path: pathlib.Path) -> pathlib.Path:
    bundle = tmp_path / "bundle"
    (bundle / "batch_001").mkdir(parents=True)
    audio = bundle / "batch_001" / "seq_00001__chat_101__msg_2.opus"
    audio.write_bytes(b"OPUSDATA-2")
    item = {"msg_id": 2, "bundle_rel_path": "batch_001/seq_00001__chat_101__msg_2.opus", "sha256": hashlib.sha256(b"OPUSDATA-2").hexdigest()}
    (bundle / "manifest.jsonl").write_text(json.dumps(item) + "\n", encoding="utf-8")
    return bundle


def test_colab_default_model_is_gemini_25_flash():
    src = (ROOT / "scripts" / "colab_transcribe_drive.py").read_text(encoding="utf-8")
    assert 'os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")' in src
    assert "keys.json" not in src and "local_paths" not in src


def test_colab_rotates_to_next_key_on_quota(tmp_path, monkeypatch):
    mod = _load_colab_module()
    bundle = _make_bundle(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEYS", "K1,K2")
    used: list[str] = []

    def fake(audio_path, api_key):
        used.append(api_key)
        if api_key == "K1":
            return {"status": "failed", "error": "ResourceExhausted: 429 quota exceeded"}
        return {"status": "done", "raw_text": "نص", "model": "fake"}

    monkeypatch.setattr(mod, "_transcribe_with_gemini", fake)
    res = mod.run(bundle, sleep_sec=0)
    assert used == ["K1", "K2"]
    assert res["ok"] is True and res["processed"] == 1 and res["quota_stopped"] is False
    out = json.loads((bundle / "outputs" / "seq_00001__chat_101__msg_2.json").read_text(encoding="utf-8"))
    assert out["status"] == "done" and out["raw_text"] == "نص"


def test_colab_stops_only_when_all_keys_exhausted(tmp_path, monkeypatch):
    mod = _load_colab_module()
    bundle = _make_bundle(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEYS", "K1;K2")
    monkeypatch.setattr(mod, "_transcribe_with_gemini", lambda p, k: {"status": "failed", "error": "429 RESOURCE_EXHAUSTED"})
    res = mod.run(bundle, sleep_sec=0)
    assert res["ok"] is False and res["quota_stopped"] is True and res["processed"] == 0
    assert not (bundle / "outputs" / "seq_00001__chat_101__msg_2.json").exists()


def test_colab_quota_exception_is_caught_not_raised(tmp_path, monkeypatch):
    mod = _load_colab_module()
    monkeypatch.setenv("GEMINI_MODEL", "any")

    class _FakeGenai:
        def configure(self, api_key):
            pass

        def upload_file(self, p):
            raise RuntimeError("429 quota exceeded")

    monkeypatch.setitem(sys.modules, "google", type(sys)("google"))
    monkeypatch.setitem(sys.modules, "google.generativeai", _FakeGenai())
    res = mod._transcribe_with_gemini(tmp_path / "x.opus", "K")
    assert res["status"] == "failed" and "429" in res["error"]


# ---------- #5 reuse open order instead of duplicating ----------

def test_second_turn_reuses_open_order(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    text = "يلا ننفذ a@b.com باسورد secret"
    first = advance_deal_flow(root, user_id=77, user_text=text, intent="sell_coins", slots=_full_slots())
    second = advance_deal_flow(root, user_id=77, user_text=text, intent="sell_coins", slots=_full_slots())
    assert first["actions"][0]["type"] == "register_order_intent"
    assert second["actions"][0]["type"] == "reuse_existing_order"
    assert second["actions"][0]["result"]["order_id"] == first["actions"][0]["result"]["order_id"]
    assert second["actions"][0]["result"]["transfer_speed"] == "instant"
    con = sqlite3.connect(str(root / "state" / "order_ops.db"))
    try:
        cnt, state = con.execute("SELECT COUNT(*), MAX(state) FROM customer_orders WHERE customer_id = '77'").fetchone()
    finally:
        con.close()
    assert int(cnt) == 1
    assert state == "need_codes"


# ---------- #6 backup-code regex ignores email/password tokens ----------

def test_backup_codes_ignore_email_and_password_tokens():
    codes = _extract_backup_codes("عايز ابيع 500K test1234@example.com باسورد Pass1234 A1B2 C3D4 password: Zz9988")
    assert codes == ["A1B2", "C3D4"]


# ---------- #8 questions are never confirmation / stage 4; pricing only when published ----------

def test_question_is_not_confirmation_or_stage_four(tmp_path):
    root = _root(tmp_path)
    for text in ("أبعت الايميل؟", "تمام؟", "ننفذ a@b.com?"):
        out = advance_deal_flow(root, user_id=8, user_text=text, intent="sell_coins", slots=_full_slots())
        assert out["stage"] == 3, text
        assert out["missing_slots"] == ["confirmation"]


def test_pricing_quote_only_when_published(tmp_path):
    root = _root(tmp_path)
    text = "يلا ننفذ"
    out = advance_deal_flow(root, user_id=9, user_text=text, intent="sell_coins", slots=_full_slots())
    assert out["pricing_quote"] is None
    (root / "state").mkdir(exist_ok=True)
    (root / "state" / "pricing_live.json").write_text(
        json.dumps({"published": True, "rates_per_1m": {"tier_large_1m_to_50m": 1000, "merchant_sell_per_1m": 1200}}), encoding="utf-8"
    )
    out2 = advance_deal_flow(root, user_id=9, user_text=text, intent="sell_coins", slots=_full_slots())
    assert isinstance(out2["pricing_quote"], dict)


# ---------- #9 raw password never persisted by simulator ----------

def test_simulator_never_persists_raw_password_anywhere(tmp_path):
    root = _root(tmp_path)
    secret = "HiddenPass77Zq"
    text = f"عندكم شحن ببجي؟ test@example.com باسورد {secret}"
    generate_smart_reply(root, user_id=12, user_text=text, use_llm=False, persist_profile=True)
    for p in list((root / "state").rglob("*")) + list((root / "archive").rglob("*") if (root / "archive").exists() else []):
        if p.is_file():
            assert secret.encode() not in p.read_bytes(), str(p)
