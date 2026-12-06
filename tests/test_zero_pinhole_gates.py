# -*- coding: utf-8 -*-
"""Sprint 8B: Zero-Pinhole gate tests — feedback loop, 8k-currency, non-positive prices,
gender-neutral offline reply, and offline stacked-gates coverage."""

from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from guards.pricing_jump_guard import inspect_pricing_reply, NOT_IN_ALLOWED_PRICING, MAGNITUDE_X10_JUMP  # noqa: E402
from telegram_bot.simulator import build_offline_deterministic_reply, _run_stacked_reply_gates  # noqa: E402


def _make_root() -> pathlib.Path:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="fc2wa_8b_"))
    (tmp / "config").mkdir(parents=True, exist_ok=True)
    (tmp / "state").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "config" / "settings.json", tmp / "config" / "settings.json")
    return tmp


def _make_guard_ctx(*, published: bool = True, pricing_cfg: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        piece_input=SimpleNamespace(
            payload={
                "published": published,
                "pricing_cfg": pricing_cfg or {},
                "pricing_quote": None,
                "intent": "sell_coins",
            }
        )
    )


class Test8kCurrencyExtraction(unittest.TestCase):
    """inspect_pricing_reply must flag 8k/8-alf combined with currency as 8000."""

    def _verdict(self, text: str, published: bool = True) -> object:
        output = SimpleNamespace(text=text)
        ctx = _make_guard_ctx(published=published)
        return inspect_pricing_reply(output, ctx)

    def test_8k_junieh_flagged_as_not_allowed(self) -> None:
        """'8k جنيه' must resolve to 8000 and be flagged (no matching allowed value)."""
        v = self._verdict("السعر 8k جنيه")
        self.assertFalse(v.passed, "8k جنيه يجب أن يُرفض لأنه ليس في القيم المسموحة")
        codes = [vi.violation_code for vi in v.violations]
        self.assertTrue(
            any(c in (NOT_IN_ALLOWED_PRICING, MAGNITUDE_X10_JUMP) for c in codes),
            f"كود المخالفة المتوقع NOT_IN_ALLOWED_PRICING أو MAGNITUDE_X10_JUMP، ووجدنا: {codes}",
        )

    def test_8k_ar_junieh_flagged(self) -> None:
        """'٨ك جنيه' (Arabic k) must also resolve to 8000 and be flagged."""
        v = self._verdict("المبلغ ٨ك جنيه")
        self.assertFalse(v.passed, "٨ك جنيه يجب أن يُرفض")

    def test_8000_junieh_flagged(self) -> None:
        """'٨٠٠٠ جنيه' must be flagged when not in allowed pricing."""
        v = self._verdict("المجموع ٨٠٠٠ جنيه")
        self.assertFalse(v.passed, "٨٠٠٠ جنيه يجب أن يُرفض إذا لم يكن في القيم المسموحة")


class TestNonPositiveCurrencyPrice(unittest.TestCase):
    """inspect_pricing_reply must reject non-positive currency-bound prices."""

    def _verdict(self, text: str) -> object:
        output = SimpleNamespace(text=text)
        ctx = _make_guard_ctx(published=True)
        return inspect_pricing_reply(output, ctx)

    def test_negative_junieh_rejected(self) -> None:
        """'-50 جنيه' must produce NOT_IN_ALLOWED_PRICING violation."""
        v = self._verdict("الصافي -50 جنيه")
        self.assertFalse(v.passed, "-50 جنيه يجب أن يُرفض")
        codes = [vi.violation_code for vi in v.violations]
        self.assertIn(
            NOT_IN_ALLOWED_PRICING, codes,
            f"توقعنا NOT_IN_ALLOWED_PRICING ووجدنا: {codes}",
        )

    def test_zero_egp_rejected(self) -> None:
        """'0 EGP' (zero price) must be flagged as non-positive."""
        v = self._verdict("السعر 0 EGP")
        self.assertFalse(v.passed, "0 EGP يجب أن يُرفض")
        codes = [vi.violation_code for vi in v.violations]
        self.assertIn(NOT_IN_ALLOWED_PRICING, codes)


class TestOfflineDeterministicGenderNeutral(unittest.TestCase):
    """build_offline_deterministic_reply must not emit 'معاكي' (directed at masculine)."""

    def test_no_maakki_in_facts_reply(self) -> None:
        reply = build_offline_deterministic_reply(
            user_text="كام السعر؟",
            cust_profile={"platforms": ["PS5"], "payment_methods": ["InstaPay"]},
            slots={},
        )
        self.assertNotIn("معاكي", reply, "الرد الأوفلاين يجب أن يكون محايداً (معاك لا معاكي)")

    def test_has_maak_in_facts_reply(self) -> None:
        reply = build_offline_deterministic_reply(
            user_text="كام السعر؟",
            cust_profile={"platforms": ["PS5"], "payment_methods": ["InstaPay"]},
            slots={},
        )
        self.assertIn("معاك", reply, "الرد يجب أن يحتوي على 'معاك' بدلاً من 'معاكي'")


