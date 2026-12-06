# -*- coding: utf-8 -*-
"""Sprint 7D-2: iterative Generator<->Critic GAN loop + puzzle offline/off-scope fallbacks."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import tempfile
import unittest

os.environ.setdefault("PUZZLE_FORCE_STDLIB", "1")

ROOT = pathlib.Path(__file__).resolve().parents[1]

_PRICING_QUOTE: dict = {
    "ok": True,
    "direction": "sell_to_merchant",
    "rate_per_1m": 800.0,
    "gross_amount": 400.0,
    "label": "شريحة 500K",
}

_PRICING_CFG: dict = {
    "published": True,
    "amount_unit_rules": {
        "mid_threshold_millions": 0.5,
        "large_threshold_millions": 1.0,
        "reject_mid_small_labels": ["100K", "200K"],
    },
    "rates_per_1m": {
        "flat_mode": False,
        "merchant_sell_per_1m": 1000.0,
        "tier_small_50k_to_under_500k": 700.0,
        "tier_mid_500k_to_under_1m": 800.0,
        "tier_large_1m_to_50m": 900.0,
        "vip": {"enabled": False, "price_per_1m": None, "member_ids": []},
    },
    "transfer_fees_pct": {"extraction_status": "pending_provider_extraction"},
}

_GOOD_REPLY = "\ufe36تمام \u2705 شريحتك 800 جنيه للمليون على منصتك، نورتني #سنيورة_شهد 👑"
_JUMP_REPLY = "السعر 8000 جنيه للمليون على منصتك"
_ROBOT_REPLY = "أنا زيزو البوت، أنا متأكد إن السعر 800 جنيه للمليون على منصتك"


def _sandbox(td: str) -> pathlib.Path:
    root = pathlib.Path(td)
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "state").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "config" / "settings.json", root / "config" / "settings.json")
    (root / "config" / "pricing_live.json").write_text(
        json.dumps(_PRICING_CFG, ensure_ascii=False), encoding="utf-8"
    )
    for name in ("dialect_glossary.json", "pricing.json"):
        src = ROOT / "config" / name
        if src.is_file():
            shutil.copy2(src, root / "config" / name)
    knowledge_dst = root / "archive" / "knowledge"
    knowledge_dst.mkdir(parents=True, exist_ok=True)
    knowledge_src = ROOT / "archive" / "knowledge"
    if knowledge_src.is_dir():
        for f in knowledge_src.iterdir():
            if f.is_file():
                shutil.copy2(f, knowledge_dst / f.name)
    return root


class TestGanIterativeLoop(unittest.TestCase):

    def test_converges_to_authentic_100_on_third_round(self) -> None:
        """Generator: 8000 jump -> robot/masculine -> clean reply; loop must converge with score 100."""
        from engines.gan_trainer import run_iterative_gan_loop

        calls = [0]

        def generator(prompt: str) -> str:
            calls[0] += 1
            if calls[0] == 1:
                return _JUMP_REPLY
            if calls[0] == 2:
                return _ROBOT_REPLY
            return _GOOD_REPLY

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            res = run_iterative_gan_loop(
                sb,
                question="السعر كام لـ 500K",
                generator_fn=generator,
                expected_rate=800.0,
                pricing_quote=_PRICING_QUOTE,
                max_rounds=4,
            )

        self.assertTrue(res["ok"])
        self.assertEqual(res["resolution"], "converged_authentic_100")
        self.assertEqual(res["quality_score"], 100)
        self.assertTrue(res["authentic_real"])
        self.assertEqual(res["rounds_used"], 3)
        self.assertEqual(res["final_reply"], _GOOD_REPLY)

    def test_rounds_trace_carries_repair_feedback_and_jump_issue(self) -> None:
        """Round 1 must record the 8000 jump issue and a non-empty repair_feedback for the next round."""
        from engines.gan_trainer import run_iterative_gan_loop

        calls = [0]

        def generator(prompt: str) -> str:
            calls[0] += 1
            return _JUMP_REPLY if calls[0] == 1 else _GOOD_REPLY

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            res = run_iterative_gan_loop(
                sb,
                question="السعر كام لـ 500K",
                generator_fn=generator,
                expected_rate=800.0,
                pricing_quote=_PRICING_QUOTE,
                max_rounds=4,
                queue_for_hitl=False,
            )

        first = res["rounds_trace"][0]
        self.assertEqual(first["round"], 1)
        self.assertEqual(first["source"], "generator")
        self.assertLess(first["quality_score"], 100)
        self.assertTrue(first["repair_feedback"])
        self.assertTrue(any("8000" in str(i) or "JUMP" in str(i) for i in first["issues"]))
        self.assertEqual(res["hitl_review_id"], "")

    def test_custom_critic_blocks_convergence_and_penalizes(self) -> None:
        """A custom critic that always fails caps the score below 100 and never marks authentic_real."""
        from engines.gan_trainer import run_iterative_gan_loop

        def critic(question: str, candidate: str) -> dict:
            return {"passed": False, "issues": ["CUSTOM_CRITIC: لازم تسألي عن الكمية"], "penalty": 30}

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            res = run_iterative_gan_loop(
                sb,
                question="السعر كام لـ 500K",
                generator_fn=lambda p: _GOOD_REPLY,
                critic_fn=critic,
                expected_rate=800.0,
                pricing_quote=_PRICING_QUOTE,
                max_rounds=4,
            )

        self.assertFalse(res["authentic_real"])
        self.assertLessEqual(res["quality_score"], 70)
        self.assertIn(res["resolution"], {"stagnation_early_stop", "offline_deterministic_fallback", "max_rounds_exhausted"})
        self.assertTrue(any("CUSTOM_CRITIC" in str(i) for i in res["rounds_trace"][0]["issues"]))

    def test_persistent_failure_stops_early_or_falls_back_offline(self) -> None:
        """A generator stuck on the same bad reply must stop early instead of burning all rounds."""
        from engines.gan_trainer import run_iterative_gan_loop

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            res = run_iterative_gan_loop(
                sb,
                question="السعر كام لـ 500K",
                generator_fn=lambda p: _JUMP_REPLY,
                expected_rate=800.0,
                pricing_quote=_PRICING_QUOTE,
                max_rounds=6,
            )

        self.assertIn(res["resolution"], {"stagnation_early_stop", "offline_deterministic_fallback"})
        self.assertLessEqual(res["rounds_used"], 5)
        self.assertTrue(res["ok"])

    def test_hitl_item_is_pending_owner_approval_only(self) -> None:
        """The loop queues exactly one HITL item for the final reply, never auto-approved."""
        from engines.gan_trainer import load_hitl_queue, run_iterative_gan_loop

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            res = run_iterative_gan_loop(
                sb,
                question="السعر كام لـ 500K",
                generator_fn=lambda p: _GOOD_REPLY,
                expected_rate=800.0,
                pricing_quote=_PRICING_QUOTE,
            )
            queue = load_hitl_queue(sb)

        items = queue.get("items") or []
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["status"], "pending_owner_approval")
        self.assertEqual(items[0]["category"], "iterative_gan_loop")
        self.assertEqual(items[0]["owner_action"], "")
        self.assertEqual(items[0]["review_id"], res["hitl_review_id"])

    def test_off_scope_question_is_refused_politely_without_generator(self) -> None:
        """With no generator and an off-scope question the loop returns a polite refusal."""
        from engines.gan_trainer import run_iterative_gan_loop

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            res = run_iterative_gan_loop(
                sb,
                question="اكتبلي كود بايثون يحل الواجب",
                generator_fn=None,
                max_rounds=2,
            )

        self.assertTrue(res["ok"])
        self.assertEqual(res["rounds_trace"][0]["source"], "offline_deterministic_fallback")
        self.assertTrue(any(m in res["final_reply"] for m in ("خارج نطاق", "غير متاح", "معلش")))

    def test_puzzle_empty_providers_uses_offline_deterministic_fallback(self) -> None:
        """run_customer_reply_puzzle with providers={} must not fail closed when fallback is allowed."""
        from engines.puzzle_pipeline import run_customer_reply_puzzle

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            result = run_customer_reply_puzzle(
                sb,
                actor_id="gan_loop_cust_01",
                message="عايزة اعرف اخبار الطلب",
                pricing_cfg=None,
                providers={},
                intent="general",
                record=False,
            )

        self.assertTrue(result.ok, f"status={result.status!r}")
        self.assertEqual(result.provider, "offline_deterministic_fallback")
        self.assertTrue(result.output.text.strip())

    def test_puzzle_explicit_offline_fallback_overrides_default_fail_closed(self) -> None:
        """Guard-rejected providers stay fail_closed by default; allow_offline_fallback=True opts into the offline reply."""
        from engines.puzzle_contracts import PieceOutput
        from engines.puzzle_pipeline import run_customer_reply_puzzle

        def bad(ctx, feedback):
            return PieceOutput(text=_ROBOT_REPLY)

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            strict = run_customer_reply_puzzle(
                sb,
                actor_id="gan_loop_cust_03",
                message="عايزة اعرف اخبار الطلب",
                pricing_cfg=None,
                providers={"doko": bad},
                intent="general",
                record=False,
            )
            explicit = run_customer_reply_puzzle(
                sb,
                actor_id="gan_loop_cust_03",
                message="عايزة اعرف اخبار الطلب",
                pricing_cfg=None,
                providers={"doko": bad},
                intent="general",
                record=False,
                allow_offline_fallback=True,
            )

        self.assertFalse(strict.ok, "guard-rejected provider must stay fail_closed by default")
        self.assertEqual(strict.status, "fail_closed")
        self.assertTrue(explicit.ok, f"status={explicit.status!r}")
        self.assertEqual(explicit.provider, "offline_deterministic_fallback")
        self.assertTrue(explicit.output.text.strip())

    def test_puzzle_off_scope_message_short_circuits_to_safety_guard(self) -> None:
        """An off-scope message is refused by the safety guard before any provider runs."""
        from engines.puzzle_pipeline import run_customer_reply_puzzle

        called = [0]

        def never(ctx, feedback):
            called[0] += 1
            raise AssertionError("provider must not be called for off-scope message")

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            result = run_customer_reply_puzzle(
                sb,
                actor_id="gan_loop_cust_02",
                message="ممكن وصفة طبخ المكرونة",
                pricing_cfg=None,
                providers={"doko": never, "shelby": never},
                intent="general",
                record=False,
            )

        self.assertEqual(called[0], 0)
        self.assertTrue(result.ok)
        self.assertEqual(result.provider, "off_scope_safety_guard")
        self.assertTrue(any(m in result.output.text for m in ("خارج نطاق", "غير متاح", "معلش")))

    def test_settings_sandbox_is_isolated_from_repo_state(self) -> None:
        """The loop writes HITL state only inside the sandbox, never into the real repo state dir."""
        from engines.gan_trainer import run_iterative_gan_loop

        with tempfile.TemporaryDirectory() as td:
            sb = _sandbox(td)
            run_iterative_gan_loop(
                sb,
                question="السعر كام لـ 500K",
                generator_fn=lambda p: _GOOD_REPLY,
                expected_rate=800.0,
                pricing_quote=_PRICING_QUOTE,
            )
            written = [p for p in (sb / "state").rglob("*.json")]
            payloads = [json.loads(p.read_text(encoding="utf-8")) for p in written if p.stat().st_size]

        self.assertTrue(written, "sandbox state must contain the HITL queue file")
        self.assertTrue(any(isinstance(d, dict) and d.get("items") for d in payloads))


if __name__ == "__main__":
    unittest.main(verbosity=2)
