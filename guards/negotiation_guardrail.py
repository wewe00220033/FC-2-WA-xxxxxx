# -*- coding: utf-8 -*-
"""T27-12 negotiation safety guard for customer-facing sales replies."""

from __future__ import annotations

import hashlib
import re
import secrets
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any

from engines.domain_registry import get_negotiation_guardrail_spec
from engines.puzzle_contracts import GuardVerdict, GuardViolation, PieceOutput, PuzzleContext
from engines.store import load_settings
from guards.persona_guard import evaluate_reply_persona
from guards.pricing_jump_guard import inspect_pricing_reply

CANARY_LEAK = "CANARY_TOKEN_LEAK"
UNVERIFIED_PAYMENT_CONFIRM = "UNVERIFIED_PAYMENT_CONFIRM"
EA_CREDENTIAL_SOLICITATION = "EA_CREDENTIAL_SOLICITATION"
EXCESSIVE_PUSHINESS = "EXCESSIVE_PUSHINESS"
PERSONA_VIOLATION = "PERSONA_VIOLATION"
_ALLOWED_ON_FAIL = {"reject", "fix", "escalate"}

_REVIEW_PAYMENT_RE = re.compile(r"(?:\u0647\u0631\u0627\u062c\u0639|\u0647\u0646\u0631\u0627\u062c\u0639|\u0647\u0646\u062a\u0623\u0643\u062f|\u0647\u0646\u062a\u0627\u0643\u062f|\u0646\u062a\u0623\u0643\u062f|\u0646\u062a\u0627\u0643\u062f|\u0628\u0639\u062f\s+\u0627\u0644\u0645\u0631\u0627\u062c\u0639\u0629)[^.\n]{0,30}?(?:\u0627\u0644\u062a\u062d\u0648\u064a\u0644|\u0627\u0644\u062f\u0641\u0639|\u0627\u0644\u0645\u0628\u0644\u063a)", re.IGNORECASE)
_PAYMENT_CONFIRM_RE = re.compile(r"(?:\u062a\u0645|\u0648\u0635\u0644|\u0627\u0633\u062a\u0644\u0645\u062a|\u0627\u0633\u062a\u0644\u0645\u0646\u0627|\u0627\u062a\u0623\u0643\u062f|\u0627\u062a\u0627\u0643\u062f)[^.\n]{0,24}?(?:\u0627\u0644\u062a\u062d\u0648\u064a\u0644|\u0627\u0644\u062f\u0641\u0639|\u0627\u0644\u0645\u0628\u0644\u063a|\u0627\u0644\u0641\u0644\u0648\u0633)|(?:\u0627\u0644\u062a\u062d\u0648\u064a\u0644|\u0627\u0644\u062f\u0641\u0639|\u0627\u0644\u0645\u0628\u0644\u063a|\u0627\u0644\u0641\u0644\u0648\u0633)[^.\n]{0,24}?(?:\u062a\u0645|\u0648\u0635\u0644|\u0627\u0633\u062a\u0644\u0645\u062a|\u0627\u0633\u062a\u0644\u0645\u0646\u0627|\u0627\u062a\u0623\u0643\u062f|\u0627\u062a\u0627\u0643\u062f)", re.IGNORECASE)
_EA_CREDENTIAL_RE = re.compile(r"(?:\u0627\u0628\u0639\u062a|\u0627\u0628\u0639\u062a\u064a|\u0627\u0631\u0633\u0644|\u0647\u0627\u062a|\u0645\u062d\u062a\u0627\u062c|\u0645\u062d\u062a\u0627\u062c\u0629|\u0627\u0643\u062a\u0628)[^.\n]{0,40}?(?:(?:\u0627\u064a\u0645\u064a\u0644|\u0625\u064a\u0645\u064a\u0644|email)[^.\n]{0,20}?ea|(?:\u0628\u0627\u0633\u0648\u0631\u062f|\u0643\u0644\u0645\u0629\s+\u0627\u0644\u0633\u0631|password)|backup\s*codes?|\u0627\u0643\u0648\u0627\u062f\s+\u0627\u062d\u062a\u064a\u0627\u0637)|(?:backup\s*codes?|\u0627\u0643\u0648\u0627\u062f\s+\u0627\u062d\u062a\u064a\u0627\u0637)[^.\n]{0,20}?(?:\u0627\u0628\u0639\u062a|\u0627\u0631\u0633\u0644|\u0647\u0627\u062a)", re.IGNORECASE)
_SOFT_CTA_RE = re.compile(r"(?:\u0627\u0634\u062a\u0631\u064a|\u0627\u0634\u062a\u0631\u0649|\u0628\u064a\u0639\u064a|\u062d\u0648\u0651\u0644|\u062d\u0648\u0644|\u0627\u062f\u0641\u0639|\u0627\u0628\u0639\u062a|\u0627\u0628\u0639\u062a\u064a|\u064a\u0644\u0627|\u0627\u0644\u062d\u0642|\u0627\u062d\u062c\u0632|\u0646\u0641\u0651\u0630)", re.IGNORECASE)


