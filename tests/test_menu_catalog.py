# -*- coding: utf-8 -*-
"""Tests for DEC-014 Structured Restaurant-Menu Catalog & Pending Question Queue."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

from engines.menu_catalog import (  # noqa: E402
    PRICE_POLICY_TOKEN,
    log_pending_owner_question,
    lookup_menu_answer,
    sync_business_menu_catalog,
)


class TestMenuCatalog(unittest.TestCase):
    def _prep_temp_root(self, tmp: str) -> pathlib.Path:
        troot = pathlib.Path(tmp)
        (troot / "config").mkdir(parents=True, exist_ok=True)
        (troot / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
        (troot / "state").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "config" / "settings.json", troot / "config" / "settings.json")
        return troot

    def test_sync_menu_catalog_generates_structured_schema_without_cash_prices(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            troot = self._prep_temp_root(tmp)
            res = sync_business_menu_catalog(troot)
            self.assertTrue(res["ok"])
            self.assertGreaterEqual(res["categories_count"], 5)
            menu_path = pathlib.Path(res["menu_file"])
            doc = json.loads(menu_path.read_text(encoding="utf-8"))
            self.assertEqual(doc["owner_name"], "سنيورة شهد")
            self.assertEqual(doc["store_name"], "السنيورة")
            self.assertEqual(doc["pricing_policy"], PRICE_POLICY_TOKEN)

    def test_lookup_menu_answer_and_pending_question_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            troot = self._prep_temp_root(tmp)
            sync_business_menu_catalog(troot)

            hit = lookup_menu_answer(troot, "إيه الفرق بين التحويل العادي والفوري؟")
            self.assertIsNotNone(hit)
            assert hit is not None
            self.assertEqual(hit["intent"], "transfer_speed")
            self.assertIn("كونسول ولا كمبيوتر", hit["answer_ar"])

            # Trivial greetings must not clutter pending queue
            skip = log_pending_owner_question(troot, user_id=101, question_text="السلام عليكم")
            self.assertFalse(skip["logged"])

            # Genuine unknown question with price redaction gets logged and deduped reliably
            r1 = log_pending_owner_question(troot, user_id=101, question_text="هل عندكم شحن ببجي ب 500 جنيه؟")
            r2 = log_pending_owner_question(troot, user_id=202, question_text="هل عندكم شحن ببجي ب 500 جنيه؟")
            self.assertTrue(r1["logged"])
            self.assertFalse(r1["deduped"])
            self.assertTrue(r2["deduped"])
            self.assertEqual(r2["hits"], 2)

    def test_safety_keyword_does_not_hijack_buy_or_accounts_and_live_llm_logs_unknown(self) -> None:
        from unittest import mock
        from telegram_bot.simulator import generate_smart_reply

        with tempfile.TemporaryDirectory() as tmp:
            troot = self._prep_temp_root(tmp)
            sync_business_menu_catalog(troot)
            shutil.copy2(
                ROOT / "archive" / "knowledge" / "smart_qa_playbook.json",
                troot / "archive" / "knowledge" / "smart_qa_playbook.json",
            )

            res_buy = generate_smart_reply(troot, user_id=301, user_text="عايز اشتري كوينز بس يكون مضمون", use_llm=False)
            self.assertEqual(res_buy["intent"], "buy_coins")

            res_buy2 = generate_smart_reply(troot, user_id=304, user_text="عايز اشتري مليون كوينز PS5 بس يكون امان ومضمون", use_llm=False)
            self.assertEqual(res_buy2["intent"], "buy_coins")

            # Multi-turn conversation must NOT harvest slots from assistant's own welcome/menu reply
            t1 = generate_smart_reply(troot, user_id=305, user_text="عايز اشتري كوينز", use_llm=False)
            self.assertEqual(t1["slots"], {})
            t2 = generate_smart_reply(troot, user_id=305, user_text="عايز اشتري كوينز النهارده", use_llm=False)
            self.assertEqual(t2["slots"], {})

            res_acc = generate_smart_reply(troot, user_id=302, user_text="عايز اشتري اكونت فيفا وعندكم ضمان؟", use_llm=False)
            self.assertEqual(res_acc["intent"], "accounts_sharing")
            self.assertIn("Primary", res_acc["reply"])

            class FakeRouter:
                def ask_text_with_failover(self, prompt_text: str, *, preferred_provider=None, allowed_providers=None):
                    return {
                        "ok": True,
                        "text": "﮼تمام ✅ نورتني مكانك #سنيورة_شهد 👑 هراجعلك التفاصيل الخاصة بالطلب وأردلك فوراً.",
                        "provider": "doko",
                    }

            with mock.patch("engines.vision_router.VisionRouter.from_project", return_value=FakeRouter()):
                generate_smart_reply(troot, user_id=303, user_text="بتشحنوا جواهر فري فاير بالفيزا؟", use_llm=True)

            pq_doc = json.loads((troot / "state" / "pending_owner_questions.json").read_text(encoding="utf-8"))
            self.assertEqual(len(pq_doc["items"]), 1)
            self.assertIn("فري فاير", pq_doc["items"][0]["question_text"])


if __name__ == "__main__":
    unittest.main()
