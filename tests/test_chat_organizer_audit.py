# -*- coding: utf-8 -*-
import json
import pathlib
import sqlite3
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.chat_organizer import (  # noqa: E402
    _build_local_fallback,
    _multi_window_indices,
    audit_organized_memories,
    build_chat_digest,
    normalize_platforms,
    parse_organizer_response,
    render_organized_section_md,
)


class ChatOrganizerAuditTests(unittest.TestCase):
    def test_fallback_flag_on_broken_json_and_local_fallback(self) -> None:
        broken = parse_organizer_response("ده مش JSON خالص\n- نقطة أولى")
        self.assertIs(broken["organizer_fallback"], True)
        self.assertEqual(broken["preferred_tone"], "unknown")
        local = _build_local_fallback({"primary_topic": "coins_fc", "raw_messages_count": 3}, [])
        self.assertIs(local["organizer_fallback"], True)
        ok = parse_organizer_response('```json\n{"summary_ar": "تمام", "role_guess": "customer_seller"}\n```')
        self.assertIs(ok["organizer_fallback"], False)

    def test_render_shows_warning_only_for_fallback(self) -> None:
        local = _build_local_fallback({"primary_topic": "general"}, [])
        md_fb = render_organized_section_md({"status": "local_fallback", "provider": "local_fallback", "organized": local})
        self.assertIn("⚠️ تحذير", md_fb)
        ok = parse_organizer_response('{"summary_ar": "تمام"}')
        md_ok = render_organized_section_md({"status": "done", "provider": "shelby", "organized": ok})
        self.assertNotIn("⚠️ تحذير", md_ok)

    def test_normalize_platforms_aliases_without_duplicates(self) -> None:
        self.assertEqual(
            normalize_platforms(["PS5", "بلايستيشن 5", "فايف", "ps4", "PlayStation", "PS", "Xbox Series X", "Steam", "Origin", "pc"]),
            ["PS5", "PS4", "PlayStation", "Xbox", "PC"],
        )
        self.assertEqual(normalize_platforms("PS5 / Xbox, PC"), ["PS5", "Xbox", "PC"])
        self.assertEqual(normalize_platforms(["Nintendo", ""]), [])

    def test_rich_profile_fields_parsed_and_tone_validated(self) -> None:
        payload = {
            "summary_ar": "عميل بيشتري كوينز",
            "role_guess": "customer_target",
            "platforms": ["PS5", "بلايستيشن 5", "Steam"],
            "game_accounts": ["EA FC Ultimate", "EA FC Ultimate"],
            "linked_friends": ["Ahmed"],
            "linked_suppliers": "Shark Supplier",
            "preferred_tone": "casual_egyptian",
        }
        out = parse_organizer_response(json.dumps(payload, ensure_ascii=False))
        self.assertEqual(out["platforms"], ["PS5", "PC"])
        self.assertEqual(out["game_accounts"], ["EA FC Ultimate"])
        self.assertEqual(out["linked_friends"], ["Ahmed"])
        self.assertEqual(out["linked_suppliers"], ["Shark Supplier"])
        self.assertEqual(out["preferred_tone"], "casual_egyptian")
        bad_tone = parse_organizer_response('{"summary_ar": "x", "preferred_tone": "angry"}')
        self.assertEqual(bad_tone["preferred_tone"], "unknown")
        for key in ("game_accounts", "linked_friends", "linked_suppliers"):
            self.assertEqual(bad_tone[key], [])

    def test_multi_window_digest_covers_middle_of_150_messages(self) -> None:
        messages = [{"text_data": f"msgtoken{i:03d} hello", "from_me": i % 2 == 0} for i in range(150)]
        digest = build_chat_digest(
            combined_messages=messages,
            compacted={"primary_topic": "coins_fc", "raw_messages_count": 150},
            media_notes=[],
        )
        self.assertIn("msgtoken000", digest)
        self.assertIn("msgtoken149", digest)
        middle_hits = [i for i in range(40, 110) if f"msgtoken{i:03d}" in digest]
        self.assertGreaterEqual(len(middle_hits), 10)
        self.assertIn("محطة وسطية", digest)
        indices = _multi_window_indices(150)
        self.assertEqual(len(indices), 60)
        self.assertEqual(indices, sorted(set(indices)))
        self.assertEqual(_multi_window_indices(30), list(range(30)))

    def test_digest_soft_limit_does_not_cut_mid_word(self) -> None:
        long_text = " ".join(["كوينز"] * 400)
        digest = build_chat_digest(
            combined_messages=[{"text_data": long_text, "from_me": False}],
            compacted={"primary_topic": "coins_fc"},
            media_notes=[],
            max_msg_chars=100,
        )
        line = next(l for l in digest.splitlines() if l.startswith("[الطرف]"))
        self.assertTrue(line.endswith("…"))
        body = line[len("[الطرف] "):-1]
        self.assertTrue(all(word == "كوينز" for word in body.split()))

    def test_audit_organized_memories_on_isolated_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "state").mkdir()
            tdir = root / "archive" / "transcripts"
            tdir.mkdir(parents=True)
            for i in range(3):
                (tdir / f"chat_{i:05d}.md").write_text("x", encoding="utf-8")
            db = root / "state" / "pipeline.db"
            con = sqlite3.connect(db)
            con.execute("CREATE TABLE queue_chats (id INTEGER PRIMARY KEY, status TEXT)")
            con.executemany("INSERT INTO queue_chats(status) VALUES (?)", [("complete",), ("complete",), ("pending",)])
            con.execute("CREATE TABLE chat_memories (seq_num INTEGER PRIMARY KEY, ai_organized_json TEXT NOT NULL DEFAULT '')")
            rich = {"game_accounts": ["EA FC"], "linked_friends": [], "linked_suppliers": ["S1"], "preferred_tone": "english", "organizer_fallback": False}
            rows = [
                (1, json.dumps({"status": "done", "provider": "doko", "organized": rich})),
                (2, json.dumps({"status": "done", "provider": "shelby", "organized": {"preferred_tone": "unknown"}})),
                (3, json.dumps({"status": "local_fallback", "provider": "local_fallback", "organized": {"organizer_fallback": True}})),
                (4, "{broken"),
                (5, ""),
            ]
            con.executemany("INSERT INTO chat_memories VALUES (?, ?)", rows)
            con.commit()
            con.close()
            before = db.read_bytes()
            rep = audit_organized_memories(root)
            self.assertEqual(db.read_bytes(), before)
        self.assertEqual(rep["chat_memories"], 5)
        self.assertEqual(rep["queue_complete"], 2)
        self.assertEqual(rep["queue_pending"], 1)
        self.assertEqual(rep["providers"], {"doko": 1, "shelby": 1, "other": 1})
        self.assertEqual(rep["organizer_fallback"], 1)
        self.assertEqual(rep["empty_or_broken_json"], 2)
        self.assertEqual(rep["rich_field_fill_ratio"]["game_accounts"], 0.2)
        self.assertEqual(rep["rich_field_fill_ratio"]["linked_friends"], 0.0)
        self.assertEqual(rep["rich_field_fill_ratio"]["preferred_tone"], 0.2)
        self.assertEqual(rep["transcripts_md"], 3)
        self.assertEqual(rep["transcripts_gap"], 2)

    def test_audit_missing_db_returns_zero_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rep = audit_organized_memories(tmp)
        self.assertFalse(rep["db_exists"])
        self.assertEqual(rep["chat_memories"], 0)


if __name__ == "__main__":
    unittest.main()
