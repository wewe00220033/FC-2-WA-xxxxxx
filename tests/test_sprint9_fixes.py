import json
import sqlite3
from pathlib import Path


def _write_settings(root: Path) -> None:
    cfg = root / "config"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "settings.json").write_text(
        json.dumps(
            {
                "id_format": {"prefix": "WA", "digits": 6},
                "profiles": {"base_dir": "archive/profiles"},
                "paths": {"pipeline_db": "state/pipeline.db", "knowledge_dir": "archive/knowledge", "extracted_dir": "extracted"},
                "knowledge_mining": {
                    "business_menu_file": "archive/knowledge/business_menu_schema.json",
                    "pricing_history_file": "archive/knowledge/pricing_history.json",
                    "faq_file": "archive/knowledge/faq_patterns.json",
                    "pending_owner_questions_file": "state/pending_owner_questions.json",
                },
                "persona_guard": {"store_name": "سنيورة شهد", "owner_name": "سنيورة شهد", "handle": "#سنيورة_شهد"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def _make_pipeline(root: Path) -> sqlite3.Connection:
    state = root / "state"
    state.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(state / "pipeline.db")
    con.execute(
        "CREATE TABLE chat_memories(seq_num INTEGER, chat_row_id INTEGER, canonical_jid TEXT, primary_topic TEXT, summary_text TEXT, ai_organized_json TEXT, compacted_count INTEGER DEFAULT 4, updated_at TEXT DEFAULT '')"
    )
    con.execute("CREATE TABLE queue_chats(seq_num INTEGER, queue_name TEXT, status TEXT)")
    return con


def _ai(status="done", organized=None, provider="doko"):
    return json.dumps({"status": status, "provider": provider, "organized": organized or {}}, ensure_ascii=False)


def test_export_missing_transcripts_dry_run_does_not_write_and_real_export_is_clean(tmp_path):
    _write_settings(tmp_path)
    con = _make_pipeline(tmp_path)
    con.execute(
        "INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (1, 101, '201001112233@s.whatsapp.net', 'coins_fc', ?, ?)",
        ("عميل بيسأل عن 1000 عميل", _ai(organized={"summary_ar": "جاهز"})),
    )
    con.execute(
        "INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (2, 102, '201009998877@s.whatsapp.net', 'media_pending', 'لسه ميديا', ?)",
        (_ai(status="pending"),),
    )
    con.execute("INSERT INTO queue_chats(seq_num, queue_name, status) VALUES (1, 'text_queue', 'complete')")
    con.execute("INSERT INTO queue_chats(seq_num, queue_name, status) VALUES (2, 'media_queue', 'pending')")
    con.commit(); con.close()

    from engines.chat_organizer import export_missing_transcripts_from_memories

    dry = export_missing_transcripts_from_memories(tmp_path, dry_run=True)
    assert dry["ok"] is True
    assert dry["missing_found"] == 1
    assert dry["exported"] == 0
    assert not (tmp_path / "archive" / "transcripts").exists()

    real = export_missing_transcripts_from_memories(tmp_path, dry_run=False)
    assert real["exported"] == 1
    files = list((tmp_path / "archive" / "transcripts").glob("*.md"))
    assert len(files) == 1
    txt = files[0].read_text(encoding="utf-8")
    assert str(tmp_path) not in txt
    assert "media_pending" not in files[0].name


def test_audit_organized_memories_plain_signature_counts(tmp_path):
    _write_settings(tmp_path)
    con = _make_pipeline(tmp_path)
    con.execute("INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (1, 1, '1@s.whatsapp.net', 'x', 's', ?)", (_ai(status="local_fallback", organized={"role_guess": "general", "organizer_fallback": True}),))
    con.execute("INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (2, 2, '2@s.whatsapp.net', 'x', 's', ?)", (_ai(organized={"role_guess": "general"}),))
    con.execute("INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (3, 3, '3@s.whatsapp.net', 'x', 's', ?)", (_ai(organized={"role_guess": "supplier", "game_accounts": ["pc"]}),))
    con.execute("INSERT INTO queue_chats(seq_num, queue_name, status) VALUES (1, 'text_queue', 'complete')")
    con.commit(); con.close()

    from engines.chat_organizer import audit_organized_memories

    res = audit_organized_memories(tmp_path)
    assert res["chat_memories"] == 3
    assert res["plain_sig_count"] == 2
    assert res["plain_sig_with_fallback"] == 1


def test_complete_short_memory_exports_even_with_empty_topic(tmp_path):
    _write_settings(tmp_path)
    con = _make_pipeline(tmp_path)
    con.execute("INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (5, 55, '5@s.whatsapp.net', '', 'تمام', ?)", (_ai(organized={"summary_ar": "تمام"}),))
    con.execute("INSERT INTO queue_chats(seq_num, queue_name, status) VALUES (5, 'text_queue', 'complete')")
    con.commit(); con.close()

    from engines.chat_organizer import export_missing_transcripts_from_memories

    res = export_missing_transcripts_from_memories(tmp_path, dry_run=False)
    assert res["exported"] == 1
    assert list((tmp_path / "archive" / "transcripts").glob("chat_00005_id_55_general.md"))


def test_menu_catalog_faqs_and_market_word_no_hijack_no_cash_price(tmp_path):
    _write_settings(tmp_path)
    from engines.menu_catalog import DEFAULT_MENU_FAQS, lookup_menu_answer

    by_id = {f["faq_id"]: f for f in DEFAULT_MENU_FAQS}
    assert by_id["faq-market-open"]["intent"] == "market_access"
    assert by_id["faq-working-hours"]["intent"] == "working_hours"
    assert by_id["faq-minimum-quantity"]["intent"] == "min_quantity"
    assert lookup_menu_answer(tmp_path, "الماركت") is None
    ans = lookup_menu_answer(tmp_path, "هل الماركت مفتوح؟")
    assert ans and ans["intent"] == "market_access"
    assert "جنيه" not in ans["answer_ar"] and "ر.س" not in ans["answer_ar"]


def test_bot_brain_builder_ai_faq_cues_dedup_limit_and_coins_normalization(tmp_path):
    _write_settings(tmp_path)
    con = _make_pipeline(tmp_path)
    con.execute("CREATE TABLE media_items(msg_id INTEGER, rel_path TEXT, media_type TEXT, status TEXT, polished_text TEXT, updated_at TEXT)")
    for i in range(60):
        cue = "سعر المليون Coins كام؟" if i % 2 == 0 else f"سؤال مختلف {i} Coins"
        con.execute(
            "INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json, compacted_count) VALUES (?, ?, ?, 'coins_fc', 's', ?, 4)",
            (i + 1, i + 1, f'{i}@s.whatsapp.net', _ai(organized={"faq_cues": [cue]})),
        )
    con.commit(); con.close()

    from engines.bot_brain_builder import rebuild_bot_brain

    rebuild_bot_brain(tmp_path)
    brain = json.loads((tmp_path / "archive" / "knowledge" / "smart_qa_playbook.json").read_text(encoding="utf-8"))
    cues = brain["ai_discovered_faq_cues"]
    assert len(cues) <= 50
    assert len([c for c in cues if "سعر المليون" in c]) == 1
    assert any("EA FC Coins" in c for c in cues)


def test_rebuild_identity_index_memory_sync_toggle_and_no_profile_creation(tmp_path):
    _write_settings(tmp_path)
    con = _make_pipeline(tmp_path)
    ai = _ai(organized={"whatsapp_nicknames": ["أبو علي"], "role_guess": "buyer"})
    con.execute("INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (7, 77, '201234567890@s.whatsapp.net', 'coins_fc', 'رقمي 01234567890 ولقبي أبو علي', ?)", (ai,))
    con.commit(); con.close()

    from engines.profile_dual_store import rebuild_identity_index

    no_mem = rebuild_identity_index(tmp_path, sync_all_from_memories=False)
    assert no_mem["memories_indexed"] == 0
    with_mem = rebuild_identity_index(tmp_path, sync_all_from_memories=True)
    assert with_mem["memories_indexed"] == 1
    assert with_mem["db_identities_count"] >= 1
    assert not (tmp_path / "archive" / "profiles" / "smart").exists()


def test_upgrade_tracked_smart_profiles_schema_md_idempotent_and_public_clean(tmp_path):
    _write_settings(tmp_path)
    smart = tmp_path / "archive" / "profiles" / "smart"
    smart.mkdir(parents=True)
    fp = smart / "WA-000001.json"
    fp.write_text(json.dumps({"schema_version": "1.0", "profile_key": "WA-000001", "canonical_jid": "201234567890@s.whatsapp.net", "summary_ar": "من C:/Users/USER/private بيحب PC", "platforms": []}, ensure_ascii=False), encoding="utf-8")

    from engines.profile_dual_store import upgrade_tracked_smart_profiles

    first = upgrade_tracked_smart_profiles(tmp_path)
    second = upgrade_tracked_smart_profiles(tmp_path)
    data = json.loads(fp.read_text(encoding="utf-8"))
    md = fp.with_suffix(".md").read_text(encoding="utf-8")
    assert first["ok"] is True and first["upgraded"] == 1
    assert second["ok"] is True and second["upgraded"] == 0 and second["already_v11"] == 1 and second["md_updated"] == 0
    assert data["schema_version"] == "1.1"
    assert "PC" in data["platforms"]
    assert "C:/Users/USER" not in json.dumps(data, ensure_ascii=False)
    assert "C:/Users/USER" not in md


def test_cli_new_commands_with_tmp_root(monkeypatch, capsys, tmp_path):
    _write_settings(tmp_path)
    con = _make_pipeline(tmp_path)
    con.execute("INSERT INTO chat_memories(seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json) VALUES (1, 10, '201001112233@s.whatsapp.net', 'coins_fc', 'ملخص', ?)", (_ai(organized={"role_guess": "general"}),))
    con.execute("INSERT INTO queue_chats(seq_num, queue_name, status) VALUES (1, 'text_queue', 'complete')")
    con.commit(); con.close()

    import cli

    monkeypatch.setattr(cli, "ROOT", tmp_path)
    for argv in (["audit-org"], ["sync-temporal", "--limit", "50"], ["rebuild-index", "--upgrade-tracked"], ["export-missing-transcripts", "--dry-run"]):
        assert cli.main(argv) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True
