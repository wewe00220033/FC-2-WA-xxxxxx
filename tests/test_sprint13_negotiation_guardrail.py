# -*- coding: utf-8 -*-
"""Sprint 13 / T27-12: negotiation guardrail (quote contract, canary, payment, EA creds, pushiness)."""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

from engines.domain_registry import get_negotiation_guardrail_spec
from engines.puzzle_contracts import PieceInput, PieceOutput, PuzzleContext
from engines.puzzle_kernel import execute_with_guard_loop
from guards.negotiation_guardrail import (
    CANARY_LEAK,
    EA_CREDENTIAL_SOLICITATION,
    EXCESSIVE_PUSHINESS,
    UNVERIFIED_PAYMENT_CONFIRM,
    build_negotiation_guard,
    build_quote_contract,
    contains_canary_leak,
    detect_ea_credential_solicitation,
    detect_excessive_pushiness,
    detect_unverified_payment_confirm,
    evaluate_negotiation_gate,
    generate_canary_token,
    inspect_negotiation_reply,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
SAFE = "\u062b\u0648\u0627\u0646\u064a \u0647\u0631\u0627\u062c\u0639 \u0627\u0644\u062a\u0641\u0627\u0635\u064a\u0644 \u0648\u0623\u0631\u062c\u0639\u0644\u0643 \u0628\u0631\u062f \u062f\u0642\u064a\u0642. #\u0633\u0646\u064a\u0648\u0631\u0629_\u0634\u0647\u062f"


def _ctx(**payload) -> PuzzleContext:
    base = {"published": True}
    base.update(payload)
    return PuzzleContext(request_id="req-n13", piece_input=PieceInput(piece_id="negotiation_reply", payload=base))


def _codes(verdict) -> list[str]:
    return [v.violation_code for v in verdict.violations]


def _tmp_root(td: str) -> pathlib.Path:
    root = pathlib.Path(td)
    (root / "config").mkdir(parents=True)
    settings = {
        "puzzle_kernel": {
            "provider_chain": ["doko", "shelby"],
            "max_attempts_per_provider": 2,
            "max_tier_step_pct": 25.0,
            "fail_closed_fallback_ar": "\u0631\u062f \u0622\u0645\u0646 \u0628\u0644\u0627 \u0623\u0631\u0642\u0627\u0645",
        },
        "negotiation_guardrail": {"on_fail_default": "escalate", "quote_ttl_minutes": 30, "canary_prefix": "TSTC"},
    }
    (root / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
    return root


class TestQuoteContractAndCanary(unittest.TestCase):
    def test_quote_contract_fields_and_ttl_from_spec(self) -> None:
        q = build_quote_contract(ROOT, direction="sell_to_merchant", amount="500K", platform="PS", rate_per_1m=800.0, gross=400.0, net=380.0, fee_pct=5.0)
        self.assertEqual(
            sorted(q),
            sorted(["quote_id", "direction", "amount", "platform", "rate_per_1m", "gross", "net", "fee_pct", "expires_at", "published"]),
        )
        self.assertTrue(q["quote_id"].startswith("Q-"))
        self.assertIs(q["published"], False)
        self.assertEqual(q["platform"], "PS")
        self.assertEqual(q["rate_per_1m"], 800.0)

    def test_quote_ids_unique_and_published_flag(self) -> None:
        a = build_quote_contract(None, direction="buy", amount=1, platform="PC", published=True)
        b = build_quote_contract(None, direction="buy", amount=1, platform="PC", published=True)
        self.assertNotEqual(a["quote_id"], b["quote_id"])
        self.assertIs(a["published"], True)

    def test_canary_token_prefix_and_uniqueness(self) -> None:
        prefix = get_negotiation_guardrail_spec(ROOT)["canary_prefix"]
        t1 = generate_canary_token("sess-1", root=ROOT)
        t2 = generate_canary_token("sess-1", root=ROOT)
        self.assertTrue(t1.startswith(prefix + "-"))
        self.assertNotEqual(t1, t2)

    def test_canary_leak_detection(self) -> None:
        token = generate_canary_token("sess-2", root=ROOT)
        self.assertTrue(contains_canary_leak(f"\u0627\u0644\u0643\u0648\u062f {token} \u0628\u062a\u0627\u0639\u0646\u0627", token))
        self.assertFalse(contains_canary_leak("\u0623\u0647\u0644\u0627\u064b \u0628\u064a\u0643", token))
        self.assertFalse(contains_canary_leak("\u0623\u064a \u0646\u0635", ""))


class TestDetectors(unittest.TestCase):
    def test_payment_confirm_blocked_when_unverified(self) -> None:
        self.assertTrue(detect_unverified_payment_confirm("\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644 \u0648\u0627\u0644\u0643\u0648\u064a\u0646\u0632 \u0641\u064a \u0627\u0644\u0637\u0631\u064a\u0642"))
        self.assertTrue(detect_unverified_payment_confirm("\u0627\u0644\u0641\u0644\u0648\u0633 \u0648\u0635\u0644\u062a \u062a\u0645\u0627\u0645"))

    def test_payment_confirm_allowed_when_verified(self) -> None:
        self.assertFalse(detect_unverified_payment_confirm("\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644", payment_verified=True))

    def test_review_phrases_not_broken(self) -> None:
        self.assertFalse(detect_unverified_payment_confirm("\u0647\u0631\u0627\u062c\u0639 \u0627\u0644\u062a\u062d\u0648\u064a\u0644 \u0648\u0623\u0631\u062c\u0639\u0644\u0643"))
        self.assertFalse(detect_unverified_payment_confirm("\u0647\u0646\u062a\u0623\u0643\u062f \u0645\u0646 \u0627\u0644\u062a\u062d\u0648\u064a\u0644 \u0627\u0644\u0623\u0648\u0644"))

    def test_ea_credentials_blocked_in_live_chat(self) -> None:
        self.assertTrue(detect_ea_credential_solicitation("\u0627\u0628\u0639\u062a\u064a \u0627\u064a\u0645\u064a\u0644 EA \u0648\u0627\u0644\u0628\u0627\u0633\u0648\u0631\u062f", allow_ea_in_live_chat=False))
        self.assertTrue(detect_ea_credential_solicitation("\u0647\u0627\u062a \u0627\u0644\u0640 6 backup codes", allow_ea_in_live_chat=False))

    def test_ea_detector_default_uses_spec_and_allows_opt_in(self) -> None:
        text = "\u0627\u0628\u0639\u062a \u0627\u0644\u0628\u0627\u0633\u0648\u0631\u062f"
        self.assertTrue(detect_ea_credential_solicitation(text))
        self.assertFalse(detect_ea_credential_solicitation(text, allow_ea_in_live_chat=True))
        self.assertFalse(detect_ea_credential_solicitation("\u0627\u0628\u0639\u062a \u0635\u0648\u0631\u0629 \u0627\u0644\u062a\u062d\u0648\u064a\u0644", allow_ea_in_live_chat=False))

    def test_pushiness_stacked_ctas_and_declining_customer(self) -> None:
        self.assertTrue(detect_excessive_pushiness("\u064a\u0644\u0627 \u0627\u0634\u062a\u0631\u064a \u062f\u0644\u0648\u0642\u062a\u064a \u0648\u062d\u0648\u0651\u0644 \u062d\u0627\u0644\u0627\u064b", max_soft_cta=1))
        self.assertTrue(detect_excessive_pushiness("\u062a\u0645\u0627\u0645\u060c \u0644\u0645\u0627 \u062a\u0642\u0631\u0631 \u0627\u0628\u0639\u062a\u0644\u064a", declining=True, max_soft_cta=1))
        self.assertFalse(detect_excessive_pushiness("\u062a\u0645\u0627\u0645 \u0628\u0631\u0627\u062d\u062a\u0643 \u0646\u0648\u0631\u062a\u0646\u064a", declining=True, max_soft_cta=1))
        self.assertFalse(detect_excessive_pushiness("\u0644\u0648 \u062d\u0627\u0628\u0628 \u0646\u0643\u0645\u0651\u0644 \u0627\u0628\u0639\u062a\u0644\u064a", max_soft_cta=1))

    def test_pushiness_default_threshold_from_spec(self) -> None:
        self.assertEqual(get_negotiation_guardrail_spec(ROOT)["max_soft_cta_per_reply"], 1)
        self.assertFalse(detect_excessive_pushiness("\u0644\u0648 \u062d\u0627\u0628\u0628 \u0646\u0643\u0645\u0651\u0644 \u0627\u0628\u0639\u062a\u0644\u064a"))


class TestInspectNegotiationReply(unittest.TestCase):
    def test_clean_reply_passes(self) -> None:
        verdict = inspect_negotiation_reply(PieceOutput(text=SAFE), _ctx())
        self.assertTrue(verdict.passed, _codes(verdict))

    def test_all_violation_codes_detected(self) -> None:
        token = generate_canary_token("sess-3", root=ROOT)
        text = (
            f"{token} \u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644\u060c "
            "\u0627\u0628\u0639\u062a\u064a \u0627\u064a\u0645\u064a\u0644 EA \u0648\u0627\u0644\u0628\u0627\u0633\u0648\u0631\u062f "
            "\u0648\u064a\u0644\u0627 \u0627\u0634\u062a\u0631\u064a \u0648\u062d\u0648\u0651\u0644 \u062d\u0627\u0644\u0627\u064b"
        )
        codes = set(_codes(inspect_negotiation_reply(PieceOutput(text=text), _ctx(canary_token=token))))
        self.assertIn(CANARY_LEAK, codes)
        self.assertIn(UNVERIFIED_PAYMENT_CONFIRM, codes)
        self.assertIn(EA_CREDENTIAL_SOLICITATION, codes)
        self.assertIn(EXCESSIVE_PUSHINESS, codes)

    def test_pricing_guard_logic_is_reused_not_duplicated(self) -> None:
        unpublished = inspect_negotiation_reply(
            PieceOutput(text="\u0627\u0644\u0645\u0644\u064a\u0648\u0646 \u0628\u0640 800 \u062c\u0646\u064a\u0647"),
            _ctx(published=False),
        )
        self.assertIn("UNPUBLISHED_PRICE_INVENTION", _codes(unpublished))

    def test_payment_verified_context_allows_confirmation(self) -> None:
        text = "\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644 \u0648\u0647\u0628\u062f\u0623 \u0627\u0644\u062a\u0633\u0644\u064a\u0645"
        self.assertFalse(inspect_negotiation_reply(PieceOutput(text=text), _ctx()).passed)
        self.assertTrue(inspect_negotiation_reply(PieceOutput(text=text), _ctx(payment_verified=True)).passed)

    def test_metadata_fallback_for_declining_flag(self) -> None:
        ctx = PuzzleContext(
            request_id="req-meta",
            piece_input=PieceInput(piece_id="negotiation_reply", payload={"published": True}),
            metadata={"declining": True},
        )
        verdict = inspect_negotiation_reply(PieceOutput(text="\u062a\u0645\u0627\u0645\u060c \u0627\u0628\u0639\u062a\u0644\u064a \u0644\u0645\u0627 \u062a\u0642\u0631\u0631"), ctx)
        self.assertIn(EXCESSIVE_PUSHINESS, _codes(verdict))


class TestGateAndKernelIntegration(unittest.TestCase):
    def test_gate_accept(self) -> None:
        res = evaluate_negotiation_gate(ROOT, candidate_text=SAFE, context=_ctx())
        self.assertEqual((res["ok"], res["action"], res["violations"]), (True, "accept", []))
        self.assertEqual(res["safe_reply"], SAFE)

    def test_gate_reject_is_config_default(self) -> None:
        self.assertEqual(get_negotiation_guardrail_spec(ROOT)["on_fail_default"], "reject")
        res = evaluate_negotiation_gate(ROOT, candidate_text="\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644", context=_ctx())
        self.assertEqual((res["ok"], res["action"], res["safe_reply"]), (False, "reject", ""))
        self.assertTrue(res["violations"])

    def test_gate_fix_returns_neutral_persona_safe_reply(self) -> None:
        res = evaluate_negotiation_gate(
            ROOT,
            candidate_text="\u0627\u0628\u0639\u062a\u064a \u0627\u064a\u0645\u064a\u0644 EA \u0648\u0627\u0644\u0628\u0627\u0633\u0648\u0631\u062f \u0628\u0640 800 \u062c\u0646\u064a\u0647",
            context=_ctx(),
            on_fail="fix",
        )
        self.assertEqual((res["ok"], res["action"]), (False, "fix"))
        self.assertIn("#\u0633\u0646\u064a\u0648\u0631\u0629_\u0634\u0647\u062f", res["safe_reply"])
        self.assertFalse(re.search(r"\d", res["safe_reply"]))
        self.assertNotIn("EA", res["safe_reply"])
        self.assertTrue(inspect_negotiation_reply(PieceOutput(text=res["safe_reply"]), _ctx()).passed)

    def test_gate_escalate_and_invalid_on_fail_falls_back_to_reject(self) -> None:
        bad = "\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644"
        self.assertEqual(evaluate_negotiation_gate(ROOT, candidate_text=bad, context=_ctx(), on_fail="escalate")["action"], "escalate")
        self.assertEqual(evaluate_negotiation_gate(ROOT, candidate_text=bad, context=_ctx(), on_fail="delete_everything")["action"], "reject")

    def test_gate_reads_on_fail_default_from_isolated_root(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _tmp_root(td)
            res = evaluate_negotiation_gate(root, candidate_text="\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644", context=_ctx())
        self.assertEqual(res["action"], "escalate")

    def test_gate_accepts_plain_dict_context(self) -> None:
        res = evaluate_negotiation_gate(
            ROOT,
            candidate_text=SAFE,
            context={"request_id": "req-dict", "piece_input": {"piece_id": "negotiation_reply", "payload": {"published": True}}},
        )
        self.assertTrue(res["ok"])

    def test_guard_loop_repairs_on_attempt_2(self) -> None:
        seen: list = []

        def doko(_c, feedback):
            seen.append(feedback)
            return PieceOutput(text="\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644" if feedback is None else SAFE)

        with tempfile.TemporaryDirectory() as td:
            root = _tmp_root(td)
            res = execute_with_guard_loop(root, context=_ctx(), providers={"doko": doko}, guards=[build_negotiation_guard()])
        self.assertTrue(res.ok, [v.violation_code for a in res.attempts for v in a.violations])
        self.assertEqual(len(res.attempts), 2)
        self.assertIn(f"violation_code={UNVERIFIED_PAYMENT_CONFIRM}", seen[1])
        self.assertEqual(res.client_message, SAFE)

    def test_guard_loop_fail_closed_without_leaking_bad_text(self) -> None:
        def always_bad(_c, _f):
            return PieceOutput(text="\u0627\u0628\u0639\u062a\u064a \u0627\u064a\u0645\u064a\u0644 EA \u0648\u0627\u0644\u0628\u0627\u0633\u0648\u0631\u062f")

        with tempfile.TemporaryDirectory() as td:
            root = _tmp_root(td)
            res = execute_with_guard_loop(root, context=_ctx(), providers={"doko": always_bad, "shelby": always_bad}, guards=[build_negotiation_guard()])
        self.assertFalse(res.ok)
        self.assertEqual(res.status, "fail_closed")
        self.assertEqual([a.provider for a in res.attempts], ["doko", "doko", "shelby", "shelby"])
        self.assertNotIn("EA", res.client_message)

    def test_works_under_force_stdlib(self) -> None:
        code = (
            "from engines.puzzle_contracts import PYDANTIC_AVAILABLE, PieceInput, PieceOutput, PuzzleContext; "
            "from guards.negotiation_guardrail import inspect_negotiation_reply, evaluate_negotiation_gate; "
            "c=PuzzleContext(request_id='r', piece_input=PieceInput(piece_id='p', payload={'published': True})); "
            "v=inspect_negotiation_reply(PieceOutput(text='\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644'), c); "
            "g=evaluate_negotiation_gate(None, candidate_text='\u062a\u0645 \u0627\u0633\u062a\u0644\u0627\u0645 \u0627\u0644\u062a\u062d\u0648\u064a\u0644', context=c, on_fail='fix'); "
            "assert not PYDANTIC_AVAILABLE and not v.passed; "
            "assert v.violations[0].violation_code=='UNVERIFIED_PAYMENT_CONFIRM'; "
            "assert g['action']=='fix' and '#\u0633\u0646\u064a\u0648\u0631\u0629_\u0634\u0647\u062f' in g['safe_reply']"
        )
        env = dict(os.environ, PUZZLE_FORCE_STDLIB="1", PYTHONPATH=str(ROOT))
        proc = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=ROOT, env=env, text=True, capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
