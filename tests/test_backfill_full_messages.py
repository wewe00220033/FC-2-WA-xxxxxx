# -*- coding: utf-8 -*-
"""Tests for DEC-013 RO msgstore backfill organizer (read-only dry-run, apply export, and fallback)."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

from engines.backfill_organizer import backfill_completed_chats  # noqa: E402
from engines.memory_compactor import init_memory_fts  # noqa: E402
from engines.pipeline_orchestrator import _open_pipeline_db  # noqa: E402


class TestBackfillFullMessages(unittest.TestCase):
    def _build_sandbox(self, tmp: pathlib.Path, *, create_msgstore: bool = True) -> pathlib.Path:
        (tmp / "config").mkdir(parents=True, exist_ok=True)
        (tmp / "archive" / "transcripts").mkdir(parents=True, exist_ok=True)
        settings = {
            "paths": {
                "pipeline_db": "state/pipeline.db",
                "extracted_dir": "extracted",
                "transcripts_dir": "archive/transcripts",
            },
            "guards": {
                "public_redaction_rules": [
                    "citation_tag",
                    "national_id",
                    "token",
                    "cash_price",
                    "cash_price_prefix",
                    "colloquial_cash_price",
                ],
                "closed_legacy_allowed_rules": [
                    "email",
                    "phone_mention",
                    "egy_mobile",
                    "credential",
                    "facebook_link",
                ],
            },
            "pipeline": {
                "compaction_greeting_patterns": ["السلام عليكم"],
                "topic_detectors": {
                    "coins_fc": ["كوينز", "coins", "مليون"],
                },
            },
        }
        (tmp / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")

        pipe_db = tmp / "state" / "pipeline.db"
        con = _open_pipeline_db(pipe_db)
        try:
            init_memory_fts(con)
            con.execute(
                """
                INSERT INTO queue_chats (
                    seq_num, queue_name, chat_row_id, canonical_jid_row_id, canonical_jid,
                    merged_lids_json, first_ts, last_ts, messages_count, voices_count,
                    images_count, status, priority_tier, primary_topic, report_path, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    1,
                    "media_queue",
                    42,
                    10,
                    "201012345678@s.whatsapp.net",
                    json.dumps({"chat_row_ids": [42, 43]}),
                    1730000000000,
                    1730000030000,
                    4,
                    1,
                    0,
                    "complete",
                    1,
                    "coins_fc",
                    "",
                    "2026-12-03T10:00:00",
                ),
            )
            con.execute(
                """
                INSERT INTO chat_memories (
                    seq_num, chat_row_id, canonical_jid, primary_topic, raw_count,
                    compacted_count, noise_dropped, summary_text, ai_organized_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    1,
                    42,
                    "201012345678@s.whatsapp.net",
                    "coins_fc",
                    1,
                    1,
                    0,
                    "[الطرف] ملخص مختصر قديم",
                    "",
                    "2026-12-03T10:00:00",
                ),
            )
            con.execute(
                """
                INSERT INTO media_items (
                    msg_id, queue_seq_num, chat_row_id, media_type, rel_path,
                    status, raw_text, polished_text, provider, model, error_note, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    102,
                    1,
                    42,
                    "voice",
                    "Media/WhatsApp Voice Notes/PTT-20250101-WA0001.opus",
                    "done",
                    "عايز ابيع مليون كوينز بسعر 750 جنيه",
                    "عايز ابيع مليون كوينز بسعر 750 جنيه",
                    "gemini_test",
                    "gemini-2.5-flash",
                    "",
                    "2026-12-03T10:00:00",
                ),
            )
            con.commit()
        finally:
            con.close()

        if create_msgstore:
            msg_db = tmp / "extracted" / "w4b" / "decrypted" / "msgstore.db"
            msg_db.parent.mkdir(parents=True, exist_ok=True)
            scon = sqlite3.connect(str(msg_db))
            try:
                scon.execute(
                    "CREATE TABLE message (_id INTEGER PRIMARY KEY, chat_row_id INTEGER, from_me INTEGER, timestamp INTEGER, message_type INTEGER, text_data TEXT)"
                )
                scon.execute(
                    "CREATE TABLE message_media (message_row_id INTEGER, file_path TEXT, mime_type TEXT, media_duration INTEGER)"
                )
                scon.executemany(
                    "INSERT INTO message VALUES (?, ?, ?, ?, ?, ?)",
                    [
                        (101, 42, 0, 1730000001000, 0, "عايز ابيع كوينز PS5 وايميلي legacy@gmail.com"),
                        (102, 42, 0, 1730000002000, 2, ""),
                        (103, 42, 1, 1730000003000, 0, "تمام التفاوض على 01012345678 يا غالي"),
                        (104, 43, 0, 1730000004000, 0, "معايا مليون كوينز جاهز للتسليم"),
                    ],
                )
                scon.execute(
                    "INSERT INTO message_media VALUES (102, 'Media/PTT-20250101-WA0001.opus', 'audio/ogg', 8)"
                )
                scon.commit()
            finally:
                scon.close()

        return pipe_db

    def test_dry_run_reads_full_msgstore_and_does_not_mutate_db(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            pipe_db = self._build_sandbox(tmp, create_msgstore=True)
            before_bytes = pipe_db.read_bytes()
            before_stat = pipe_db.stat()

            res = backfill_completed_chats(tmp, limit=10, apply=False, allow_api_calls=False)
            self.assertTrue(res["ok"])
            self.assertTrue(res["dry_run"])
            self.assertTrue(res["msgstore_available"])
            self.assertEqual(res["candidates"], 1)
            item = res["processed"][0]
            self.assertEqual(item["source_mode"], "msgstore_readonly_full")
            self.assertEqual(item["raw_messages_count"], 4)
            self.assertEqual(item["media_notes"], 1)

            self.assertEqual(pipe_db.read_bytes(), before_bytes)
            self.assertEqual(pipe_db.stat().st_mtime_ns, before_stat.st_mtime_ns)

    def test_apply_writes_ai_organized_json_and_replaces_stale_topic_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            pipe_db = self._build_sandbox(tmp, create_msgstore=True)
            stale = tmp / "archive" / "transcripts" / "chat_00001_id_42_old_topic.md"
            stale.write_text("# old", encoding="utf-8")

            prompts_seen: list[str] = []

            def fake_ask(prompt: str) -> dict[str, object]:
                prompts_seen.append(prompt)
                return {
                    "ok": True,
                    "provider": "doko_test",
                    "model": "gpt-5.3",
                    "text": json.dumps(
                        {
                            "summary_ar": "العميل بيعرض مليون كوينز PS5 والتسليم متفق عليه",
                            "role_guess": "customer_seller",
                            "platforms": ["PS5"],
                            "payment_methods": ["InstaPay"],
                            "faq_cues": ["بيع مليون كوينز"],
                            "reply_audit": "رد ممتاز",
                            "suggested_terms": ["Comfort Trade"],
                            "organized_sections": ["عرض بيع مليون كوينز PS5"],
                        },
                        ensure_ascii=False,
                    ),
                }

            res = backfill_completed_chats(tmp, limit=10, apply=True, allow_api_calls=True, ask_fn=fake_ask)
            self.assertTrue(res["ok"])
            self.assertFalse(res["dry_run"])
            self.assertEqual(len(prompts_seen), 1)
            self.assertIn("معايا مليون كوينز جاهز للتسليم", prompts_seen[0])
            self.assertEqual(res["processed"][0]["status"], "done")
            self.assertEqual(res["processed"][0]["source_mode"], "msgstore_readonly_full")

            con = sqlite3.connect(str(pipe_db))
            try:
                raw_ai = con.execute("SELECT ai_organized_json FROM chat_memories WHERE seq_num=1").fetchone()[0]
            finally:
                con.close()
            self.assertIn("customer_seller", raw_ai)

            md_files = list((tmp / "archive" / "transcripts").glob("chat_00001_id_42_*.md"))
            self.assertEqual(len(md_files), 1)
            self.assertFalse(stale.exists())
            md_txt = md_files[0].read_text(encoding="utf-8")
            self.assertIn("## 🧠 التنظيم والتحليل الذكي للمحادثة", md_txt)
            self.assertIn("legacy@gmail.com", md_txt)
            self.assertIn("01012345678", md_txt)
            self.assertIn("[REDACTED_PRICE]", md_txt)
            self.assertNotIn("750 جنيه", md_txt)

    def test_missing_msgstore_falls_back_to_cached_memory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            self._build_sandbox(tmp, create_msgstore=False)
            res = backfill_completed_chats(tmp, limit=10, apply=False, allow_api_calls=False)
            self.assertTrue(res["ok"])
            self.assertFalse(res["msgstore_available"])
            self.assertEqual(res["candidates"], 1)
            self.assertEqual(res["processed"][0]["source_mode"], "cached_memory_fallback")


if __name__ == "__main__":
    unittest.main()
