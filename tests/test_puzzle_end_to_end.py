# -*- coding: utf-8 -*-
"""Sprint 5C-Micro: end-to-end integration tests for the puzzle pipeline (>= 7 real tests in TemporaryDirectory)."""

from __future__ import annotations

import json
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

# ── Shared pricing fixtures ──────────────────────────────────────────────────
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

_PRICING_QUOTE: dict = {
    "ok": True,
    "direction": "sell_to_merchant",
    "rate_per_1m": 800.0,
    "gross_amount": 400.0,
}


def _make_pipeline_sandbox(td: str, *, chain: list[str] | None = None) -> pathlib.Path:
    """Minimal but complete sandbox: settings.json + archive/knowledge copied from ROOT."""
    root = pathlib.Path(td)
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "state").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "config" / "settings.json", root / "config" / "settings.json")
    knowledge_dst = root / "archive" / "knowledge"
    knowledge_dst.mkdir(parents=True, exist_ok=True)
    knowledge_src = ROOT / "archive" / "knowledge"
    if knowledge_src.is_dir():
        for f in knowledge_src.iterdir():
            if f.is_file():
                shutil.copy2(f, knowledge_dst / f.name)
    if chain is not None:
        raw = json.loads((root / "config" / "settings.json").read_text(encoding="utf-8"))
        raw.setdefault("puzzle_kernel", {})["provider_chain"] = chain
        (root / "config" / "settings.json").write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    return root


