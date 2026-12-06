# -*- coding: utf-8 -*-
"""Puzzle integration interface: owner context resolution + guarded customer reply pipeline."""

from __future__ import annotations

import pathlib
import uuid
from collections.abc import Callable
from typing import Any

from engines.context_intent_brain import ContextIntentPuzzlePlugin, build_context_card, record_context_interaction
from engines.puzzle_contracts import GuardVerdict, GuardViolation, PieceInput, PieceOutput, PuzzleContext, PuzzleResult
from engines.puzzle_kernel import PuzzleKernel, execute_with_guard_loop
from engines.store import load_settings
from guards.persona_guard import build_polite_off_scope_reply, classify_out_of_scope_request, detect_customer_tone, evaluate_reply_persona
from guards.pricing_jump_guard import build_pricing_guard

CUSTOMER_REPLY_PIECE_ID = "customer_reply"
PERSONA_VIOLATION_CODE = "PERSONA_VIOLATION"


def resolve_owner_context_puzzle(
    root: str | pathlib.Path,
    *,
    actor_id: str,
    role: str = "owner",
    message: str = "",
    record: bool = True,
) -> dict[str, Any]:
    """Run ContextIntentPuzzlePlugin inside a PuzzleKernel and return the resolved intent + context card."""
    root_path = pathlib.Path(root).resolve()
    kernel = PuzzleKernel()
    kernel.register(ContextIntentPuzzlePlugin(root_path))
    state: dict[str, Any] = {"actor_id": actor_id, "role": role, "message": message}
    kernel.execute(state)
    card = state["context_card"]
    intent = str(state["intent"])
    if record:
        record_context_interaction(root_path, actor_id=actor_id, role=str(card["role"]), intent=intent, note=message)
    return {"ok": True, "intent": intent, "context_card": card}


def _persona_puzzle_guard(settings: dict[str, Any], eff_intent: str) -> Callable[[PieceOutput, PuzzleContext], GuardVerdict]:
    """Return a guard callable enforcing the owner persona on every provider candidate."""

    def _guard(output: PieceOutput, context: PuzzleContext) -> GuardVerdict:
        verdict = evaluate_reply_persona(output.text, settings=settings, intent=eff_intent)
        if verdict.get("compliant"):
            return GuardVerdict(passed=True)
        hint = f"اكتبي الرد بهوية {verdict.get('owner_name') or 'سنيورة شهد'} بصيغة المؤنث وبدون أي ادعاء آلي أو وسوم تقنية"
        items = verdict.get("violations") or [{"code": "NON_COMPLIANT", "detail": "persona score below threshold"}]
        return GuardVerdict(
            passed=False,
            violations=[
                GuardViolation(
                    violation_code=PERSONA_VIOLATION_CODE,
                    expected_hint=hint,
                    bad_value=str(item.get("code") or ""),
                    message=str(item.get("detail") or ""),
                )
                for item in items
            ],
        )

    return _guard


def run_customer_reply_puzzle(
    root: str | pathlib.Path,
    *,
    actor_id: str,
    message: str,
    pricing_cfg: dict[str, Any] | None,
    pricing_quote: dict[str, Any] | None = None,
    expected_rate: float | None = None,
    providers: dict[str, Callable[[PuzzleContext, str | None], PieceOutput | dict[str, Any]]],
    intent: str = "",
    record: bool = True,
    allow_offline_fallback: bool | None = None,
    cust_profile: dict[str, Any] | None = None,
) -> PuzzleResult:
    """Build an isolated customer context card, run providers through pricing + persona guards, record on success."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    context_card = build_context_card(root_path, actor_id=actor_id, role="customer", message=message)
    eff_intent = str(intent or context_card["intent"])
    if classify_out_of_scope_request(message, settings=settings)["out_of_scope"]:
        off_reply = build_polite_off_scope_reply(tone=detect_customer_tone(message), settings=settings)
        if not evaluate_reply_persona(off_reply, settings=settings, intent=eff_intent).get("compliant"):
            return PuzzleResult(ok=False, status="fail_closed", client_message="تعذر تجهيز رد آمن.")
        return PuzzleResult(ok=True, status="accepted", provider="off_scope_safety_guard", output=PieceOutput(text=off_reply), client_message=off_reply)
    context = PuzzleContext(
        request_id=f"{CUSTOMER_REPLY_PIECE_ID}:{actor_id}:{uuid.uuid4().hex[:12]}",
        piece_input=PieceInput(
            piece_id=CUSTOMER_REPLY_PIECE_ID,
            payload={
                "message": message,
                "pricing_cfg": pricing_cfg,
                "pricing_quote": pricing_quote,
                "expected_rate": expected_rate,
                "intent": eff_intent,
                "context_card": context_card,
            },
        ),
    )
    result = execute_with_guard_loop(
        root_path,
        context=context,
        providers=providers,
        guards=[build_pricing_guard(str(root_path)), _persona_puzzle_guard(settings, eff_intent)],
    )
    use_offline_fallback = (
        allow_offline_fallback is True
        or (allow_offline_fallback is None and not providers)
    )
    if not result.ok and use_offline_fallback:
        from telegram_bot.simulator import build_offline_deterministic_reply

        base_reply = ""
        if pricing_quote and pricing_cfg and pricing_cfg.get("published"):
            rate = pricing_quote.get("rate_per_1m")
            label = str(pricing_quote.get("label") or "السعر المعتمد")
            if rate is not None:
                base_reply = f"﮼تمام ✅ {label}: {float(rate):g} جنيه للمليون، نورتني #سنيورة_شهد 👑"
        offline_txt = build_offline_deterministic_reply(
            user_text=message,
            cust_profile=cust_profile,
            preferred_tone=detect_customer_tone(message),
            base_reply=base_reply,
        )
        fallback_provider = lambda _c, _fb: PieceOutput(text=offline_txt)
        fallback_bindings = {
            name: fallback_provider
            for name in (settings.get("puzzle_kernel", {}).get("provider_chain") or ["offline_deterministic_fallback"])
        }
        result = execute_with_guard_loop(
            root_path,
            context=context,
            providers=fallback_bindings,
            guards=[build_pricing_guard(str(root_path)), _persona_puzzle_guard(settings, eff_intent)],
        )
        if result.ok:
            result.provider = "offline_deterministic_fallback"
    if result.ok and record:
        record_context_interaction(root_path, actor_id=actor_id, role="customer", intent=eff_intent, note=result.provider)
    return result
