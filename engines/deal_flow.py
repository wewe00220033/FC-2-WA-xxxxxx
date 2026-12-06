# -*- coding: utf-8 -*-
"""Deterministic Stage 1 -> Stage 5 deal-flow FSM for EA FC coin/account orders."""

from __future__ import annotations

import re
from typing import Any

from engines.order_ops import (
    advance_account_intake,
    check_due_followups,
    evaluate_backup_codes_submission,
    get_active_customer_order,
    register_order_intent,
)
from engines.pricing_calculator import calculate_payout, load_pricing_config
from engines.store import load_settings

ORDER_FLOW_STAGES: dict[int, str] = {
    1: "discovery",
    2: "execution_terms",
    3: "pricing_confirmation",
    4: "account_intake",
    5: "execution_followup",
}
REQUIRED_DISCOVERY_SLOTS = ("direction", "platform", "market_open", "amount")
REQUIRED_TERMS_SLOTS = ("transfer_type", "payment_method")
EXPLICIT_CONFIRM_RE = re.compile(r"(?:^|\s)(?:تمام|ننفذ|يلا\s*ننفذ|ابد[اأ]|توكل|ماشي)(?:\s|$)", re.I)
_QUESTION_RE = re.compile(r"[?؟]|(?:^|[\s،,])(?:هل|فين|امتى|إمتى|ازاي|إزاي|ليه|أبعت(?:\s+ال(?:ايميل|إيميل|باسورد|اكواد|أكواد))?)(?:\s|$)", re.I)
_EMAIL_RE = re.compile(r"[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}")
_PASSWORD_VALUE_RE = re.compile(r"(?:باس(?:ورد|وورد)|password|pass\b)\s*[:=\-]?\s*\S+", re.I)
_BACKUP_CODE_RE = re.compile(r"(?<![\w.@])(?!(?:\d+[kmKM])\b)(?=[A-Za-z0-9]*\d)(?:[A-Za-z0-9]{4,10}|\d{4}-\d{4})(?![\w.@])")


def _is_question(text: str) -> bool:
    return bool(_QUESTION_RE.search(text or ""))


def _extract_backup_codes(text: str) -> list[str]:
    """Find backup-code-like tokens after removing emails and password values."""
    cleaned = _EMAIL_RE.sub(" ", text or "")
    cleaned = _PASSWORD_VALUE_RE.sub(" ", cleaned)
    return _BACKUP_CODE_RE.findall(cleaned)


def _account_payload_seen(text: str) -> bool:
    """Return whether the message contains an actual email, password value, or six backup codes."""
    return bool(_EMAIL_RE.search(text or "")) or bool(_PASSWORD_VALUE_RE.search(text or "")) or len(_extract_backup_codes(text)) >= 6


def _order_flow_config(root: str) -> dict[str, Any]:
    try:
        cfg = load_settings(root).get("order_flow") or {}
    except Exception:
        cfg = {}
    return {
        "enabled": bool(cfg.get("enabled", False)),
        "shadow_mode": bool(cfg.get("shadow_mode", True)),
    }


def _direction_from_intent(intent: str, slots: dict[str, Any]) -> str:
    if slots.get("direction"):
        return str(slots["direction"])
    if intent == "buy_coins":
        return "buy_from_merchant"
    if intent == "sell_coins":
        return "sell_to_merchant"
    return ""


def deal_stage_for_slots(*, intent: str, slots: dict[str, Any], confirmed: bool = False, account_payload_seen: bool = False) -> dict[str, Any]:
    """Return the current deterministic stage and missing slots without mutating storage."""
    enriched = dict(slots or {})
    direction = _direction_from_intent(intent, enriched)
    if direction:
        enriched["direction"] = direction
    missing_discovery = [k for k in REQUIRED_DISCOVERY_SLOTS if not enriched.get(k)]
    if missing_discovery:
        return {"stage": 1, "stage_name": ORDER_FLOW_STAGES[1], "slots": enriched, "missing_slots": missing_discovery}
    missing_terms = [k for k in REQUIRED_TERMS_SLOTS if not enriched.get(k)]
    if missing_terms:
        return {"stage": 2, "stage_name": ORDER_FLOW_STAGES[2], "slots": enriched, "missing_slots": missing_terms}
    if not confirmed:
        return {"stage": 3, "stage_name": ORDER_FLOW_STAGES[3], "slots": enriched, "missing_slots": ["confirmation"]}
    if account_payload_seen:
        return {"stage": 4, "stage_name": ORDER_FLOW_STAGES[4], "slots": enriched, "missing_slots": []}
    return {"stage": 5, "stage_name": ORDER_FLOW_STAGES[5], "slots": enriched, "missing_slots": []}


