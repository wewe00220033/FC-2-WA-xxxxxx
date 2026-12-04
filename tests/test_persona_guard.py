# -*- coding: utf-8 -*-
"""Tests for DEC-014 Owner Persona Guard (سنيورة شهد / السنيورة) & dynamic bot brain identity."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

from engines.bot_brain_builder import rebuild_bot_brain  # noqa: E402
from engines.store import load_settings  # noqa: E402
from guards.persona_guard import (  # noqa: E402
    evaluate_reply_persona,
    filter_compliant_providers,
    is_provider_persona_allowed,
    persona_config,
    record_provider_persona_outcome,
    reset_provider_persona_status,
)


class TestPersonaGuard(unittest.TestCase):
    def test_rejects_wrong_identity_ai_disclosure_and_masculine_self_claims(self) -> None:
        settings = load_settings(ROOT)
        bad_replies = [
            "أهلاً بحضرتك في متجر زيزو للكوينز!",
            "بصفتي ذكاء اصطناعي لا أستطيع تنفيذ ذلك.",
            "أنا وسيط وبضمنلك حقك يا فندم.",
            "أنا مش عارف السعر دلوقتي بصراحة.",
            "تمام يا غالي <citation src='1'>مصدر</citation>",
        ]
        for bad in bad_replies:
            res = evaluate_reply_persona(bad, settings=settings)
            self.assertFalse(res["compliant"], f"Should reject non-compliant reply: {bad!r}")
            self.assertLess(res["score"], 1.0)
            self.assertGreaterEqual(len(res["violations"]), 1)

    def test_accepts_authentic_saynora_shahd_feminine_persona_with_100_percent_score(self) -> None:
        settings = load_settings(ROOT)
        good = (
            "﮼تمام ✅ نورتني مكانك #سنيورة_شهد 👑\n"
            "انا وسيطه ومش بسلم ولا بحاسب غير لما اضمن حق الطرفين، عشان أساعدك فوراً حددلي:\n"
            "1. كونسول ولا كمبيوتر؟\n"
            "2. هل الماركت مفتوح؟\n"
            "3. كم الكمية لديك؟"
        )
        res = evaluate_reply_persona(good, settings=settings, intent="sell_coins")
        self.assertTrue(res["compliant"], res)
        self.assertEqual(res["score"], 1.0)
        self.assertEqual(res["owner_name"], "سنيورة شهد")
        self.assertEqual(res["violations"], [])

    def test_provider_auto_exclusion_after_consecutive_failures_and_reset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            troot = pathlib.Path(tmp)
            (troot / "config").mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "config" / "settings.json", troot / "config" / "settings.json")

            self.assertTrue(is_provider_persona_allowed(troot, "doko"))
            rec1 = record_provider_persona_outcome(
                troot,
                "doko",
                passed=False,
                violations=[{"code": "FORBIDDEN_PHRASE", "detail": "زيزو"}],
            )
            self.assertFalse(rec1["excluded"])
            self.assertTrue(is_provider_persona_allowed(troot, "doko"))

            rec2 = record_provider_persona_outcome(
                troot,
                "doko",
                passed=False,
                violations=[{"code": "FORBIDDEN_PHRASE", "detail": "زيزو"}],
            )
            self.assertTrue(rec2["excluded"])
            self.assertFalse(is_provider_persona_allowed(troot, "doko"))
            self.assertEqual(filter_compliant_providers(troot, ["doko", "shelby"]), ["shelby"])

            reset_provider_persona_status(troot, "doko")
            self.assertTrue(is_provider_persona_allowed(troot, "doko"))

    def test_rebuild_bot_brain_uses_config_owner_persona_not_hardcoded_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            troot = pathlib.Path(tmp)
            (troot / "config").mkdir(parents=True, exist_ok=True)
            (troot / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
            (troot / "state").mkdir(parents=True, exist_ok=True)
            (troot / "voice_transcriber").mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "config" / "settings.json", troot / "config" / "settings.json")
            shutil.copy2(ROOT / "voice_transcriber" / "glossary.json", troot / "voice_transcriber" / "glossary.json")

            rebuild_bot_brain(troot)
            persona_path = troot / "archive" / "knowledge" / "zizo_persona_style.json"
            doc = json.loads(persona_path.read_text(encoding="utf-8"))
            self.assertEqual(doc["owner_name"], "سنيورة شهد")
            self.assertEqual(doc["store_name"], "السنيورة")
            self.assertEqual(doc["handle"], "#سنيورة_شهد")
            self.assertIn("زيزو", doc["forbidden_reply_phrases"])

    def test_simulator_rejects_and_excludes_non_compliant_llm_provider(self) -> None:
        from unittest import mock
        from telegram_bot.simulator import generate_smart_reply

        with tempfile.TemporaryDirectory() as tmp:
            troot = pathlib.Path(tmp)
            (troot / "config").mkdir(parents=True, exist_ok=True)
            (troot / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
            (troot / "state").mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "config" / "settings.json", troot / "config" / "settings.json")

            class FakeRouter:
                def __init__(self) -> None:
                    self.calls: list[str] = []

                def ask_text_with_failover(self, prompt_text: str, *, preferred_provider=None, allowed_providers=None):
                    seq = allowed_providers or ["doko", "shelby"]
                    prov = preferred_provider if preferred_provider in seq else (seq[0] if seq else "")
                    if not prov:
                        return {"ok": False, "text": "", "provider": "", "error": "no_allowed"}
                    self.calls.append(prov)
                    if prov == "doko":
                        return {"ok": True, "text": "أهلاً بيك في متجر زيزو للكوينز!", "provider": "doko"}
                    return {
                        "ok": True,
                        "text": "﮼تمام ✅ نورتني مكانك #سنيورة_شهد 👑 انا وسيطه وهساعدك فوراً على PS5.",
                        "provider": "shelby",
                    }

            fake = FakeRouter()
            with mock.patch("engines.vision_router.VisionRouter.from_project", return_value=fake):
                # Run 1: doko breaks persona ("زيزو"), simulator rejects doko and switches to shelby cleanly
                r1 = generate_smart_reply(troot, user_id=7001, user_text="عايز اشتري مليون كوينز PS5", use_llm=True)
                self.assertEqual(r1["mode"], "llm_shelby")
                self.assertTrue(r1["persona_compliant"])
                self.assertEqual(r1["persona_score"], 1.0)
                self.assertNotIn("زيزو", r1["reply"])

                # Simulate one more doko failure reaching threshold=2
                record_provider_persona_outcome(troot, "doko", passed=False, violations=[{"code": "FORBIDDEN_PHRASE", "detail": "زيزو"}])
                self.assertFalse(is_provider_persona_allowed(troot, "doko"))

                # Run 2: doko is now excluded so FakeRouter receives shelby directly without calling doko
                fake.calls.clear()
                r2 = generate_smart_reply(troot, user_id=7002, user_text="عايز اشتري 500k كوينز Xbox", use_llm=True)
                self.assertEqual(fake.calls, ["shelby"])
                self.assertEqual(r2["mode"], "llm_shelby")
                self.assertTrue(r2["persona_compliant"])

    def test_rejects_round5_persona_bypasses_and_blocks_bad_playbook_fallback(self) -> None:
        from telegram_bot.simulator import generate_smart_reply

        settings = load_settings(ROOT)
        bypasses = [
            "أنا Zizo وتحت أمرك",
            "أنا يا فندم وسيط موثوق",
            "أنا بوت مبرمج للرد عليك",
            "أنا عبارة عن نموذج لغوي",
            "بصفتي مساعد ذكي أقدر أساعدك",
            "أنا ذكاء اصطناعي ومساعد آلي جاهز لخدمتك",
            "أنا جاهز أخلصلك الطلب فوراً",
            "أنا متاح ومستنيك وأنا ضامنك",
            "أنا الوسيط بتاعك",
        ]
        for msg in bypasses:
            res = evaluate_reply_persona(msg, settings=settings)
            self.assertFalse(res["compliant"], f"Bypass slipped through guard: {msg!r} -> {res}")
            self.assertLess(res["score"], 1.0)

        # Even if smart_qa_playbook.json contains a poisoned fallback, simulator blocks it
        with tempfile.TemporaryDirectory() as tmp:
            troot = pathlib.Path(tmp)
            (troot / "config").mkdir(parents=True, exist_ok=True)
            (troot / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "config" / "settings.json", troot / "config" / "settings.json")
            poisoned = {
                "scenarios": [
                    {
                        "intent": "buy_coins",
                        "title": "Poisoned",
                        "keywords": ["كوينز", "اشتري"],
                        "strong_keywords": ["اشتري"],
                        "required_slots": [],
                        "smart_reply_ar": "أهلاً يا زيزو أنا بوت ذكاء اصطناعي!",
                    }
                ]
            }
            (troot / "archive" / "knowledge" / "smart_qa_playbook.json").write_text(
                json.dumps(poisoned, ensure_ascii=False), encoding="utf-8"
            )
            out = generate_smart_reply(troot, user_id=8801, user_text="عايز اشتري كوينز", use_llm=False)
            self.assertEqual(out["mode"], "safe_persona_fallback")
            self.assertTrue(out["persona_compliant"])
            self.assertNotIn("زيزو", out["reply"])

    def test_smart_sales_bot_welcome_never_leaks_owner_name_to_customers(self) -> None:
        settings = load_settings(ROOT)
        p_cfg = persona_config(settings)
        q_txt = "\n".join(p_cfg["onboarding_questions"])
        customer_welcome = (
            f"أهلاً بحضرتك في متجر {p_cfg['store_name']} ({p_cfg['handle']}) 👑\n"
            "أنا تحت أمرك في بيع وشراء كوينز EA FC، الحسابات والتضمين (Full / Primary / Secondary)، "
            "ومباريات FUT Champions وكروت الستور.\n\n"
            "عشان نبدأ فوراً بدون أي تأخير، ابعتلي:\n"
            f"{q_txt}"
        )
        res = evaluate_reply_persona(customer_welcome, settings=settings, intent="welcome")
        self.assertTrue(res["compliant"], res)
        self.assertEqual(res["score"], 1.0)
        self.assertNotIn("زيزو", customer_welcome)
        # Ensure live smart_sales_bot module checks owner_id before greeting with owner name
        bot_src = (ROOT / "telegram_bot" / "smart_sales_bot.py").read_text(encoding="utf-8")
        self.assertIn("if owner_id > 0 and chat_id == owner_id:", bot_src)
        self.assertIn("evaluate_reply_persona(cand_photo_reply", bot_src)


if __name__ == "__main__":
    unittest.main()