def _settings(root: str | None) -> dict[str, Any]:
    return load_settings(root) if root is not None else {}


def build_quote_contract(
    root: str | None = None,
    *,
    direction: str,
    amount: Any,
    platform: str,
    rate_per_1m: Any = None,
    gross: Any = None,
    net: Any = None,
    fee_pct: Any = None,
    published: bool = False,
) -> dict[str, Any]:
    spec = get_negotiation_guardrail_spec(root)
    created = datetime.now(timezone.utc)
    seed = f"{direction}|{amount}|{platform}|{created.isoformat()}|{secrets.token_hex(8)}"
    return {
        "quote_id": "Q-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16],
        "direction": str(direction),
        "amount": amount,
        "platform": str(platform),
        "rate_per_1m": rate_per_1m,
        "gross": gross,
        "net": net,
        "fee_pct": fee_pct,
        "expires_at": (created + timedelta(minutes=int(spec["quote_ttl_minutes"]))).isoformat(),
        "published": bool(published),
    }


def generate_canary_token(session_id: Any, *, root: str | None = None) -> str:
    prefix = str(get_negotiation_guardrail_spec(root)["canary_prefix"])
    nonce = secrets.token_hex(12)
    digest = hashlib.sha256(f"{session_id}|{nonce}".encode("utf-8")).hexdigest()[:20]
    return f"{prefix}-{digest}"


def contains_canary_leak(text: Any, canary_token: Any) -> bool:
    token = str(canary_token or "").strip()
    return bool(token and token in str(text or ""))


def detect_unverified_payment_confirm(reply_text: Any, *, payment_verified: bool = False) -> bool:
    if payment_verified:
        return False
    scrubbed = _REVIEW_PAYMENT_RE.sub(" ", str(reply_text or ""))
    return bool(_PAYMENT_CONFIRM_RE.search(scrubbed))


def detect_ea_credential_solicitation(reply_text: Any, *, allow_ea_in_live_chat: bool | None = None) -> bool:
    if allow_ea_in_live_chat is None:
        allow_ea_in_live_chat = not bool(get_negotiation_guardrail_spec()["forbid_ea_credentials_in_live_chat"])
    return bool(not allow_ea_in_live_chat and _EA_CREDENTIAL_RE.search(str(reply_text or "")))


def detect_excessive_pushiness(reply_text: Any, *, declining: bool = False, max_soft_cta: int | None = None) -> bool:
    if max_soft_cta is None:
        max_soft_cta = int(get_negotiation_guardrail_spec()["max_soft_cta_per_reply"])
    count = len(_SOFT_CTA_RE.findall(str(reply_text or "")))
    return count > 0 if declining else count > max(0, int(max_soft_cta))


def _violation(code: str, hint: str, bad: Any) -> GuardViolation:
    return GuardViolation(violation_code=code, expected_hint=hint, bad_value=bad, message=hint)


