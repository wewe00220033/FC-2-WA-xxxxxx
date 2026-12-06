# -*- coding: utf-8 -*-
"""Sprint 10A: linked-entity cleaning, known_summary_ar separation, and organizer v2 map-reduce."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.chat_organizer import extract_local_full_scan_facts, organize_chat_with_providers  # noqa: E402
from engines.profile_dual_store import (  # noqa: E402
    _clean_linked_entities,
    _extract_profile_features,
    upsert_smart_profile,
)


def _write_settings(root: pathlib.Path, **organizer_overrides) -> pathlib.Path:
    base_settings = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    organizer = dict(base_settings.get("chat_organizer") or {})
    organizer.update(organizer_overrides)
    base_settings["chat_organizer"] = organizer
    cfg_dir = root / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "settings.json").write_text(json.dumps(base_settings, ensure_ascii=False), encoding="utf-8")
    return cfg_dir / "settings.json"


def _messages(count: int, *, buried_index: int = -1, buried_text: str = "") -> list[dict]:
    out: list[dict] = []
    for i in range(count):
        text = buried_text if (buried_index >= 0 and i == buried_index) else f"رسالة عادية رقم {i} عن الكوينز"
        out.append({"msg_id": i + 1, "from_me": i % 2 == 0, "timestamp": 1700000000000 + i * 1000, "text_data": text})
    return out


def _compacted(messages: list[dict]) -> dict:
    return {
        "raw_messages_count": len(messages),
        "compacted_messages_count": len(messages),
        "greeting_noise_dropped": 0,
        "primary_topic": "coins_fc",
        "detected_topics": ["coins_fc"],
        "decision_cues": [],
        "raw_preview": "",
        "polished_compacted": "\n".join(str(m["text_data"]) for m in messages[:50]),
    }


def test_linked_entities_reject_persona_and_symbol_fragments(tmp_path):
    _write_settings(tmp_path)
    noisy = [
        "شهد السنيورة جروبات ات عاوزه تفاعل",
        "شهد ( السنيوره )`*",
        "ال",
        ".//مورد",
        "محمد الكبير",
    ]
    cleaned = _clean_linked_entities(noisy, root=tmp_path)
    assert "شهد السنيورة جروبات ات عاوزه تفاعل" not in cleaned
    assert "شهد ( السنيوره )`*" not in cleaned
    assert "محمد الكبير" in cleaned
    assert all("عاوز" not in item and "*" not in item and "`" not in item for item in cleaned)


def test_supplier_regex_word_boundary_rejects_grouped_plural(tmp_path):
    _write_settings(tmp_path)
    features = _extract_profile_features(
        canonical_jid="201001112233@s.whatsapp.net",
        raw_texts=["جروبات ات عاوزه تفاعل مع شهد السنيورة", "المورد كريم العوضي بيوفر كوينز"],
        nicknames=[],
        ai_organized=None,
        root=tmp_path,
    )
    suppliers = features["linked_suppliers"]
    assert not any("عاوز" in s or "تفاعل" in s for s in suppliers)
    assert any("كريم" in s for s in suppliers)


def test_known_summary_card_differs_from_narrative_summary_and_md(tmp_path):
    _write_settings(tmp_path)
    narrative = (
        "العميل بيشتري كوينز على البلايستيشن وبيدفع فودافون كاش، واتفقنا على التسليم فوري "
        "وبيسأل كتير عن الضمان وطريقة التحويل قبل ما يبعت."
    )
    profile = upsert_smart_profile(
        tmp_path,
        profile_key="chat_7001",
        updates={
            "summary_ar": narrative,
            "known_summary_ar": "التصنيف: customer_seller | المنصات: PS5 | الدفع: Vodafone Cash | النبرة: casual_egyptian",
            "platforms": ["PS5"],
            "payment_methods": ["Vodafone Cash"],
        },
    )
    known = profile["known_summary_ar"]
    assert known and known != profile["summary_ar"]
    assert len(known) <= 280
    md_text = (tmp_path / "archive" / "profiles" / "smart" / "chat_7001.md").read_text(encoding="utf-8")
    assert md_text.count(narrative) == 1


def test_known_summary_dropped_when_identical_to_summary(tmp_path):
    _write_settings(tmp_path)
    same = "عميل بيشتري كوينز بلايستيشن ويدفع فودافون كاش"
    profile = upsert_smart_profile(
        tmp_path,
        profile_key="chat_7002",
        updates={"summary_ar": same, "known_summary_ar": same},
    )
    assert profile["known_summary_ar"] == ""
    assert profile["summary_ar"] == same


def test_local_full_scan_finds_buried_fact_in_message_2500_of_5000(tmp_path):
    _write_settings(tmp_path)
    messages = _messages(5000, buried_index=2499, buried_text="الدفع هيكون انستاباي وكمية 750K على الاكس بوكس")
    facts = extract_local_full_scan_facts(messages, [], root_path=tmp_path)
    assert facts["messages_count"] == 5000
    assert "InstaPay" in facts["payment_methods"]
    assert "750K" in facts["quantities"]
    assert "Xbox" in facts["platforms"]
    assert facts["first_timestamp"] == 1700000000000
    assert facts["last_timestamp"] == 1700000000000 + 4999 * 1000


def test_map_reduce_runs_multiple_calls_with_two_tier_reduce(tmp_path):
    _write_settings(tmp_path, chunk_msg_limit=20, chunk_chars=1200, reduce_group_size=3, max_chunks_per_run=40)
    messages = _messages(300, buried_index=150, buried_text="اتفقنا على تيلدا وكمية 2M على البلايستيشن 5")
    calls: list[str] = []

    def ask_fn(prompt: str) -> dict:
        calls.append(prompt)
        return {"ok": True, "text": json.dumps({"summary_ar": "ملخص جزء", "role_guess": "customer_seller"}, ensure_ascii=False), "provider": "doko", "model": "test"}

    result = organize_chat_with_providers(
        seq_num=5,
        chat_row_id=55,
        combined_messages=messages,
        compacted=_compacted(messages),
        media_notes=[],
        allow_api_calls=True,
        ask_fn=ask_fn,
        root_path=tmp_path,
    )
    assert result["status"] == "done"
    assert result["organizer_version"] == 2
    assert result["chunks_total"] >= 10
    assert result["chunks_processed"] == result["chunks_total"]
    tier_calls = [c for c in calls if c.startswith("ادمج ملخصات الأجزاء التالية")]
    assert len(tier_calls) >= 2
    assert len(calls) > result["chunks_total"] + 1
    assert result["local_facts"]["messages_count"] == 300
    assert "Telda" in result["local_facts"]["payment_methods"]
    assert result["organized"]["local_facts"]["messages_count"] == 300


def test_chunk_checkpoint_resume_skips_completed_chunks(tmp_path):
    _write_settings(tmp_path, chunk_msg_limit=20, chunk_chars=1200, reduce_group_size=50, max_chunks_per_run=3)
    messages = _messages(200)
    compacted = _compacted(messages)
    saved: dict = {}
    first_calls: list[str] = []

    def ask_ok(prompt: str) -> dict:
        first_calls.append(prompt)
        return {"ok": True, "text": '{"summary_ar": "جزء", "role_guess": "general"}', "provider": "doko", "model": "t"}

    first = organize_chat_with_providers(
        seq_num=9, chat_row_id=99, combined_messages=messages, compacted=compacted, media_notes=[],
        allow_api_calls=True, ask_fn=ask_ok, root_path=tmp_path,
        checkpoint_fn=lambda cp: saved.update(cp),
    )
    assert first["status"] == "checkpoint_pending"
    assert first["chunks_processed"] == 3
    assert first["chunks_total"] > 3
    assert len(saved.get("chunk_summaries") or {}) == 3

    second_calls: list[str] = []

    def ask_second(prompt: str) -> dict:
        second_calls.append(prompt)
        return {"ok": True, "text": '{"summary_ar": "جزء", "role_guess": "general"}', "provider": "doko", "model": "t"}

    second = organize_chat_with_providers(
        seq_num=9, chat_row_id=99, combined_messages=messages, compacted=compacted, media_notes=[],
        allow_api_calls=True, ask_fn=ask_second, root_path=tmp_path,
        chunk_checkpoint=first["chunk_checkpoint"],
    )
    assert second["chunks_processed"] == first["chunks_processed"] + 3 or second["chunks_processed"] == second["chunks_total"]
    assert len(second_calls) <= 4


def test_small_chat_single_pass_keeps_legacy_fields(tmp_path):
    _write_settings(tmp_path)
    messages = _messages(10)
    calls: list[str] = []

    def ask_fn(prompt: str) -> dict:
        calls.append(prompt)
        return {
            "ok": True,
            "provider": "shelby",
            "model": "m1",
            "text": json.dumps(
                {
                    "summary_ar": "محادثة قصيرة",
                    "role_guess": "customer_seller",
                    "platforms": ["PS5"],
                    "payment_methods": ["Vodafone Cash"],
                    "transfer_speed": "فوري",
                    "supplier_cues": [],
                    "organized_sections": ["قسم"],
                },
                ensure_ascii=False,
            ),
        }

    result = organize_chat_with_providers(
        seq_num=1, chat_row_id=11, combined_messages=messages, compacted=_compacted(messages),
        media_notes=[], allow_api_calls=True, ask_fn=ask_fn, root_path=tmp_path,
    )
    assert len(calls) == 1
    assert result["status"] == "done"
    assert result["chunks_total"] == 1 and result["chunks_processed"] == 1
    assert result["organizer_version"] == 2
    for key in ("summary_ar", "role_guess", "platforms", "payment_methods", "transfer_speed", "supplier_cues", "organized_sections"):
        assert key in result["organized"]


def test_organizer_fallback_preserved_when_provider_fails(tmp_path):
    _write_settings(tmp_path)
    messages = _messages(8)
    result = organize_chat_with_providers(
        seq_num=2, chat_row_id=22, combined_messages=messages, compacted=_compacted(messages),
        media_notes=[], allow_api_calls=True,
        ask_fn=lambda prompt: {"ok": False, "text": "", "error": "provider_down"},
        root_path=tmp_path,
    )
    assert result["status"] == "local_fallback"
    assert result["organized"]["organizer_fallback"] is True
    assert result["local_facts"]["messages_count"] == 8


def _make_msgstore(root: pathlib.Path, *, message_count: int) -> pathlib.Path:
    db_path = root / "extracted" / "w4b" / "decrypted" / "msgstore.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    con.execute("CREATE TABLE jid (_id INTEGER PRIMARY KEY, type INTEGER, raw_string TEXT)")
    con.execute("CREATE TABLE jid_map (lid_row_id INTEGER PRIMARY KEY, jid_row_id INTEGER, sort_id INTEGER)")
    con.execute("CREATE TABLE chat (_id INTEGER PRIMARY KEY, jid_row_id INTEGER, subject TEXT)")
    con.execute("CREATE TABLE message (_id INTEGER PRIMARY KEY, chat_row_id INTEGER, from_me INTEGER, timestamp INTEGER, message_type INTEGER, text_data TEXT)")
    con.execute("CREATE TABLE message_media (message_row_id INTEGER, file_path TEXT, mime_type TEXT, media_duration INTEGER, media_caption TEXT)")
    con.execute("INSERT INTO jid VALUES (1, 0, '201001112233@s.whatsapp.net')")
    con.execute("INSERT INTO chat VALUES (101, 1, '')")
    rows = [(i + 1, 101, 0, 1700000000000 + i * 1000, 0, f'عايز كوينز اكس بوكس فودافون كاش رقم {i}') for i in range(message_count)]
    con.executemany("INSERT INTO message VALUES (?, ?, ?, ?, ?, ?)", rows)
    con.commit()
    con.close()
    return db_path


def _insert_cached_organizer(root: pathlib.Path, *, organizer_version: int, raw_count: int) -> None:
    from engines.memory_compactor import init_memory_fts

    con = sqlite3.connect(str(root / "state" / "pipeline.db"))
    init_memory_fts(con)
    ai_json = json.dumps(
        {"status": "done", "provider": "cached", "organized": {"summary_ar": "قديم", "role_guess": "general"}, "organizer_version": organizer_version},
        ensure_ascii=False,
    )
    con.execute(
        "INSERT OR REPLACE INTO chat_memories (seq_num, chat_row_id, canonical_jid, primary_topic, raw_count, compacted_count, noise_dropped, summary_text, ai_organized_json, updated_at)"
        " VALUES (1, 101, '201001112233@s.whatsapp.net', 'coins_fc', ?, ?, 0, 'ملخص', ?, '2026-12-06T00:00:00Z')",
        (raw_count, raw_count, ai_json),
    )
    con.commit()
    con.close()


@pytest.mark.parametrize(
    "force_version,expect_router_calls",
    [(0, 0), (2, 1)],
)
def test_force_reorganize_below_version_vs_default_cache(tmp_path, monkeypatch, force_version, expect_router_calls):
    import engines.pipeline_orchestrator as orch

    _write_settings(tmp_path)
    fake_db = _make_msgstore(tmp_path, message_count=120)
    orch.build_sequential_queues(tmp_path, db_path=fake_db)
    _insert_cached_organizer(tmp_path, organizer_version=1, raw_count=120)
    calls: list[str] = []

    class FakeRouter:
        def ask_text_with_failover(self, prompt: str, **kwargs) -> dict:
            calls.append(prompt)
            return {"ok": True, "provider": "fake", "model": "m", "text": '{"summary_ar":"جديد","role_guess":"customer_seller"}'}

    monkeypatch.setattr(orch, "_get_cached_vision_router", lambda root: FakeRouter())
    result = orch.run_queue_batch(
        tmp_path,
        queue_name="text_queue",
        batch_size=1,
        dry_run=False,
        allow_api_calls=True,
        db_path=fake_db,
        force_reorganize_below_version=force_version,
    )
    assert result["processed_count"] == 1
    assert len(calls) == expect_router_calls

    con = sqlite3.connect(str(tmp_path / "state" / "pipeline.db"))
    saved = json.loads(con.execute("SELECT ai_organized_json FROM chat_memories WHERE seq_num = 1").fetchone()[0])
    con.close()
    if force_version == 0:
        assert saved["provider"] == "cached"
    else:
        assert saved["provider"] == "fake"
        assert saved["organizer_version"] == 2


def test_force_reorganize_ignores_small_chats_under_61_messages(tmp_path, monkeypatch):
    import engines.pipeline_orchestrator as orch

    _write_settings(tmp_path)
    fake_db = _make_msgstore(tmp_path, message_count=60)
    orch.build_sequential_queues(tmp_path, db_path=fake_db)
    _insert_cached_organizer(tmp_path, organizer_version=1, raw_count=60)
    calls: list[str] = []

    class FakeRouter:
        def ask_text_with_failover(self, prompt: str, **kwargs) -> dict:
            calls.append(prompt)
            return {"ok": True, "provider": "fake", "model": "m", "text": '{"summary_ar":"جديد","role_guess":"customer_seller"}'}

    monkeypatch.setattr(orch, "_get_cached_vision_router", lambda root: FakeRouter())
    result = orch.run_queue_batch(
        tmp_path,
        queue_name="text_queue",
        batch_size=1,
        dry_run=False,
        allow_api_calls=True,
        db_path=fake_db,
        force_reorganize_below_version=2,
    )
    assert result["processed_count"] == 1
    assert calls == []