class TestPuzzleEndToEnd(unittest.TestCase):

    # ── Test 1: pricing X10 jump → reject → self-correct on attempt 2 ────────
    def test_pricing_jump_guard_reject_and_repair(self) -> None:
        """Provider returns 8000 on attempt 1 (MAGNITUDE_X10_JUMP) → feedback → corrects to 800 on attempt 2 → accepted."""
        from engines.puzzle_pipeline import run_customer_reply_puzzle
        from engines.puzzle_contracts import PieceOutput
        from guards.pricing_jump_guard import MAGNITUDE_X10_JUMP

        attempt_counter = [0]

        def doko(ctx, feedback):
            attempt_counter[0] += 1
            if attempt_counter[0] == 1:
                # Intentionally wrong: 8000 instead of 800
                return PieceOutput(text="السعر 8000 جنيه للمليون", data={"price": 8000})
            # Attempt 2: corrected price + persona-compliant feminine reply
            return PieceOutput(
                text="\ufe36تمام \u2705 شريحتك 800 جنيه للمليون نورتني #سنيورة_شهد 👑",
                data={"price": 800},
            )

        with tempfile.TemporaryDirectory() as td:
            sb = _make_pipeline_sandbox(td)
            result = run_customer_reply_puzzle(
                sb,
                actor_id="e2e_cust_jump_01",
                message="عايز اشتري 500K كوينز PS5",
                pricing_cfg=_PRICING_CFG,
                pricing_quote=_PRICING_QUOTE,
                expected_rate=800.0,
                providers={
                    "doko": doko,
                    "shelby": lambda c, f: PieceOutput(text="shelby_fallback 800", data={"price": 800}),
                },
                intent="sell_coins",
                record=True,
            )
            db_path = sb / "state" / "context_brain.db"
            db_exists = db_path.is_file()
            db_row = None
            if db_exists:
                con = sqlite3.connect(str(db_path))
                db_row = con.execute(
                    "SELECT interactions FROM actor_state WHERE actor_id='e2e_cust_jump_01'"
                ).fetchone()
                con.close()

        self.assertTrue(result.ok, f"Expected ok=True; got status={result.status!r}")
        self.assertEqual(result.provider, "doko", "Should be accepted on doko's 2nd attempt")
        all_codes = [v.violation_code for log in result.attempts for v in (log.violations or [])]
        self.assertIn(MAGNITUDE_X10_JUMP, all_codes, "X10 jump must appear in attempt log")
        self.assertTrue(db_exists, "context_brain.db should be created on record=True")
        self.assertIsNotNone(db_row, "actor_state row must exist for e2e_cust_jump_01")
        self.assertGreaterEqual(db_row[0], 1)

    # ── Test 2: persona violation → escalate to shelby ────────────────────────
    def test_persona_violation_escalates_to_second_provider(self) -> None:
        """doko always returns 'زيزو' (PERSONA_VIOLATION x max_attempts) → escalates to shelby → ok=True."""
        from engines.puzzle_pipeline import run_customer_reply_puzzle, PERSONA_VIOLATION_CODE
        from engines.puzzle_contracts import PieceOutput

        with tempfile.TemporaryDirectory() as td:
            sb = _make_pipeline_sandbox(td)
            result = run_customer_reply_puzzle(
                sb,
                actor_id="e2e_cust_persona_02",
                message="السعر كام",
                pricing_cfg=_PRICING_CFG,
                pricing_quote=_PRICING_QUOTE,
                expected_rate=800.0,
                providers={
                    "doko": lambda c, f: PieceOutput(
                        text="أهلاً بيك في متجر زيزو! السعر 800 جنيه.",
                        data={"price": 800},
                    ),
                    "shelby": lambda c, f: PieceOutput(
                        text="\ufe36تمام \u2705 السعر 800 جنيه للمليون نورتني #سنيورة_شهد 👑",
                        data={"price": 800},
                    ),
                },
                intent="price_inquiry",
                record=False,
            )

        self.assertTrue(result.ok, f"Expected shelby to rescue; got status={result.status!r}")
        self.assertEqual(result.provider, "shelby")
        doko_logs = [log for log in result.attempts if log.provider == "doko"]
        self.assertGreater(len(doko_logs), 0, "doko must have been attempted")
        for log in doko_logs:
            codes = [v.violation_code for v in (log.violations or [])]
            self.assertIn(PERSONA_VIOLATION_CODE, codes,
                          f"doko log missing PERSONA_VIOLATION; got: {codes}")

    # ── Test 3: fail_closed when all providers always violate persona ──────────
    def test_fail_closed_when_all_providers_violate_persona(self) -> None:
        """Every provider on every attempt breaks persona → result.ok=False, status='fail_closed'."""
        from engines.puzzle_pipeline import run_customer_reply_puzzle
        from engines.puzzle_contracts import PieceOutput

        with tempfile.TemporaryDirectory() as td:
            sb = _make_pipeline_sandbox(td)
            result = run_customer_reply_puzzle(
                sb,
                actor_id="e2e_cust_failclosed_03",
                message="السعر كام",
                pricing_cfg=_PRICING_CFG,
                pricing_quote=_PRICING_QUOTE,
                expected_rate=800.0,
                providers={
                    "doko": lambda c, f: PieceOutput(
                        text="أنا زيزو البوت السعر 800.", data={"price": 800}
                    ),
                    "shelby": lambda c, f: PieceOutput(
                        text="بصفتي ذكاء اصطناعي، السعر 800 جنيه.", data={"price": 800}
                    ),
                },
                intent="price_inquiry",
                record=False,
            )

        self.assertFalse(result.ok, "All providers fail persona → result.ok must be False")
        self.assertEqual(result.status, "fail_closed")

    # ── Test 4: customer context_card is isolated from owner data ─────────────
    def test_customer_context_card_isolated_from_owner_data(self) -> None:
        """build_context_card for role='customer' must not expose owner-sensitive data."""
        from engines.context_intent_brain import build_context_card

        with tempfile.TemporaryDirectory() as td:
            sb = _make_pipeline_sandbox(td)
            card = build_context_card(
                sb,
                actor_id="e2e_isolation_cust_04",
                role="customer",
                message="عايز اشتري كوينز",
            )

        self.assertEqual(card.get("role"), "customer")
        blob = repr(card).lower()
        for forbidden_term in ("pricing_live", "api_key", "sk-", "owner_session"):
            self.assertNotIn(forbidden_term, blob,
                             f"Customer context_card leaked owner-sensitive term: {forbidden_term!r}")

    # ── Test 5: resolve_owner_context_puzzle record=True → DB row written ──────
    def test_resolve_owner_context_puzzle_record_true_writes_db(self) -> None:
        """record=True must persist the interaction in state/context_brain.db."""
        from engines.puzzle_pipeline import resolve_owner_context_puzzle

        with tempfile.TemporaryDirectory() as td:
            sb = _make_pipeline_sandbox(td)
            res = resolve_owner_context_puzzle(
                sb,
                actor_id="e2e_owner_rectrue_05",
                role="owner",
                message="1 2 3",
                record=True,
            )
            db_path = sb / "state" / "context_brain.db"
            self.assertTrue(res.get("ok"), f"resolve_owner_context_puzzle failed: {res}")
            self.assertTrue(db_path.is_file(), "state/context_brain.db must be created on record=True")
            con = sqlite3.connect(str(db_path))
            row = con.execute(
                "SELECT interactions FROM actor_state WHERE actor_id='e2e_owner_rectrue_05'"
            ).fetchone()
            con.close()

        self.assertIsNotNone(row, "actor_state must have a row for the recorded actor")
        self.assertGreaterEqual(row[0], 1)

    # ── Test 6: resolve_owner_context_puzzle record=False → no DB write ────────
    def test_resolve_owner_context_puzzle_record_false_no_db_write(self) -> None:
        """record=False must NOT write any row to state/context_brain.db."""
        from engines.puzzle_pipeline import resolve_owner_context_puzzle

        with tempfile.TemporaryDirectory() as td:
            sb = _make_pipeline_sandbox(td)
            res = resolve_owner_context_puzzle(
                sb,
                actor_id="e2e_owner_recfalse_06",
                role="owner",
                message="1 2 3",
                record=False,
            )
            db_path = sb / "state" / "context_brain.db"
            if db_path.is_file():
                con = sqlite3.connect(str(db_path))
                row = con.execute(
                    "SELECT interactions FROM actor_state WHERE actor_id='e2e_owner_recfalse_06'"
                ).fetchone()
                con.close()
                self.assertIsNone(row, "No actor_state row must be written when record=False")

        self.assertTrue(res.get("ok"), f"resolve_owner_context_puzzle failed: {res}")

    # ── Test 7: provider_chain=['shelby'] → doko never called ────────────────
    def test_provider_chain_shelby_only_in_settings(self) -> None:
        """provider_chain=['shelby'] in settings restricts kernel to shelby only; doko is never invoked."""
        from engines.puzzle_kernel import execute_with_guard_loop
        from engines.puzzle_contracts import PieceInput, PieceOutput, PuzzleContext

        called: list[str] = []

        def _prov(name: str):
            def _fn(ctx, fb):
                called.append(name)
                return PieceOutput(text=f"{name}_reply 800", data={"price": 800})
            return _fn

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / "config").mkdir()
            (root / "config" / "settings.json").write_text(
                json.dumps({
                    "puzzle_kernel": {
                        "provider_chain": ["shelby"],
                        "max_attempts_per_provider": 2,
                        "max_tier_step_pct": 25.0,
                        "fail_closed_fallback_ar": "رد آمن بلا أرقام",
                    }
                }, ensure_ascii=False),
                encoding="utf-8",
            )
            ctx = PuzzleContext(
                request_id="chain-shelby-only-07",
                piece_input=PieceInput(
                    piece_id="customer_reply",
                    payload={"message": "كمية الكوينز كام"},
                ),
            )
            result = execute_with_guard_loop(
                root,
                context=ctx,
                providers={"doko": _prov("doko"), "shelby": _prov("shelby")},
                guards=[],
            )

        self.assertTrue(result.ok)
        self.assertNotIn("doko", called,
                         "doko must NOT be called when provider_chain=['shelby']")
        self.assertIn("shelby", called)

    # ── Test 8: CLI context-card without --record → intent=followup_123 ───────
    def test_cli_context_card_no_record_returns_followup_123(self) -> None:
        """cli.py context-card --actor-id zizo --role owner --message '1 2 3' (no --record) → intent=followup_123."""
        proc = subprocess.run(
            [
                sys.executable, "-X", "utf8",
                str(ROOT / "cli.py"),
                "context-card",
                "--actor-id", "zizo",
                "--role", "owner",
                "--message", "1 2 3",
            ],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(
            proc.returncode, 0,
            f"CLI exited {proc.returncode}:\n{proc.stderr[:400]}",
        )
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            self.fail(f"CLI stdout is not valid JSON: {exc}\nstdout={proc.stdout[:300]}")
        self.assertEqual(
            data.get("intent"), "followup_123",
            f"Expected intent='followup_123', got {data.get('intent')!r}. Full output: {data}",
        )

    # ── Test 9: run_all_evals → ok + pricing_jump_and_isolation_ok both True ──
    def test_run_all_evals_ok_and_pricing_jump_isolation(self) -> None:
        """run_all_evals(ROOT) must return ok=True and pricing_jump_and_isolation_ok=True."""
        from evals.run_evals import run_all_evals
        result = run_all_evals(ROOT)
        self.assertTrue(
            result.get("ok"),
            f"run_all_evals returned ok=False. Full result: {result}",
        )
        self.assertTrue(
            result.get("pricing_jump_and_isolation_ok"),
            f"pricing_jump_and_isolation_ok is False. Full result: {result}",
        )


if __name__ == "__main__":
    unittest.main()
