# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from engines.puzzle_contracts import PieceInput, PieceOutput, PuzzleContext
from engines.puzzle_kernel import execute_with_guard_loop
from engines.store import load_settings, read_json
from guards.pricing_jump_guard import (
    MAGNITUDE_X01_DROP,
    MAGNITUDE_X10_JUMP,
    NOT_IN_ALLOWED_PRICING,
    TIER_DIRECTION_REVERSED,
    TIER_STEP_OVERFLOW,
    TOTAL_PAYOUT_NON_MONOTONIC,
    UNPUBLISHED_PRICE_INVENTION,
    WRONG_TIER_RATE,
    build_pricing_guard,
    inspect_pricing_reply,
    tier_payout_grid,
    validate_tier_monotonic_and_steps,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _cfg(small=700.0, mid=800.0, large=900.0, merchant=1000.0, published=True) -> dict:
    return {
        "published": published,
        "amount_unit_rules": {
            "mid_threshold_millions": 0.5,
            "large_threshold_millions": 1.0,
            "reject_mid_small_labels": ["100K", "200K"],
        },
        "rates_per_1m": {
            "flat_mode": False,
            "merchant_sell_per_1m": merchant,
            "tier_small_50k_to_under_500k": small,
            "tier_mid_500k_to_under_1m": mid,
            "tier_large_1m_to_50m": large,
            "vip": {"enabled": False, "price_per_1m": None, "member_ids": []},
        },
        "transfer_fees_pct": {"extraction_status": "pending_provider_extraction"},
    }


def _ctx(expected_rate=800.0, *, cfg=None, quote=True) -> PuzzleContext:
    cfg = cfg if cfg is not None else _cfg()
    payload = {"pricing_cfg": cfg, "expected_rate": expected_rate, "amount_label": "500K"}
    if quote:
        payload["pricing_quote"] = {"ok": True, "direction": "sell_to_merchant", "rate_per_1m": expected_rate, "gross_amount": round(0.5 * expected_rate, 2)}
    return PuzzleContext(request_id="req-s3", piece_input=PieceInput(piece_id="pricing_reply", payload=payload))


def _codes(verdict) -> list[str]:
    return [v.violation_code for v in verdict.violations]


def _tmp_root(td: str) -> pathlib.Path:
    root = pathlib.Path(td)
    (root / "config").mkdir(parents=True)
    settings = {"puzzle_kernel": {"provider_chain": ["doko", "shelby"], "max_attempts_per_provider": 2, "max_tier_step_pct": 25.0, "fail_closed_fallback_ar": "رد آمن بلا أرقام"}}
    (root / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
    return root


class TestPricingJumpGuard(unittest.TestCase):
    def test_x10_jump_8000_vs_800_classified(self) -> None:
        verdict = inspect_pricing_reply(PieceOutput(text="سعر شريحتك 8000 جنيه للمليون"), _ctx())
        self.assertFalse(verdict.passed)
        self.assertEqual(_codes(verdict), [MAGNITUDE_X10_JUMP])
        self.assertEqual(verdict.violations[0].bad_value, 8000.0)

    def test_x01_drop_80_vs_800_classified(self) -> None:
        verdict = inspect_pricing_reply(PieceOutput(text="سعر شريحتك 80 جنيه للمليون"), _ctx())
        self.assertEqual(_codes(verdict), [MAGNITUDE_X01_DROP])

    def test_zizo_500k_rejects_1m_rate_900_accepts_800(self) -> None:
        bad = inspect_pricing_reply(PieceOutput(text="سعر شريحتك 900 جنيه للمليون"), _ctx())
        self.assertEqual(_codes(bad), [WRONG_TIER_RATE])
        good = inspect_pricing_reply(PieceOutput(text="سعر شريحتك 800 جنيه للمليون والإجمالي 400 جنيه"), _ctx())
        self.assertTrue(good.passed, _codes(good))
        no_quote = inspect_pricing_reply(PieceOutput(text="سعر شريحتك 900 جنيه للمليون"), _ctx(quote=False))
        self.assertEqual(_codes(no_quote), [WRONG_TIER_RATE])

    def test_reversed_direction_and_unknown_number(self) -> None:
        reversed_v = inspect_pricing_reply(PieceOutput(text="سعر شريحتك 800 جنيه للمليون"), _ctx(900.0))
        self.assertEqual(_codes(reversed_v), [TIER_DIRECTION_REVERSED])
        unknown = inspect_pricing_reply(PieceOutput(text="سعر شريحتك 777 جنيه للمليون"), _ctx())
        self.assertEqual(_codes(unknown), [NOT_IN_ALLOWED_PRICING])

    def test_unpublished_live_config_blocks_any_price(self) -> None:
        live = read_json(ROOT / "config" / "pricing_live.json", default={})
        self.assertIs(live.get("published"), False)
        ctx = PuzzleContext(request_id="req-u", piece_input=PieceInput(piece_id="pricing_reply", payload={"pricing_cfg": live}))
        blocked = inspect_pricing_reply(PieceOutput(text="المليون بـ 800 جنيه"), ctx)
        self.assertEqual(_codes(blocked), [UNPUBLISHED_PRICE_INVENTION])
        safe = inspect_pricing_reply(PieceOutput(text="ثواني هراجع التسعير وأرجعلك"), ctx)
        self.assertTrue(safe.passed)

    def test_guard_loop_repairs_on_attempt_2_then_fail_closed(self) -> None:
        feedback_seen: list = []

        def doko(_c, feedback):
            feedback_seen.append(feedback)
            return PieceOutput(text="سعر شريحتك 8000 جنيه" if feedback is None else "سعر شريحتك 800 جنيه")

        def always_bad(_c, _f):
            return PieceOutput(text="سعر شريحتك 8000 جنيه")

        with tempfile.TemporaryDirectory() as td:
            root = _tmp_root(td)
            ok = execute_with_guard_loop(root, context=_ctx(), providers={"doko": doko}, guards=[build_pricing_guard()])
            bad = execute_with_guard_loop(root, context=_ctx(), providers={"doko": always_bad, "shelby": always_bad}, guards=[build_pricing_guard()])
        self.assertTrue(ok.ok)
        self.assertEqual(len(ok.attempts), 2)
        self.assertIn("violation_code=MAGNITUDE_X10_JUMP", feedback_seen[1])
        self.assertFalse(bad.ok)
        self.assertEqual(bad.status, "fail_closed")
        self.assertEqual([a.provider for a in bad.attempts], ["doko", "doko", "shelby", "shelby"])
        self.assertNotIn("8000", bad.client_message)

    def test_monotonic_grid_steps_and_unit_note(self) -> None:
        settings = load_settings(ROOT)
        self.assertEqual(float(settings["puzzle_kernel"]["max_tier_step_pct"]), 25.0)
        self.assertTrue(validate_tier_monotonic_and_steps(_cfg(), settings=settings).passed)
        grid = {row["label"]: row for row in tier_payout_grid(_cfg(), settings=settings)}
        self.assertEqual(list(grid), ["50K", "100K", "200K", "499K", "500K", "999K", "1M", "5M", "50M"])
        self.assertTrue(grid["100K"]["unit_label_note"] and grid["200K"]["unit_label_note"])
        self.assertEqual(grid["500K"]["unit_label_note"], "")
        overflow = validate_tier_monotonic_and_steps(_cfg(small=500.0), settings=settings)
        self.assertIn(TIER_STEP_OVERFLOW, _codes(overflow))
        dropped = validate_tier_monotonic_and_steps(_cfg(small=900.0, mid=800.0, large=850.0), settings=settings)
        self.assertIn(TOTAL_PAYOUT_NON_MONOTONIC, _codes(dropped))
        self.assertIn(TIER_DIRECTION_REVERSED, _codes(dropped))

    def test_works_under_force_stdlib(self) -> None:
        code = (
            "from engines.puzzle_contracts import PYDANTIC_AVAILABLE, PieceInput, PieceOutput, PuzzleContext; "
            "from guards.pricing_jump_guard import inspect_pricing_reply; "
            "c=PuzzleContext(request_id='r', piece_input=PieceInput(piece_id='p', payload={'published': True, 'expected_rate': 800})); "
            "v=inspect_pricing_reply(PieceOutput(text='سعر شريحتك 8000 جنيه'), c); "
            "assert not PYDANTIC_AVAILABLE and not v.passed and v.violations[0].violation_code=='MAGNITUDE_X10_JUMP'"
        )
        env = dict(os.environ, PUZZLE_FORCE_STDLIB="1", PYTHONPATH=str(ROOT))
        proc = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=ROOT, env=env, text=True, capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