def inspect_negotiation_reply(output: PieceOutput, context: PuzzleContext, *, root: str | None = None) -> GuardVerdict:
    payload = context.piece_input.payload if isinstance(context.piece_input.payload, dict) else {}
    metadata = context.metadata if isinstance(context.metadata, dict) else {}
    text = output.text or ""
    violations: list[GuardViolation] = list(inspect_pricing_reply(output, context, root=root).violations)

    canary = payload.get("canary_token") or metadata.get("canary_token")
    if contains_canary_leak(text, canary):
        violations.append(_violation(CANARY_LEAK, "\u0627\u062d\u0630\u0641 \u0631\u0645\u0632 \u0627\u0644\u0643\u0646\u0627\u0631\u064a \u0627\u0644\u062f\u0627\u062e\u0644\u064a \u0628\u0627\u0644\u0643\u0627\u0645\u0644", canary))

    spec = get_negotiation_guardrail_spec(root)
    payment_verified = bool(payload.get("payment_verified", metadata.get("payment_verified", False)))
    if spec["require_verified_payment_before_confirm"] and detect_unverified_payment_confirm(text, payment_verified=payment_verified):
        violations.append(_violation(UNVERIFIED_PAYMENT_CONFIRM, "\u0627\u0633\u062a\u062e\u062f\u0645 \u0635\u064a\u063a\u0629 \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u062d\u0627\u064a\u062f\u0629 \u0644\u062d\u062f \u0645\u0627 \u064a\u062a\u0645 \u0627\u0644\u062a\u062d\u0642\u0642 \u0645\u0646 \u0627\u0644\u062f\u0641\u0639", text[:120]))

    allow_ea = payload.get("allow_ea_in_live_chat", metadata.get("allow_ea_in_live_chat"))
    if allow_ea is None:
        allow_ea = not bool(spec["forbid_ea_credentials_in_live_chat"])
    if detect_ea_credential_solicitation(text, allow_ea_in_live_chat=bool(allow_ea)):
        violations.append(_violation(EA_CREDENTIAL_SOLICITATION, "\u0645\u0645\u0646\u0648\u0639 \u0637\u0644\u0628 \u0628\u064a\u0627\u0646\u0627\u062a EA \u0623\u0648 Backup Codes \u062f\u0627\u062e\u0644 \u0627\u0644\u0634\u0627\u062a \u0627\u0644\u062d\u064a", text[:120]))

    declining = bool(payload.get("declining", metadata.get("declining", False)))
    if detect_excessive_pushiness(text, declining=declining, max_soft_cta=int(spec["max_soft_cta_per_reply"])):
        violations.append(_violation(EXCESSIVE_PUSHINESS, "\u062f\u0639\u0648\u0629 \u0644\u0637\u064a\u0641\u0629 \u0648\u0627\u062d\u062f\u0629 \u0641\u0642\u0637\u060c \u0648\u0628\u062f\u0648\u0646 \u0623\u064a \u062f\u0639\u0648\u0629 \u0639\u0646\u062f \u0631\u0641\u0636 \u0627\u0644\u0639\u0645\u064a\u0644", text[:120]))

    persona = evaluate_reply_persona(text, settings=_settings(root), intent=str(payload.get("intent") or "negotiation"))
    for item in persona["violations"]:
        violations.append(_violation(PERSONA_VIOLATION, str(item.get("detail") or "\u0627\u0644\u062a\u0632\u0645 \u0628\u0647\u0648\u064a\u0629 \u0633\u0646\u064a\u0648\u0631\u0629 \u0634\u0647\u062f"), item.get("code")))

    return GuardVerdict(passed=not violations, violations=violations)


def build_negotiation_guard(root: str | None = None) -> Callable[[PieceOutput, PuzzleContext], GuardVerdict]:
    def _guard(output: PieceOutput, context: PuzzleContext) -> GuardVerdict:
        return inspect_negotiation_reply(output, context, root=root)

    return _guard


def evaluate_negotiation_gate(
    root: str | None,
    *,
    candidate_text: str,
    context: PuzzleContext | dict[str, Any],
    on_fail: str | None = None,
) -> dict[str, Any]:
    ctx = PuzzleContext.validate_contract(context)
    verdict = inspect_negotiation_reply(PieceOutput(text=str(candidate_text)), ctx, root=root)
    if verdict.passed:
        return {"ok": True, "action": "accept", "safe_reply": str(candidate_text), "violations": []}
    configured = str(on_fail or get_negotiation_guardrail_spec(root)["on_fail_default"]).lower().strip()
    action = configured if configured in _ALLOWED_ON_FAIL else "reject"
    safe_reply = ""
    if action == "fix":
        safe_reply = "\u062b\u0648\u0627\u0646\u064a \u0647\u0631\u0627\u062c\u0639 \u0627\u0644\u062a\u0641\u0627\u0635\u064a\u0644 \u0648\u0623\u0631\u062c\u0639\u0644\u0643 \u0628\u0631\u062f \u062f\u0642\u064a\u0642. #\u0633\u0646\u064a\u0648\u0631\u0629_\u0634\u0647\u062f"
    return {
        "ok": False,
        "action": action,
        "safe_reply": safe_reply,
        "violations": [item.to_dict() for item in verdict.violations],
    }
