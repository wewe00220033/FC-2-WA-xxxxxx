"""Micro-Sprint 7C: off-scope refusal, tone matching, hybrid fallback and FTS degradation visibility."""

from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from guards.persona_guard import (  # noqa: E402
    adapt_reply_to_customer_tone,
    build_polite_off_scope_reply,
    classify_out_of_scope_request,
    detect_customer_tone,
    evaluate_reply_persona,
)
from telegram_bot import simulator  # noqa: E402


def _make_root() -> pathlib.Path:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="fc2wa_7c_"))
    (tmp / "config").mkdir(parents=True, exist_ok=True)
    (tmp / "state").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "config" / "settings.json", tmp / "config" / "settings.json")
    return tmp


def _pending_questions(root: pathlib.Path) -> list:
    path = root / "state" / "pending_owner_questions.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return list(data.get("questions") or data.get("items") or [])
    return list(data)


class OffScopeClassifierTests(unittest.TestCase):
    def test_programming_politics_cooking_are_blocked(self) -> None:
        for text, category in (
            ("اكتبلي كود python يرتب ليست", "programming"),
            ("رأيك إيه في الانتخابات والسياسة دلوقتي؟", "politics_news"),
            ("عايز وصفة طبخ كشري", "study_cooking"),
        ):
            res = classify_out_of_scope_request(text)
            self.assertTrue(res["out_of_scope"], text)
            self.assertEqual(res["category"], category)
            self.assertTrue(res["matched_cue"])

    def test_real_coins_question_is_never_blocked(self) -> None:
        for text in (
            "بكام المليون كوينز ps5 النهارده؟",
            "عايز اعمل كود تحويل انستاباي للكوينز",
            "فيه ضمان على حساب فول؟",
        ):
            res = classify_out_of_scope_request(text)
            self.assertFalse(res["out_of_scope"], text)
            self.assertEqual(res["category"], "business")

    def test_settings_can_extend_categories(self) -> None:
        cfg = {"off_scope_guard": {"categories": {"crypto_advice": ["نصيحة استثمار"]}}}
        res = classify_out_of_scope_request("عايز نصيحة استثمار", settings=cfg)
        self.assertTrue(res["out_of_scope"])
        self.assertEqual(res["category"], "crypto_advice")


class ToneTests(unittest.TestCase):
    def test_detect_customer_tone_labels(self) -> None:
        self.assertEqual(detect_customer_tone("how much is 1M coins on ps5?"), "english")
        self.assertEqual(detect_customer_tone("لو سمحت يا فندم عايز اعرف سعر المليون لحضرتك"), "formal_polite")
        self.assertEqual(detect_customer_tone("يا معلم 😂 بكام المليون"), "warm_playful")
        self.assertEqual(detect_customer_tone("بكام المليون"), "concise_direct")
        self.assertEqual(detect_customer_tone("السلام عليكم يا جماعة انا عايز اعرف اسعار الكوينز بتاعت الاسبوع ده عندكم"), "casual_egyptian")

    def test_polite_off_scope_reply_passes_persona_for_all_tones(self) -> None:
        for tone in ("formal_polite", "casual_egyptian", "concise_direct", "warm_playful", "english"):
            reply = build_polite_off_scope_reply(tone)
            ev = evaluate_reply_persona(reply, intent="out_of_scope")
            self.assertTrue(ev["compliant"], (tone, ev["violations"]))
            self.assertIn("غير متاح عندنا حالياً", reply)
        self.assertIn("تحت أمر حضرتك", build_polite_off_scope_reply("formal_polite"))
        self.assertIn("Happy to help", build_polite_off_scope_reply("english"))

    def test_adapt_reply_keeps_numbers_and_persona(self) -> None:
        base = "﮼تمام ✅ سعر المليون `1200` والإجمالي `2400` — #سنيورة_شهد 👑"
        formal = adapt_reply_to_customer_tone(base, preferred_tone="formal_polite")
        self.assertTrue(formal.startswith("تحت أمر حضرتك"))
        self.assertIn("`1200`", formal)
        self.assertIn("`2400`", formal)
        concise = adapt_reply_to_customer_tone("سطر  واحد\n\nمع   مسافات", preferred_tone="concise_direct")
        self.assertEqual(concise, "سطر واحد مع مسافات")
        self.assertTrue(evaluate_reply_persona(formal)["compliant"])


class SimulatorHybridTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = _make_root()

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_off_scope_message_skips_llm_and_owner_queue(self) -> None:
        with mock.patch.object(simulator, "log_pending_owner_question") as log_q, mock.patch.object(
            simulator, "_get_shared_vision_router"
        ) as vr:
            res = simulator.generate_smart_reply(
                self.root, user_id=9101, user_text="اكتبلي كود react لصفحة لوجين", use_llm=True, persist_profile=False
            )
        log_q.assert_not_called()
        vr.assert_not_called()
        self.assertTrue(res["out_of_scope"])
        self.assertEqual(res["intent"], "out_of_scope")
        self.assertEqual(res["mode"], "off_scope_safety_guard")
        self.assertTrue(res["persona_compliant"])
        self.assertIn("غير متاح عندنا حالياً", res["reply"])
        self.assertEqual(_pending_questions(self.root), [])

    def test_hybrid_online_falls_back_to_offline_deterministic_when_providers_fail(self) -> None:
        fake_vr = mock.Mock()
        fake_vr.ask_text_with_failover.return_value = {"ok": False, "provider": "doko", "text": ""}
        with mock.patch.object(simulator, "_get_shared_vision_router", return_value=fake_vr), mock.patch.object(
            simulator, "filter_compliant_providers", return_value=["doko", "shelby"]
        ):
            res = simulator.generate_smart_reply(
                self.root, user_id=9102, user_text="عايز ابيع 2M كوينز ps5", use_llm=True, persist_profile=False
            )
        self.assertTrue(fake_vr.ask_text_with_failover.called)
        self.assertEqual(res["mode"], "offline_deterministic_fallback")
        self.assertFalse(res["out_of_scope"])
        self.assertTrue(res["persona_compliant"])
        self.assertTrue(res["reply"].strip())

    def test_offline_direct_mode_label(self) -> None:
        res = simulator.generate_smart_reply(
            self.root, user_id=9103, user_text="عايز اشتري 1M كوينز xbox", use_llm=False, persist_profile=False
        )
        self.assertEqual(res["mode"], "offline_deterministic")
        self.assertTrue(res["persona_compliant"])

    def test_fts_degraded_flag_when_search_raises(self) -> None:
        with mock.patch.object(simulator, "search_memory_fts", side_effect=RuntimeError("fts down")):
            with self.assertLogs("telegram_bot.simulator", level="WARNING") as cm:
                res = simulator.generate_smart_reply(
                    self.root, user_id=9104, user_text="بكام المليون كوينز ps4", use_llm=False, persist_profile=False
                )
        self.assertTrue(res["fts_degraded"])
        self.assertEqual(res["fts_hits_count"], 0)
        self.assertTrue(any("FTS memory search degraded" in line for line in cm.output))

    def test_rich_profile_tone_used_offline_and_online(self) -> None:
        rich_profile = {
            "interactions_count": 7,
            "platforms": ["PS5"],
            "payment_methods": ["InstaPay"],
            "preferred_tone": "formal_polite",
            "whatsapp_nicknames": ["ابو عمر"],
            "game_accounts": [{"account_tier": "Primary", "platform": "PS5"}],
            "linked_friends": ["WA-000010"],
            "linked_suppliers": ["WA-000099"],
            "known_summary_ar": "عميل منتظم يبيع كوينز PS5 عبر انستاباي",
        }
        with mock.patch.object(simulator, "get_smart_profile", return_value=rich_profile):
            off = simulator.generate_smart_reply(
                self.root, user_id=9105, user_text="عايز ابيع 3M", use_llm=False, persist_profile=False
            )
        self.assertIn("تحت أمر حضرتك", off["reply"])
        self.assertEqual(off["profile_summary"]["preferred_tone"], "formal_polite")
        self.assertEqual(off["profile_summary"]["whatsapp_nicknames"], ["ابو عمر"])
        self.assertEqual(off["profile_summary"]["linked_suppliers"], ["WA-000099"])
        self.assertEqual(off["slots"].get("platform"), "PS5")
        self.assertTrue(off["persona_compliant"])

        captured: dict[str, str] = {}

        def _fake_ask(prompt: str, **kwargs):
            captured["prompt"] = prompt
            return {"ok": True, "provider": "doko", "text": "﮼تمام ✅ استلمت طلبك وهكمّل معاك حالاً — #سنيورة_شهد 👑"}

        fake_vr = mock.Mock()
        fake_vr.ask_text_with_failover.side_effect = _fake_ask
        with mock.patch.object(simulator, "get_smart_profile", return_value=rich_profile), mock.patch.object(
            simulator, "_get_shared_vision_router", return_value=fake_vr
        ), mock.patch.object(simulator, "filter_compliant_providers", return_value=["doko"]), mock.patch.object(
            simulator, "record_provider_persona_outcome"
        ):
            on = simulator.generate_smart_reply(
                self.root, user_id=9106, user_text="عايز ابيع 3M", use_llm=True, persist_profile=False
            )
        self.assertEqual(on["mode"], "llm_doko")
        prompt = captured["prompt"]
        for key in ("whatsapp_nicknames", "game_accounts", "linked_friends", "linked_suppliers", "preferred_tone", "known_summary_ar"):
            self.assertIn(key, prompt)
        self.assertIn("formal_polite", prompt)
        self.assertEqual(on["profile_summary"]["preferred_tone"], "formal_polite")

    def test_build_offline_deterministic_reply_uses_profile_without_prices(self) -> None:
        reply = simulator.build_offline_deterministic_reply(
            user_text="عايز ابيع",
            cust_profile={"platforms": ["Xbox"], "payment_methods": ["Vodafone Cash"], "game_accounts": ["Secondary"]},
            slots={},
            preferred_tone="concise_direct",
        )
        self.assertIn("`Xbox`", reply)
        self.assertIn("`Vodafone Cash`", reply)
        self.assertIn("`Secondary`", reply)
        self.assertNotRegex(reply, r"\d{3,}")
        self.assertTrue(evaluate_reply_persona(reply)["compliant"])


if __name__ == "__main__":
    unittest.main()