def summarize_profile_suggestions(profile: dict[str, Any], slots: dict[str, Any]) -> list[str]:
    """Expose profile memory as suggestions, never as fresh customer confirmation."""
    out: list[str] = []
    if not slots.get("platform") and profile.get("platforms"):
        out.append(f"زي المرة اللي فاتت `{profile['platforms'][0]}`؟")
    if not slots.get("payment_method") and profile.get("payment_methods"):
        out.append(f"زي المرة اللي فاتت `{profile['payment_methods'][0]}`؟")
    return out


def advance_deal_flow(
    root: str,
    *,
    user_id: int | str,
    user_text: str,
    intent: str,
    slots: dict[str, Any],
    profile: dict[str, Any] | None = None,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """Drive Stage 1 -> Stage 5 in shadow mode by default; only writes order_ops when explicitly enabled and not shadow."""
    cfg = _order_flow_config(root)
    account_payload_seen = _account_payload_seen(user_text or "")
    confirmed = bool(EXPLICIT_CONFIRM_RE.search(user_text or "")) and not _is_question(user_text or "")
    stage = deal_stage_for_slots(intent=intent, slots=slots, confirmed=confirmed, account_payload_seen=account_payload_seen)
    suggestions = summarize_profile_suggestions(profile or {}, slots)
    writes_enabled = cfg["enabled"] and not cfg["shadow_mode"]
    actions: list[dict[str, Any]] = []
    pricing_quote: dict[str, Any] | None = None

    try:
        pricing_published = bool((load_pricing_config(root) or {}).get("published"))
    except Exception:
        pricing_published = False

    if pricing_published and stage["stage"] >= 3 and stage["slots"].get("amount"):
        calc_method = stage["slots"].get("payment_method_calc")
        if not calc_method:
            method_label = str(stage["slots"].get("payment_method") or "")
            from telegram_bot.simulator import _PAYMENT_TO_CALC_METHOD

            calc_method = _PAYMENT_TO_CALC_METHOD.get(method_label)
        direction = stage["slots"].get("direction") or _direction_from_intent(intent, stage["slots"])
        pricing_quote = calculate_payout(
            root,
            amount_input=stage["slots"]["amount"],
            transfer_method=calc_method if calc_method else None,
            direction=direction or "sell_to_merchant",
            customer_id=user_id,
        )

    if writes_enabled and stage["stage"] >= 4:
        txt = str(stage["slots"].get("transfer_type") or "").lower()
        speed = "instant" if "فوري" in txt or "instant" in txt or "1h" in txt else "normal"
        open_order = get_active_customer_order(root, customer_id=user_id)
        if open_order:
            reg = {
                "ok": True,
                "order_id": open_order.get("order_id"),
                "state": open_order.get("state"),
                "transfer_speed": open_order.get("transfer_speed"),
                "reused": True,
            }
            actions.append({"type": "reuse_open_order", "result": reg})
        else:
            reg = register_order_intent(root, customer_id=user_id, transfer_speed=speed, now_ts=now_ts)
            actions.append({"type": "register_order_intent", "result": reg})
        oid = reg.get("order_id")
        if account_payload_seen and oid:
            has_pw = bool(_PASSWORD_VALUE_RE.search(user_text or ""))
            email_match = _EMAIL_RE.search(user_text or "")
            intake = advance_account_intake(root, order_id=oid, email=email_match.group(0) if email_match else "", has_password=has_pw)
            actions.append({"type": "advance_account_intake", "result": intake})
            raw_codes = _extract_backup_codes(user_text or "")[:6]
            if len(raw_codes) >= 6:
                code_res = evaluate_backup_codes_submission(
                    root,
                    order_id=oid,
                    codes=[{"code": c, "style": "bold_dark", "used": False} for c in raw_codes],
                    login_opened=None,
                )
                actions.append({"type": "evaluate_backup_codes_submission", "result": code_res})
        if oid:
            due = check_due_followups(root, now_ts=now_ts)
            actions.append({"type": "check_due_followups", "result": due})

    return {
        "ok": True,
        "order_flow_enabled": cfg["enabled"],
        "shadow_mode": cfg["shadow_mode"],
        "writes_enabled": writes_enabled,
        "stage": stage["stage"],
        "stage_name": stage["stage_name"],
        "missing_slots": stage["missing_slots"],
        "slots": stage["slots"],
        "profile_suggestions": suggestions,
        "pricing_quote": pricing_quote,
        "actions": actions,
    }
