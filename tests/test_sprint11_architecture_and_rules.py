# -*- coding: utf-8 -*-
"""Sprint 11: physical System Rules v1 enforcement, config-driven parity, and regression fixes."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import shutil
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.bot_brain_builder import rebuild_bot_brain  # noqa: E402
from engines.deal_flow import advance_deal_flow, deal_stage_for_slots  # noqa: E402
from engines.domain_registry import (  # noqa: E402
    get_order_flow_spec,
    get_payment_calc_method,
    normalize_payment_channel,
)
from engines.drive_media_bundle import export_media_drive_bundle, import_media_drive_outputs  # noqa: E402
from engines.menu_catalog import sync_business_menu_catalog  # noqa: E402
from engines.order_ops import cancel_order, close_order, is_terminal_state, register_order_intent  # noqa: E402
from engines.pipeline_orchestrator import build_sequential_queues, run_queue_batch  # noqa: E402
from engines.profile_dual_store import (  # noqa: E402
    _clean_linked_entities,
    upgrade_tracked_smart_profiles,
    upsert_smart_profile,
)
from guards.integrity_guard import validate_project  # noqa: E402
from telegram_bot.simulator import generate_smart_reply  # noqa: E402


def _make_config_sandbox(tmp_path: pathlib.Path, *, order_enabled: bool = False, shadow: bool = True) -> pathlib.Path:
    settings = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    settings["order_flow"]["enabled"] = order_enabled
    settings["order_flow"]["shadow_mode"] = shadow
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    return tmp_path


def test_system_rules_v1_present_at_top_and_guard_fails_if_removed_or_moved(tmp_path):
    assert validate_project(ROOT)["ok"] is True

    # Build lightweight real-repo copy to verify physical enforcement failures
    for rel in ("cli.py", "AGENTS.md", "NEW_CHAT_HANDOFF.md", "PROMPTS_PACK.md", "TOOLS_AUDIT_AND_TARGETS.md", "DECISIONS_HISTORY.md"):
        shutil.copy2(ROOT / rel, tmp_path / rel)
    (tmp_path / "OpenCode").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "OpenCode" / "INDEX.md", tmp_path / "OpenCode" / "INDEX.md")
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "config" / "settings.json", tmp_path / "config" / "settings.json")
    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    for sf in ("decisions_history.json", "id_counter.json"):
        if (ROOT / "state" / sf).is_file():
            shutil.copy2(ROOT / "state" / sf, tmp_path / "state" / sf)
    (tmp_path / "archive").mkdir(parents=True, exist_ok=True)
    if (ROOT / "archive" / "registry.json").is_file():
        (tmp_path / "archive" / "registry.json").write_text(json.dumps({"key_to_id": {}, "entities": {}}), encoding="utf-8")

    # Fails if System Rules block is moved away from top of AGENTS.md
    agents_orig = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# Wrong Title First\n\n" + agents_orig, encoding="utf-8")
    res_moved = validate_project(tmp_path)
    assert res_moved["ok"] is False
    assert any("very top of AGENTS.md" in e for e in res_moved["errors"])

    # Fails if System Rules block is deleted from OpenCode/INDEX.md
    (tmp_path / "AGENTS.md").write_text(agents_orig, encoding="utf-8")
    (tmp_path / "OpenCode" / "INDEX.md").write_text("# No rules", encoding="utf-8")
    res_missing = validate_project(tmp_path)
    assert res_missing["ok"] is False
    assert any("System Rules v1 block missing in OpenCode/INDEX.md" in e for e in res_missing["errors"])


def test_usdt_normalization_and_settings_parity_guard(tmp_path):
    root = _make_config_sandbox(tmp_path)
    spec = get_order_flow_spec(root)
    assert "Binance USDT" in spec["payment_channels"]
    assert "USDT" not in spec["payment_channels"]
    for alias in ("USDT", "Binance / USDT", "باينانس", "كريبتو"):
        assert normalize_payment_channel(root, alias) == "Binance USDT"
        assert get_payment_calc_method(root, alias) == "binance_usdt"

    # Physical guard must reject drift back to non-canonical 'USDT' in settings.json
    settings = json.loads((root / "config" / "settings.json").read_text(encoding="utf-8"))
    settings["order_flow"]["payment_channels"] = ["InstaPay", "USDT"]
    (root / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
    bad = validate_project(root)
    assert bad["ok"] is False
    assert any("non-canonical 'USDT'" in e for e in bad["errors"])


def test_dynamic_settings_override_drives_deal_flow_menu_and_brain(tmp_path):
    root = _make_config_sandbox(tmp_path)
    settings = json.loads((root / "config" / "settings.json").read_text(encoding="utf-8"))
    settings["order_flow"]["amount_range"] = {"min_label": "100K", "max_label": "80M"}
    settings["order_flow"]["payment_channels"] = ["InstaPay", "Telda", "Binance USDT"]
    (root / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")

    sync_business_menu_catalog(root)
    menu_doc = json.loads((root / "archive" / "knowledge" / "business_menu_schema.json").read_text(encoding="utf-8"))
    assert menu_doc["amount_range"] == {"min_label": "100K", "max_label": "80M"}
    assert menu_doc["payment_channels"] == ["InstaPay", "Telda", "Binance USDT"]
    assert len(menu_doc["order_flow_fingerprint"]) == 16

    (root / "state").mkdir(exist_ok=True)
    rebuild_bot_brain(root)
    pb = json.loads((root / "archive" / "knowledge" / "smart_qa_playbook.json").read_text(encoding="utf-8"))
    assert pb["amount_range"] == {"min_label": "100K", "max_label": "80M"}
    assert pb["payment_channels"] == ["InstaPay", "Telda", "Binance USDT"]
    st = deal_stage_for_slots(
        intent="sell_coins",
        slots={"platform": "PC", "market_open": "yes", "amount": "1M", "transfer_type": "فوري", "payment_method": "USDT"},
        confirmed=True,
        root=str(root),
    )
    assert st["slots"]["payment_method"] == "Binance USDT"


def test_deal_flow_payload_after_open_order_or_prior_confirm_goes_stage4(tmp_path):
    root = _make_config_sandbox(tmp_path, order_enabled=True, shadow=False)
    slots = {"platform": "PC", "market_open": "yes", "amount": "1M", "transfer_type": "فوري", "payment_method": "InstaPay"}

    # Turn 1 creates open order (Stage 5 waiting for account payload)
    t1 = advance_deal_flow(root, user_id=501, user_text="يلا ننفذ تمام", intent="sell_coins", slots=slots)
    assert t1["stage"] == 5

    # Turn 2 submits email+password WITHOUT repeating "تمام" -> MUST advance to Stage 4, NOT regress to Stage 3
    t2 = advance_deal_flow(root, user_id=501, user_text="ahmed@gmail.com باسورد MySecret12", intent="sell_coins", slots=slots)
    assert t2["stage"] == 4
    assert t2["stage_name"] == "account_intake"
    act_types = [a["type"] for a in t2["actions"]]
    assert "reuse_existing_order" in act_types
    assert "advance_account_intake" in act_types

    # Same invariant holds in shadow_mode via prior_confirmed
    shadow_root = _make_config_sandbox(tmp_path / "shadow", order_enabled=False, shadow=True)
    ts = advance_deal_flow(
        shadow_root,
        user_id=502,
        user_text="ahmed@gmail.com باسورد MySecret12",
        intent="sell_coins",
        slots=slots,
        prior_confirmed=True,
    )
    assert ts["stage"] == 4


def test_simulator_suggests_payment_method_without_autofill_and_keeps_platform(tmp_path):
    root = _make_config_sandbox(tmp_path)
    upsert_smart_profile(
        root,
        profile_key="tg_601",
        updates={
            "chat_row_id": 0,
            "canonical_jid": "tg_601@telegram",
            "platforms": ["Xbox"],
            "payment_methods": ["Vodafone Cash"],
            "interactions_count": 2,
        },
    )
    out = generate_smart_reply(root, user_id=601, user_text="عايز ابيع 1M الماركت مفتوح فوري بكام؟", use_llm=False, persist_profile=False)
    assert out["slots"].get("platform") == "Xbox"
    assert "payment_method" not in out["slots"]
    assert out["deal_stage"] == 2
    assert any("Vodafone Cash" in s for s in out["profile_suggestions"])


def test_order_ops_close_cancel_and_single_active_order_lock(tmp_path):
    root = _make_config_sandbox(tmp_path, order_enabled=True, shadow=False)
    r1 = register_order_intent(root, customer_id=701, transfer_speed="instant", now_ts=1000)
    r2 = register_order_intent(root, customer_id=701, transfer_speed="normal", now_ts=1010)
    assert r2["order_id"] == r1["order_id"]
    assert r2.get("reused_open_order") is True

    closed = close_order(root, order_id=r1["order_id"], state="completed", note="done")
    assert closed["ok"] is True and is_terminal_state(root, closed["state"])

    r3 = register_order_intent(root, customer_id=701, transfer_speed="normal", now_ts=1020)
    assert r3["order_id"] != r1["order_id"]
    cancelled = cancel_order(root, order_id=r3["order_id"], note="client_cancelled")
    assert cancelled["state"] == "cancelled" and is_terminal_state(root, "cancelled")


def test_profile_upgrade_removes_generic_ad_suppliers_and_bumps_updated_at(tmp_path):
    root = _make_config_sandbox(tmp_path)
    cleaned = _clean_linked_entities(["بيعلنوا عن خدمات FC", "جملة خالد"], root=root)
    assert cleaned == ["جملة خالد"]

    (root / "state").mkdir(exist_ok=True)
    sqlite3.connect(str(root / "state" / "pipeline.db")).close()
    smart_dir = root / "archive" / "profiles" / "smart"
    smart_dir.mkdir(parents=True, exist_ok=True)
    prof_path = smart_dir / "chat_20_test.json"
    prof_path.write_text(
        json.dumps(
            {
                "schema_version": "1.1",
                "profile_key": "chat_20_test",
                "created_at": "2026-01-01T00:00:00+02:00",
                "updated_at": "2026-01-01T00:00:00+02:00",
                "chat_row_id": 20,
                "canonical_jid": "120363@g.us",
                "role_classification": "merchant_wa",
                "platforms": ["PC"],
                "payment_methods": ["InstaPay"],
                "linked_suppliers": ["بيعلنوا عن خدمات FC", "بيعلنوا عن خدمات"],
                "summary_ar": "منشور ترويجي",
                "known_summary_ar": "التصنيف: general | موردون: بيعلنوا عن خدمات",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    up = upgrade_tracked_smart_profiles(root)
    assert up["errors"] == []
    after = json.loads(prof_path.read_text(encoding="utf-8"))
    assert after["linked_suppliers"] == []
    assert "بيعلنوا" not in after["known_summary_ar"]
    assert "التصنيف: merchant_wa" in after["known_summary_ar"]
    assert after["updated_at"] != "2026-01-01T00:00:00+02:00"


def test_order_ops_reconciles_legacy_duplicates_and_enforces_index(tmp_path):
    from engines.chat_organizer import extract_local_full_scan_facts
    from engines.order_ops import _open_ops_db

    root = _make_config_sandbox(tmp_path, order_enabled=True, shadow=False)
    (root / "state").mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(root / "state" / "order_ops.db"))
    con.execute(
        """
        CREATE TABLE customer_orders (
            order_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, state TEXT NOT NULL,
            transfer_speed TEXT NOT NULL DEFAULT 'instant', followup_due_ts REAL NOT NULL,
            followup_count INTEGER NOT NULL DEFAULT 0, email TEXT NOT NULL DEFAULT '',
            has_password INTEGER NOT NULL DEFAULT 0, codes_verified INTEGER NOT NULL DEFAULT 0,
            initial_coins INTEGER NOT NULL DEFAULT 0, internal_withdrawn_coins INTEGER NOT NULL DEFAULT 0,
            last_observed_coins INTEGER NOT NULL DEFAULT 0, drift_flagged INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        )
        """
    )
    con.execute("CREATE TABLE coin_audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT NOT NULL, event_type TEXT NOT NULL, coins_value INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)")
    con.execute("INSERT INTO customer_orders(order_id, customer_id, state, followup_due_ts, updated_at) VALUES ('ORD-OLD', '999', 'awaiting_customer_send', 1000, '2026-01-01')")
    con.execute("INSERT INTO customer_orders(order_id, customer_id, state, followup_due_ts, updated_at) VALUES ('ORD-NEW', '999', 'need_password', 1000, '2026-01-02')")
    con.commit()
    con.close()

    reconciled = _open_ops_db(root)
    try:
        idx_sql = reconciled.execute("SELECT sql FROM sqlite_master WHERE type='index' AND name='idx_customer_one_active_order'").fetchone()
        assert idx_sql and "expired" in idx_sql[0]
        rows = dict(reconciled.execute("SELECT order_id, state FROM customer_orders WHERE customer_id='999'").fetchall())
        assert rows == {"ORD-OLD": "closed", "ORD-NEW": "need_password"}
    finally:
        reconciled.close()

    facts = extract_local_full_scan_facts([{"text_data": "عايز احول USDT و Binance"}], [])
    assert facts["payment_methods"] == ["Binance USDT"]


def test_image_drive_bundle_adapter_and_colab_atomic_retry(tmp_path, monkeypatch):
    root = _make_config_sandbox(tmp_path)
    w4b = root / "extracted" / "w4b"
    img_dir = w4b / "Media" / "WhatsApp Images"
    img_dir.mkdir(parents=True, exist_ok=True)
    (img_dir / "img_9.jpg").write_bytes(b"JPGDATA-9")
    dbp = w4b / "decrypted" / "msgstore.db"
    dbp.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(dbp))
    try:
        con.execute("CREATE TABLE jid (_id INTEGER PRIMARY KEY, raw_string TEXT)")
        con.execute("CREATE TABLE chat (_id INTEGER PRIMARY KEY, jid_row_id INTEGER, subject TEXT)")
        con.execute("CREATE TABLE message (_id INTEGER PRIMARY KEY, chat_row_id INTEGER, from_me INTEGER, timestamp INTEGER, text_data TEXT, message_type INTEGER)")
        con.execute("CREATE TABLE message_media (message_row_id INTEGER PRIMARY KEY, file_path TEXT)")
        con.execute("INSERT INTO jid VALUES (1, '2010@s.whatsapp.net')")
        con.execute("INSERT INTO chat VALUES (200, 1, 'Buyer')")
        con.execute("INSERT INTO message VALUES (9, 200, 0, 1700000000000, 'شوف الإيصال', 1)")
        con.execute("INSERT INTO message_media VALUES (9, 'Media/WhatsApp Images/img_9.jpg')")
        con.commit()
    finally:
        con.close()
    build_sequential_queues(root, db_path=dbp)
    run_queue_batch(root, queue_name="media_queue", batch_size=5, dry_run=True, db_path=dbp)

    bundle = root / "workspaces" / "img_bundle"
    exp = export_media_drive_bundle(root, out_dir=bundle, kind="image", dry_run=False)
    assert exp["exported_count"] == 1
    assert (bundle / "batch_001" / "seq_00001__chat_200__msg_9.jpg").is_file()

    # Seed a prior failed_retryable output JSON -> Colab MUST retry instead of skipping forever!
    out_dir = bundle / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(b"JPGDATA-9").hexdigest()
    (out_dir / "seq_00001__chat_200__msg_9.json").write_text(
        json.dumps({"msg_id": 9, "status": "failed_retryable", "error": "temp", "sha256": sha}), encoding="utf-8"
    )

    spec = importlib.util.spec_from_file_location("colab_transcribe_drive", ROOT / "scripts" / "colab_transcribe_drive.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    monkeypatch.setenv("GEMINI_API_KEYS", "K1")
    monkeypatch.setattr(mod, "_extract_image_with_gemini", lambda p, k: {"status": "done", "caption": "إيصال InstaPay بمبلغ كوينز", "model": "gemini-2.5-flash"})
    run_res = mod.run(bundle, sleep_sec=0)
    assert run_res["processed"] == 1
    assert (out_dir / "run_state.json").is_file()

    imp = import_media_drive_outputs(root, input_dir=bundle)
    assert imp["ok"] and imp["imported_count"] == 1
    p_con = sqlite3.connect(str(root / "state" / "pipeline.db"))
    try:
        row = p_con.execute("SELECT media_type, status, raw_text FROM media_items WHERE msg_id = 9").fetchone()
    finally:
        p_con.close()
    assert row == ("image", "done", "إيصال InstaPay بمبلغ كوينز")
    readme_txt = (bundle / "README_COLAB_UPLOAD.md").read_text(encoding="utf-8")
    assert "GEMINI_API_KEYS" in readme_txt and "colab_transcribe_drive.py" in readme_txt


def test_sprint12_worker_and_drive_helper_scripts_contracts():
    sw = (ROOT / "scripts" / "start_worker.ps1").read_text(encoding="utf-8")
    assert "$SleepUntil11Am -and $ExitOnQuota" in sw
    assert "exit $LASTEXITCODE" in sw
    sv = (ROOT / "scripts" / "start_voices_11am.ps1").read_text(encoding="utf-8")
    assert "-VoicesOnly -SleepUntil11Am" in sv
    dv = (ROOT / "scripts" / "drive_voice_sync.ps1").read_text(encoding="utf-8")
    assert "export-voice-drive" in dv and "import-voice-drive" in dv
    rg = (ROOT / "RUN_GUIDE.md").read_text(encoding="utf-8")
    assert "register_11am_voice_task.ps1 -Register" in rg
    assert "register_11am_voice_task.ps1 -Unregister" in rg