class TestRunStackedReplyGatesOffline(unittest.TestCase):
    """_run_stacked_reply_gates must reject price-violating text even in offline path."""

    def setUp(self) -> None:
        self.root = _make_root()

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_compliant_reply_passes_all_gates(self) -> None:
        from telegram_bot.simulator import load_settings

        settings = load_settings(self.root)
        ok, _eval, reasons = _run_stacked_reply_gates(
            self.root,
            "نورتني مكانك #سنيورة_شهد 👑 قولي منصتك والكمية.",
            settings=settings,
            p_live={"published": False},
            pricing_quote=None,
            resolved_intent="price_inquiry",
        )
        self.assertTrue(ok, f"رد متوافق يجب أن يجتاز كل البوابات، الأسباب: {reasons}")

    def test_invented_price_blocked_by_stacked_gates(self) -> None:
        from telegram_bot.simulator import load_settings

        settings = load_settings(self.root)
        # Published=False but reply invents a price => gate 2 (_llm_reply_respects_pricing) blocks it
        ok, _eval, reasons = _run_stacked_reply_gates(
            self.root,
            "السعر 800 جنيه لكل مليون كوينز",
            settings=settings,
            p_live={"published": False},
            pricing_quote=None,
            resolved_intent="price_inquiry",
        )
        self.assertFalse(ok, f"اختراع سعر وقت published=False يجب أن يُرفض، الأسباب: {reasons}")
        self.assertTrue(len(reasons) > 0, "يجب أن تكون هناك أسباب واضحة للرفض")


class TestFeedbackLoopAttempt2(unittest.TestCase):
    """generate_smart_reply must pass Violation Feedback to provider on attempt 2 and succeed."""

    def setUp(self) -> None:
        self.root = _make_root()

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_attempt2_succeeds_after_violation_feedback(self) -> None:
        """Mocked provider: attempt1 returns invented price (rejected), attempt2 returns clean reply (accepted)."""
        import telegram_bot.simulator as sim

        bad_reply = "السعر 8000 جنيه لكل مليون"
        good_reply = "نورتني مكانك #سنيورة_شهد 👑 قولي الكمية والمنصة."
        call_count = {"n": 0}

        def fake_ask(prompt, *, preferred_provider, allowed_providers):
            call_count["n"] += 1
            text = bad_reply if call_count["n"] == 1 else good_reply
            return {"ok": True, "text": text, "provider": preferred_provider}

        fake_vr = mock.MagicMock()
        fake_vr.ask_text_with_failover.side_effect = fake_ask

        with (
            mock.patch.object(sim, "_get_shared_vision_router", return_value=fake_vr),
            mock.patch.object(sim, "filter_compliant_providers", return_value=["doko"]),
            mock.patch("engines.puzzle_kernel.load_puzzle_settings", return_value={"provider_chain": ["doko"], "max_attempts_per_provider": 2}),
            mock.patch.object(sim, "record_provider_persona_outcome"),
            mock.patch.object(sim, "search_memory_fts", return_value=[]),
            mock.patch.object(sim, "get_smart_profile", return_value={}),
            mock.patch.object(sim, "lookup_menu_answer", return_value=None),
        ):
            result = sim.generate_smart_reply(
                self.root,
                user_id=99,
                user_text="كام السعر؟",
                use_llm=True,
            )

        self.assertEqual(call_count["n"], 2, f"المتوقع استدعاءان (attempt1 مرفوض + attempt2 مقبول)، تم {call_count['n']}")
        self.assertEqual(result["reply"], good_reply, "الرد النهائي يجب أن يكون الرد النظيف من المحاولة الثانية")
        self.assertIn("llm_doko", result.get("mode", ""), f"الوضع يجب أن يشير لـ llm_doko، وجدنا: {result.get('mode')}")


class TestTurn80FinalCoverage(unittest.TestCase):
    """Sprint 8C-2b: iterative GAN loop edge cases + turn-80 eval gate."""

    def setUp(self) -> None:
        import json

        from evals.run_evals import _GAN_PRICING_CFG

        self.root = _make_root()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "config" / "pricing_live.json").write_text(json.dumps(_GAN_PRICING_CFG, ensure_ascii=False), encoding="utf-8")

    def test_gan_loop_rejects_zero_max_rounds(self) -> None:
        from engines.gan_trainer import run_iterative_gan_loop

        with self.assertRaises(ValueError):
            run_iterative_gan_loop(self.root, question="السعر كام لـ 500K", max_rounds=0, queue_for_hitl=False)

    def test_gan_loop_empty_question_resolution(self) -> None:
        from engines.gan_trainer import run_iterative_gan_loop

        res = run_iterative_gan_loop(self.root, question="", queue_for_hitl=False)
        self.assertFalse(res["ok"])
        self.assertEqual(res["resolution"], "empty_question")

    def test_gan_loop_custom_critic_warning_blocks_authentic_100(self) -> None:
        from engines.gan_trainer import run_iterative_gan_loop
        from evals.run_evals import _GAN_GOOD_REPLY, _GAN_PRICING_QUOTE

        res = run_iterative_gan_loop(
            self.root,
            question="السعر كام لـ 500K",
            generator_fn=lambda _prompt: _GAN_GOOD_REPLY,
            critic_fn=lambda _q, _c: {"passed": True, "issues": ["WARN"]},
            expected_rate=800.0,
            pricing_quote=_GAN_PRICING_QUOTE,
            max_rounds=2,
            queue_for_hitl=False,
        )
        self.assertFalse(res["authentic_real"])
        self.assertLessEqual(res["quality_score"], 99)

    def test_evals_turn80_gate_is_true(self) -> None:
        from evals.run_evals import run_all_evals

        self.assertIs(run_all_evals(ROOT)["turn80_hybrid_safety_and_gan_ok"], True)


if __name__ == "__main__":
    unittest.main()
