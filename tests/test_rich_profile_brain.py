import json
import pathlib
import shutil
import sqlite3
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _make_root(td: str) -> pathlib.Path:
    root = pathlib.Path(td)
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
    (root / "archive" / "profiles" / "smart").mkdir(parents=True, exist_ok=True)
    (root / "state").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "config" / "settings.json", root / "config" / "settings.json")
    return root

from engines.context_intent_brain import build_context_card
from engines.profile_dual_store import (
    _extract_profile_features,
    _infer_preferred_tone,
    rebuild_identity_index,
    record_customer_chat_profile,
    sync_temporal_facts_from_memories,
    upsert_smart_profile,
)


class RichProfileBrainTests(unittest.TestCase):
    def test_extracts_accounts_friends_suppliers_and_tone(self):
        feats = _extract_profile_features(
            canonical_jid="201000000000@s.whatsapp.net",
            raw_texts=["يا باشا PSN:Hero_22 وحساب صاحبي احمد ومورد جملة خالد على PS5"],
            nicknames=[],
            ai_organized={"organized": {"platforms": ["PS"], "linked_suppliers": ["جروب المقاطعة"]}},
        )
        self.assertIn("Hero_22", feats["game_accounts"])
        self.assertTrue(any("صاحبي" in x for x in feats["linked_friends"]))
        self.assertTrue(any("خالد" in x for x in feats["linked_suppliers"]))
        self.assertIn("PlayStation", feats["platforms"])
        self.assertIn("PS5", feats["platforms"])
        self.assertEqual(feats["preferred_tone"], "casual_egyptian")

    def test_infer_preferred_tone_variants(self):
        self.assertEqual(_infer_preferred_tone(["حضرتك لو سمحت" ]), "formal_polite")
        self.assertEqual(_infer_preferred_tone(["ok 50k" ]), "english")
        self.assertEqual(_infer_preferred_tone(["😂 تسلم يا غالي" ]), "warm_playful")
        self.assertEqual(_infer_preferred_tone([]), "unknown")

    def test_schema_10_profile_upgrades_to_11(self):
        with tempfile.TemporaryDirectory() as td:
            root = _make_root(td)
            smart = root / "archive" / "profiles" / "smart"
            (smart / "wa_1.json").write_text(json.dumps({"schema_version": "1.0", "profile_key": "wa_1", "platforms": ["PC"]}, ensure_ascii=False), encoding="utf-8")
            prof = upsert_smart_profile(root, profile_key="wa_1", updates={"game_accounts": ["steam:abc"], "preferred_tone": "english"})
            self.assertEqual(prof["schema_version"], "1.1")
            self.assertEqual(prof["game_accounts"], ["steam:abc"])
            self.assertEqual(prof["preferred_tone"], "english")
            self.assertIn("schema_version", (smart / "wa_1.md").read_text(encoding="utf-8"))

    def test_record_customer_chat_profile_records_temporal_facts_with_quote(self):
        with tempfile.TemporaryDirectory() as td:
            root = _make_root(td)
            prof = record_customer_chat_profile(root, user_id="rich7", user_text="حضرتك انا على PC و EA ID:HeroSeven", slots={"platform": "PC"})
            self.assertEqual(prof["preferred_tone"], "formal_polite")
            con = sqlite3.connect(root / "state" / "pipeline.db")
            rows = con.execute("SELECT fact_key, source_quote FROM temporal_facts ORDER BY fact_key").fetchall()
            con.close()
            keys = {r[0] for r in rows}
            self.assertIn("platforms", keys)
            self.assertIn("game_accounts", keys)
            self.assertTrue(any("HeroSeven" in r[1] for r in rows))

    def test_customer_card_contains_rich_profile_without_forbidden_terms(self):
        with tempfile.TemporaryDirectory() as td:
            root = _make_root(td)
            upsert_smart_profile(root, profile_key="cust1", updates={"platforms": ["Xbox"], "game_accounts": ["gamertag:Hero"], "linked_friends": ["صاحبي احمد"], "linked_suppliers": ["جملة خالد"], "preferred_tone": "casual_egyptian", "known_summary_ar": "بيلعب على Xbox", "likes": ["سرعة"], "dislikes": ["تأخير"], "preferences": ["service:buy_coins"], "payment_methods": ["InstaPay"]})
            card = build_context_card(root, actor_id="cust1", role="customer", message="عايز كوينز")
            blob = repr(card).lower()
            self.assertEqual(card["profile"]["game_accounts"], ["gamertag:Hero"])
            self.assertIn("known_summary_ar", card["profile"])
            for forbidden in ("har", ".ps1", "tools_catalog"):
                self.assertNotIn(forbidden, blob)

    def test_customer_card_scrubs_forbidden_customer_profile_terms(self):
        with tempfile.TemporaryDirectory() as td:
            root = _make_root(td)
            upsert_smart_profile(root, profile_key="cust2", updates={"known_summary_ar": "tools_catalog .ps1 har"})
            card = build_context_card(root, actor_id="cust2", role="customer", message="hi")
            blob = repr(card).lower()
            self.assertIn("[REDACTED_CUSTOMER_TERM]", card["profile"]["known_summary_ar"])
            for forbidden in ("tools_catalog", ".ps1", "har"):
                self.assertNotIn(forbidden, blob)

    def test_rebuild_identity_index_creates_nonempty_sqlite_db(self):
        with tempfile.TemporaryDirectory() as td:
            root = _make_root(td)
            upsert_smart_profile(root, profile_key="wa_phone", updates={"phones": ["01012345678"], "emails": ["a@example.com"], "whatsapp_nicknames": ["Hero"]})
            idx = rebuild_identity_index(root)
            dbp = root / "state" / "identity_index.db"
            self.assertGreater(idx["profiles_total"], 0)
            self.assertTrue(dbp.is_file())
            self.assertGreater(dbp.stat().st_size, 0)
            con = sqlite3.connect(dbp)
            count = con.execute("SELECT COUNT(*) FROM profile_identities").fetchone()[0]
            con.close()
            self.assertGreater(count, 0)

    def test_sync_temporal_facts_from_memories_reads_pipeline_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = _make_root(td)
            state = root / "state"
            con = sqlite3.connect(state / "pipeline.db")
            con.execute("CREATE TABLE chat_memories (seq_num INTEGER PRIMARY KEY, chat_row_id INTEGER, canonical_jid TEXT, primary_topic TEXT, raw_count INTEGER, compacted_count INTEGER, noise_dropped INTEGER, summary_text TEXT, ai_organized_json TEXT, updated_at TEXT)")
            con.execute("INSERT INTO chat_memories VALUES (1, 9, '2010@s.whatsapp.net', 'coins', 1, 1, 0, 'يا باشا بلعب PS5 وعايز شراء', ?, 'now')", (json.dumps({"organized": {"platforms": ["PS5"], "role_guess": "buyer"}}, ensure_ascii=False),))
            con.commit()
            con.close()
            stats = sync_temporal_facts_from_memories(root, limit=10)
            self.assertEqual(stats["status"], "ok")
            self.assertGreaterEqual(stats["facts_recorded"], 2)
            self.assertFalse((root / "archive" / "profiles" / "raw").exists())


if __name__ == "__main__":
    unittest.main()
