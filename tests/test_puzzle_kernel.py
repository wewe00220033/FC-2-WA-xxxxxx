# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from engines.puzzle_contracts import (
    GuardVerdict,
    GuardViolation,
    PieceInput,
    PieceOutput,
    PuzzleContext,
    export_contract_schemas,
)
from engines.puzzle_kernel import (
    HOOK_ORDER,
    PLUGGY_AVAILABLE,
    PuzzleKernel,
    execute_with_guard_loop,
    hookimpl,
    load_puzzle_settings,
)


class TestPuzzleKernel(unittest.TestCase):
    ROOT = pathlib.Path(__file__).resolve().parents[1]

    def _root(self, td: str, *, chain=None, attempts=2) -> pathlib.Path:
        root = pathlib.Path(td)
        (root / "config").mkdir(parents=True)
        settings = {
            "puzzle_kernel": {
                "enabled": True,
                "shadow_mode": True,
                "provider_chain": chain or ["doko", "shelby"],
                "max_attempts_per_provider": attempts,
                "max_tier_step_pct": 25.0,
                "fail_closed_fallback_ar": "رد آمن بلا أرقام",
            }
        }
        (root / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
        return root

    @staticmethod
    def _context() -> PuzzleContext:
        return PuzzleContext(request_id="req-1", piece_input=PieceInput(piece_id="quote", payload={"expected": 800}))

    @staticmethod
    def _price_guard(output: PieceOutput, context: PuzzleContext) -> GuardVerdict:
        expected = context.piece_input.payload["expected"]
        actual = output.data.get("price")
        if actual == expected:
            return GuardVerdict(passed=True)
        return GuardVerdict(
            passed=False,
            violations=[GuardViolation(violation_code="PRICE_ZERO_DRIFT", expected_hint=f"price must equal {expected}", bad_value=actual)],
        )

    def test_contract_rejects_invalid_input_and_exports_schema(self) -> None:
        with self.assertRaises(Exception):
            PieceInput.from_dict({"piece_id": "", "payload": {}})
        schemas = export_contract_schemas()
        self.assertIn("GuardViolation", schemas)
        self.assertEqual(schemas["GuardViolation"]["type"], "object")

    def test_invalid_provider_output_becomes_structured_violation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, chain=["doko"], attempts=1)
            result = execute_with_guard_loop(root, context=self._context(), providers={"doko": lambda _c, _f: {"text": 800}}, guards=[])
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "fail_closed")
        self.assertEqual(result.attempts[0].violations[0].violation_code, "INVALID_PIECE_OUTPUT")
        self.assertEqual(result.client_message, "رد آمن بلا أرقام")

    @unittest.skipIf(os.environ.get("PUZZLE_FORCE_STDLIB") == "1", "Requires pluggy active; stdlib fallback covered separately")
    def test_hook_order_is_deterministic_with_pluggy(self) -> None:
        events: list[str] = []

        class Plugin:
            @hookimpl
            def resolve_context(self, state): events.append("resolve_context")
            @hookimpl
            def compute_quote(self, state): events.append("compute_quote")
            @hookimpl
            def generate_candidate(self, state): events.append("generate_candidate")
            @hookimpl
            def validate_gates(self, state): events.append("validate_gates")
            @hookimpl
            def feedback_repair(self, state): events.append("feedback_repair")
            @hookimpl
            def record_outcome(self, state): events.append("record_outcome")

        kernel = PuzzleKernel()
        kernel.register(Plugin())
        self.assertEqual(kernel.execute({}), list(HOOK_ORDER))
        self.assertEqual(events, list(HOOK_ORDER))
        self.assertTrue(PLUGGY_AVAILABLE)

    def test_clean_clone_fallback_without_pluggy_or_pydantic(self) -> None:
        code = (
            "from engines.puzzle_contracts import PYDANTIC_AVAILABLE, PieceInput; "
            "from engines.puzzle_kernel import PLUGGY_AVAILABLE, PuzzleKernel; "
            "x=PieceInput.from_dict({'piece_id':'x','payload':{}}); "
            "assert not PYDANTIC_AVAILABLE and not PLUGGY_AVAILABLE and x.to_dict()['piece_id']=='x'; "
            "assert PuzzleKernel().execute({})==[]"
        )
        env = dict(os.environ, PUZZLE_FORCE_STDLIB="1", PYTHONPATH=str(self.ROOT))
        proc = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=self.ROOT, env=env, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_800_vs_8000_repairs_same_provider_on_second_attempt(self) -> None:
        feedback_seen: list[str | None] = []

        def doko(_context, feedback):
            feedback_seen.append(feedback)
            price = 8000 if feedback is None else 800
            return PieceOutput(text=f"السعر {price}", data={"price": price})

        with tempfile.TemporaryDirectory() as td:
            result = execute_with_guard_loop(self._root(td, chain=["doko"]), context=self._context(), providers={"doko": doko}, guards=[self._price_guard])
        self.assertTrue(result.ok)
        self.assertEqual(result.output.data["price"], 800)
        self.assertEqual(len(result.attempts), 2)
        self.assertIn("violation_code=PRICE_ZERO_DRIFT", feedback_seen[1])
        self.assertIn("expected_hint=price must equal 800", feedback_seen[1])
        self.assertIn("bad_value=8000", feedback_seen[1])

    def test_escalates_to_second_provider_after_two_failures(self) -> None:
        calls = {"doko": 0, "shelby": 0}

        def bad(_context, _feedback):
            calls["doko"] += 1
            return PieceOutput(text="غلط", data={"price": 8000})

        def good(_context, _feedback):
            calls["shelby"] += 1
            return PieceOutput(text="السعر 800", data={"price": 800})

        with tempfile.TemporaryDirectory() as td:
            result = execute_with_guard_loop(self._root(td), context=self._context(), providers={"doko": bad, "shelby": good}, guards=[self._price_guard])
        self.assertTrue(result.ok)
        self.assertEqual(result.provider, "shelby")
        self.assertEqual(calls, {"doko": 2, "shelby": 1})

    def test_all_providers_fail_closed_without_leaking_candidate_number(self) -> None:
        def bad(_context, _feedback):
            return PieceOutput(text="السعر 8000", data={"price": 8000})

        with tempfile.TemporaryDirectory() as td:
            result = execute_with_guard_loop(self._root(td), context=self._context(), providers={"doko": bad, "shelby": bad}, guards=[self._price_guard])
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "fail_closed")
        self.assertEqual(len(result.attempts), 4)
        self.assertNotIn("8000", result.client_message)
        self.assertIsNone(result.output)

    def test_loads_chain_attempts_and_tier_limit_from_settings(self) -> None:
        settings = load_puzzle_settings(self.ROOT)
        self.assertEqual(settings["provider_chain"], ["doko", "shelby"])
        self.assertEqual(settings["max_attempts_per_provider"], 2)
        self.assertEqual(settings["max_tier_step_pct"], 25.0)


if __name__ == "__main__":
    unittest.main()
