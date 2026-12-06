# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from engines.bitemporal_memory import record_temporal_fact
from engines.context_intent_brain import (
    ContextIntentPuzzlePlugin,
    build_context_card,
    record_context_interaction,
)
from engines.puzzle_kernel import PuzzleKernel


ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestContextIntentBrain(unittest.TestCase):
    def _root(self, td: str) -> pathlib.Path:
        root = pathlib.Path(td)
        (root / "config").mkdir(parents=True)
        (root / "archive" / "knowledge").mkdir(parents=True)
        (root / "archive" / "profiles" / "smart").mkdir(parents=True)
        (root / "state").mkdir(parents=True)
        (root / "scripts").mkdir(parents=True)
        shutil.copy2(ROOT / "config" / "settings.json", root / "config" / "settings.json")
        return root

    @staticmethod
    def _json(path: pathlib.Path, value: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def _owner_fixture(self, root: pathlib.Path) -> None:
        self._json(root / "state" / "tools_catalog.json", {"tools": [{"id": "one"}, {"id": "two"}]})
        self._json(root / "state" / "organizer_status.json", {"state": "done", "pid": 7})
        self._json(root / "archive" / "knowledge" / "learned_skills.json", {
            "skills": [{"skill_id": "s1", "name": "Skill One", "description": "active", "stale": False}]
        })
        self._json(root / "archive" / "knowledge" / "session_context_schema.json", {"active_sessions": [{}, {}]})
        self._json(root / "archive" / "knowledge" / "owner_reply_audit.json", {
            "audits": [{}, {}, {}], "total_owner_messages": 41
        })
        self._json(root / "archive" / "knowledge" / "pricing_history.json", {"records": [{}, {}, {}, {}]})
        (root / "scripts" / "followup.ps1").write_text("Write-Output ok", encoding="utf-8")

    def test_owner_har_short_command_returns_complete_operational_card(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            self._owner_fixture(root)
            card = build_context_card(root, actor_id="owner-1", role="owner", message="خد الـ HAR ده يلا بينا")
        self.assertEqual(card["intent"], "har_reverse_engineer")
        self.assertIn("HAR", card["directive"])
        self.assertEqual(card["tools_count"], 2)
        self.assertEqual(card["scripts"], ["followup.ps1"])
        self.assertEqual(card["knowledge"], {"active_sessions": 2, "owner_audits": 3, "owner_messages": 41, "pricing_records": 4})

    def test_delegate_numeric_followup_executes_without_reasking(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            self._owner_fixture(root)
            card = build_context_card(root, actor_id="delegate-1", role="delegate", message="1 2 3")
        self.assertEqual(card["intent"], "followup_123")
        self.assertIn("نفّذ", card["directive"])
        self.assertEqual(card["tools_count"], 2)
        self.assertIn("followup.ps1", card["scripts"])
        self.assertEqual(card["knowledge"]["pricing_records"], 4)

    def test_owner_script_command_returns_script_automation_context(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            self._owner_fixture(root)
            card = build_context_card(root, actor_id="owner-2", role="owner", message="اعمل سكريبت متابعة")
        self.assertEqual(card["intent"], "script_automation")
        self.assertIn("سكريبت", card["directive"])
        self.assertEqual(card["tools_count"], 2)
        self.assertEqual(card["scripts"], ["followup.ps1"])
        self.assertEqual(card["knowledge"]["active_sessions"], 2)

    def test_customer_card_role_isolation_and_internal_leak_guard(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            actor = "customer-1"
            self._json(root / "archive" / "profiles" / "smart" / f"{actor}.json", {
                "profile_key": actor, "role_classification": "customer", "platforms": ["PS5"],
                "payment_methods": ["InstaPay"], "vip_tier": "gold", "interactions_count": 3,
                "summary_ar": "عميل ثابت"
            })
            self._json(root / "archive" / "knowledge" / "entity_memories.json", {
                "entities": {actor: {"about": [{"fact": "بيستخدم PS5", "confidence": "stated"}], "preferences": []}}
            })
            self._json(root / "archive" / "knowledge" / "zizo_persona_style.json", {"handle": "#سنيورة_شهد"})
            card = build_context_card(root, actor_id=actor, role="customer", message="عايز اشتري كوينز")
            blob = repr(card).lower()
            for forbidden in ("scripts/", "tools_catalog", "organizer_status", "owner_reply_audit", "session_context", ".ps1", "har"):
                self.assertNotIn(forbidden, blob)

            leaked = {"profile": {}, "memory": {}, "debug": "scripts/private.ps1 tools_catalog har"}
            with mock.patch("engines.context_intent_brain._customer_card", return_value=leaked):
                with self.assertRaises(RuntimeError):
                    build_context_card(root, actor_id=actor, role="customer", message="اهلا")

    def test_customer_card_reads_bitemporal_fact_as_of_and_menu_answer(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            actor = "customer-2"
            self._json(root / "archive" / "knowledge" / "entity_memories.json", {
                "entities": {actor: {"about": [{"fact": "عميل PS5", "confidence": "observed"}], "preferences": []}}
            })
            self._json(root / "archive" / "knowledge" / "business_menu_schema.json", {
                "faq_entries": [{
                    "faq_id": "faq-price", "intent": "price_inquiry", "keywords": ["بكام"],
                    "question_ar": "السعر كام؟", "answer_ar": "السعر حسب التسعير المعتمد"
                }]
            })
            record_temporal_fact(
                root, entity_id=actor, fact_domain="price_snapshot", fact_key="last_quote",
                fact_value={"platform": "PS5", "quote": 800}, source_quote="آخر عرض موثق",
                valid_at="2026-01-01T00:00:00Z", recorded_at="2026-01-01T00:00:01Z", confidence_tier="stated"
            )
            card = build_context_card(
                root, actor_id=actor, role="customer", message="المليون بكام",
                as_of="2026-06-01T00:00:00Z"
            )
        self.assertEqual(card["fact_as_of"]["fact_value"], {"platform": "PS5", "quote": 800})
        self.assertEqual(card["fact_as_of"]["valid_at"], "2026-01-01T00:00:00Z")
        self.assertEqual(card["menu_answer"]["id"], "faq-price")
        self.assertEqual(card["safe_facts"], ["عميل PS5"])

    def test_owner_knowledge_counts_are_exact(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            self._owner_fixture(root)
            card = build_context_card(root, actor_id="owner-knowledge", role="owner", message="هات الحالة")
        self.assertEqual(card["knowledge"]["active_sessions"], 2)
        self.assertEqual(card["knowledge"]["owner_audits"], 3)
        self.assertEqual(card["knowledge"]["owner_messages"], 41)
        self.assertEqual(card["knowledge"]["pricing_records"], 4)

    def test_sqlite_interactions_persist_and_recent_is_reverse_ordered(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            record_context_interaction(root, actor_id="actor-db", role="customer", intent="greeting", note="first")
            record_context_interaction(root, actor_id="actor-db", role="customer", intent="buy_coins", note="second")
            card = build_context_card(root, actor_id="actor-db", role="customer", message="عايز اشتري كوينز")
            self.assertTrue((root / "state" / "context_brain.db").is_file())
        memory = card["memory"]
        self.assertEqual(memory["interactions"], 2)
        self.assertEqual(memory["last_intent"], "buy_coins")
        self.assertEqual([item["note"] for item in memory["recent"]], ["second", "first"])
        self.assertEqual([item["intent"] for item in memory["recent"]], ["buy_coins", "greeting"])

    def test_plugin_fills_context_card_and_intent_through_kernel(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            kernel = PuzzleKernel()
            kernel.register(ContextIntentPuzzlePlugin(root))
            state = {"actor_id": "plugin-customer", "role": "customer", "message": "عايز أبيع كوينز"}
            executed = kernel.execute(state)
        self.assertIn("resolve_context", executed)
        self.assertEqual(state["intent"], "sell_coins")
        self.assertEqual(state["context_card"]["intent"], "sell_coins")
        self.assertEqual(state["context_card"]["actor_id"], "plugin-customer")

    def test_plugin_operates_under_forced_stdlib_mode(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            code = (
                "import json,sys; "
                "from engines.context_intent_brain import ContextIntentPuzzlePlugin; "
                "from engines.puzzle_kernel import PLUGGY_AVAILABLE,PuzzleKernel; "
                "root=sys.argv[1]; state={'actor_id':'stdlib-user','role':'customer','message':'عايز اشتري كوينز'}; "
                "kernel=PuzzleKernel(); kernel.register(ContextIntentPuzzlePlugin(root)); out=kernel.execute(state); "
                "assert not PLUGGY_AVAILABLE; assert 'resolve_context' in out; "
                "assert state['intent']=='buy_coins'; assert state['context_card']['intent']=='buy_coins'; "
                "print(json.dumps({'intent':state['intent'],'executed':out}))"
            )
            env = dict(os.environ, PUZZLE_FORCE_STDLIB="1", PYTHONPATH=str(ROOT))
            proc = subprocess.run(
                [sys.executable, "-X", "utf8", "-c", code, str(root)], cwd=ROOT, env=env,
                text=True, capture_output=True, timeout=60
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('"intent": "buy_coins"', proc.stdout)


if __name__ == "__main__":
    unittest.main()
