# -*- coding: utf-8 -*-
"""T27-04 / T27-05 Sales Closer FSM: deterministic state transitions backed by SQLite (pure stdlib)."""

from __future__ import annotations

import json
import pathlib
import sqlite3
from datetime import datetime, timedelta
from typing import Any

from engines.deal_flow import _account_payload_seen, _direction_from_intent
from engines.domain_registry import get_order_flow_spec, get_sales_fsm_spec, normalize_payment_channel
from engines.store import load_settings, now_iso, read_json, resolve_cfg_path
from guards.negotiation_guardrail import detect_ea_credential_solicitation

STATE_GREETING = "greeting"
STATE_DISCOVERY = "discovery"
STATE_GROUNDED_QUOTE = "grounded_quote"
STATE_OBJECTION = "objection_handling"
STATE_PAYMENT_SELECTED = "payment_selected"
STATE_CLOSING_PENDING_VERIFY = "closing_pending_verify"
STATE_POLITE_EXIT = "polite_exit"
STATE_HUMAN_HANDOFF = "human_handoff"

_QUOTE_SENSITIVE_SLOTS = ("amount", "payment_method")


def _sales_db_path(root: str | pathlib.Path) -> pathlib.Path:
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    if "telegram_bot_db" in settings.get("paths", {}):
        return resolve_cfg_path(root_path, settings, "telegram_bot_db")
    return root_path / "state" / "telegram_bot.db"


def _open_sales_db(root: str | pathlib.Path) -> sqlite3.Connection:
    dbp = _sales_db_path(root)
    dbp.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(dbp), timeout=15.0, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=10000;")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS tg_sales_states (
            customer_id TEXT PRIMARY KEY,
            schema_version TEXT NOT NULL DEFAULT '1.0',
            state TEXT NOT NULL,
            direction TEXT NOT NULL DEFAULT '',
            slots_json TEXT NOT NULL DEFAULT '{}',
            quote_contract_json TEXT NOT NULL DEFAULT '',
            fence_token INTEGER NOT NULL DEFAULT 0,
            last_idempotency_key TEXT NOT NULL DEFAULT '',
            ttl_expires_at TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS tg_sales_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT NOT NULL,
            prev_state TEXT NOT NULL DEFAULT '',
            state TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            fence_token INTEGER NOT NULL DEFAULT 0,
            idempotency_key TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_tg_sales_events_cust ON tg_sales_events(customer_id, event_id);")
    return con


def _parse_dt(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value))
    except Exception:
        return None


def _is_expired(ttl_expires_at: Any) -> bool:
    parsed = _parse_dt(ttl_expires_at)
    if parsed is None:
        return False
    now = _parse_dt(now_iso())
    if now is None:
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=now.tzinfo)
    return parsed <= now


def _ttl_stamp(root: str | pathlib.Path | None, spec: dict[str, Any]) -> str:
    now = _parse_dt(now_iso()) or datetime.now()
    return (now + timedelta(hours=int(spec["ttl_hours"]))).isoformat(timespec="seconds")


def _loads(value: Any, default: Any) -> Any:
    text = str(value or "").strip()
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def _empty_state(customer_id: Any, spec: dict[str, Any]) -> dict[str, Any]:
    return {
        "exists": False,
        "customer_id": str(customer_id),
        "schema_version": str(spec["schema_version"]),
        "state": "",
        "direction": "",
        "slots": {},
        "quote_contract": None,
        "fence_token": 0,
        "last_idempotency_key": "",
        "ttl_expires_at": "",
        "updated_at": "",
        "expired_reset": False,
    }


def _row_to_state(row: sqlite3.Row, spec: dict[str, Any]) -> dict[str, Any]:
    return {
        "exists": True,
        "customer_id": str(row["customer_id"]),
        "schema_version": str(row["schema_version"] or spec["schema_version"]),
        "state": str(row["state"] or ""),
        "direction": str(row["direction"] or ""),
        "slots": _loads(row["slots_json"], {}),
        "quote_contract": _loads(row["quote_contract_json"], None),
        "fence_token": int(row["fence_token"] or 0),
        "last_idempotency_key": str(row["last_idempotency_key"] or ""),
        "ttl_expires_at": str(row["ttl_expires_at"] or ""),
        "updated_at": str(row["updated_at"] or ""),
        "expired_reset": False,
    }


def get_sales_state(root: str | pathlib.Path, *, customer_id: Any) -> dict[str, Any]:
    """Return the stored FSM state, auto-resetting it when ttl_expires_at has passed."""
    spec = get_sales_fsm_spec(root)
    con = _open_sales_db(root)
    try:
        row = con.execute("SELECT * FROM tg_sales_states WHERE customer_id = ?", (str(customer_id),)).fetchone()
        if row is None:
            return _empty_state(customer_id, spec)
        if _is_expired(row["ttl_expires_at"]):
            con.execute("BEGIN IMMEDIATE;")
            con.execute("DELETE FROM tg_sales_states WHERE customer_id = ?", (str(customer_id),))
            con.execute(
                "INSERT INTO tg_sales_events (customer_id, prev_state, state, reason, fence_token, idempotency_key, created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                (str(customer_id), str(row["state"] or ""), "", "ttl_expired_reset", int(row["fence_token"] or 0), "", now_iso()),
            )
            con.execute("COMMIT;")
            fresh = _empty_state(customer_id, spec)
            fresh["expired_reset"] = True
            return fresh
        return _row_to_state(row, spec)
    finally:
        con.close()


def _templates(root: str | pathlib.Path, spec: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    root_path = pathlib.Path(root).resolve()
    master = read_json(root_path / str(spec["commerce_master_file"]), {}) or {}
    domain = read_json(root_path / str(spec["domain_template_file"]), {}) or {}
    return master, domain


def _objection_hint(domain: dict[str, Any], user_text: str) -> str:
    responses = domain.get("objection_responses") if isinstance(domain.get("objection_responses"), dict) else {}
    low = str(user_text or "")
    if any(cue in low for cue in ("\u062d\u0638\u0631", "\u0628\u0627\u0646", "\u062e\u0637\u0648\u0631\u0629", "\u062a\u0635\u0641\u064a\u0631", "\u062e\u0627\u064a\u0641", "\u0623\u0645\u0627\u0646")):
        return str(responses.get("ban_or_safety_worry") or "")
    if any(cue in low for cue in ("\u063a\u0627\u0644\u064a", "\u0633\u0639\u0631")):
        return str(responses.get("price_hesitation") or "")
    return str(responses.get("trust_and_mediation") or "")


def _hint_for_state(state: str, master: dict[str, Any], domain: dict[str, Any], user_text: str) -> str:
    rules = master.get("cashier_rules") if isinstance(master.get("cashier_rules"), dict) else {}
    safety = master.get("safety_guards") if isinstance(master.get("safety_guards"), dict) else {}
    boundary = domain.get("external_portal_boundary") if isinstance(domain.get("external_portal_boundary"), dict) else {}
    modes = domain.get("transfer_modes") if isinstance(domain.get("transfer_modes"), dict) else {}
    if state == STATE_POLITE_EXIT:
        return str(rules.get("polite_exit_on_decline_ar") or "")
    if state == STATE_HUMAN_HANDOFF:
        return str(boundary.get("fallback_handoff_ar") or "")
    if state == STATE_OBJECTION:
        return _objection_hint(domain, user_text)
    if state in (STATE_GREETING, STATE_DISCOVERY):
        questions = [str(q) for q in (domain.get("onboarding_questions") or []) if str(q).strip()]
        return " ".join(questions)
    if state == STATE_PAYMENT_SELECTED:
        return " / ".join(str(v) for v in modes.values() if str(v).strip())
    if state in (STATE_GROUNDED_QUOTE, STATE_CLOSING_PENDING_VERIFY):
        return str(safety.get("fail_closed_message_ar") or "")
    return ""


def _hit(text: str, keywords: list[str]) -> bool:
    low = str(text or "")
    return any(kw and kw in low for kw in keywords)


def _merge_slots(
    root: str | pathlib.Path,
    stored: dict[str, Any],
    incoming: dict[str, Any] | None,
) -> tuple[dict[str, Any], bool]:
    merged = dict(stored or {})
    changed = False
    for key, value in (incoming or {}).items():
        if value is None or str(value).strip() == "":
            continue
        new_value = value
        if key == "payment_method":
            new_value = normalize_payment_channel(root, str(value)) or str(value)
        old_value = merged.get(key)
        if key == "payment_method" and old_value:
            old_value = normalize_payment_channel(root, str(old_value)) or str(old_value)
        if key in _QUOTE_SENSITIVE_SLOTS and old_value not in (None, "") and str(old_value) != str(new_value):
            changed = True
        merged[key] = new_value
    if merged.get("payment_method"):
        merged["payment_method"] = normalize_payment_channel(root, str(merged["payment_method"])) or merged["payment_method"]
    return merged, changed


def _natural_state(
    root: str | pathlib.Path,
    *,
    slots: dict[str, Any],
    user_text: str,
    confirmed: bool,
    pricing_published: bool,
    quote_contract: Any,
) -> tuple[str, list[str], str]:
    order_spec = get_order_flow_spec(root)
    required = [s for s in order_spec["required_discovery_slots"]]
    missing = [s for s in required if not str(slots.get(s) or "").strip()]
    if confirmed:
        return STATE_CLOSING_PENDING_VERIFY, missing, "explicit_confirmation"
    if missing:
        if not slots and not str(user_text or "").strip():
            return STATE_GREETING, missing, "empty_greeting"
        return STATE_DISCOVERY, missing, "missing_discovery_slots"
    if str(slots.get("payment_method") or "").strip() and str(slots.get("transfer_type") or "").strip():
        return STATE_PAYMENT_SELECTED, missing, "payment_and_transfer_selected"
    if pricing_published or quote_contract:
        return STATE_GROUNDED_QUOTE, missing, "grounded_quote_ready"
    return STATE_DISCOVERY, missing, "quote_not_published"


def step_sales_fsm(
    root: str | pathlib.Path,
    *,
    customer_id: Any,
    user_text: str,
    intent: str = "",
    slots: dict[str, Any] | None = None,
    quote_contract: dict[str, Any] | None = None,
    idempotency_key: str = "",
    confirmed: bool = False,
    write: bool | None = None,
    pricing_published: bool = False,
) -> dict[str, Any]:
    """Advance the Sales Closer FSM; shadow (read-only) by default unless writes are explicitly enabled."""
    spec = get_sales_fsm_spec(root)
    master, domain = _templates(root, spec)
    do_write = (bool(spec["enabled"]) and not bool(spec["shadow_mode"])) if write is None else bool(write)

    current = get_sales_state(root, customer_id=customer_id)
    prev_state = str(current["state"] or "")
    key = str(idempotency_key or "").strip()

    if do_write and key and current["exists"] and current["last_idempotency_key"] == key:
        return {
            "ok": True,
            "customer_id": str(customer_id),
            "prev_state": prev_state,
            "state": prev_state,
            "fence_token": int(current["fence_token"]),
            "slots": dict(current["slots"]),
            "missing_slots": [
                s for s in get_order_flow_spec(root)["required_discovery_slots"]
                if not str((current["slots"] or {}).get(s) or "").strip()
            ],
            "suggested_template_hint": _hint_for_state(prev_state, master, domain, user_text),
            "shadow_mode": bool(spec["shadow_mode"]),
            "mutated": False,
            "idempotent_replay": True,
            "stale_quote_cleared": False,
            "needs_human_verify": prev_state == STATE_CLOSING_PENDING_VERIFY,
            "reason": "idempotent_replay",
            "expired_reset": bool(current["expired_reset"]),
        }

    merged_slots, stale_quote_cleared = _merge_slots(root, dict(current["slots"] or {}), slots)
    direction = str(merged_slots.get("direction") or "") or _direction_from_intent(str(intent or ""), merged_slots) or str(current["direction"] or "")
    if direction:
        merged_slots.setdefault("direction", direction)

    next_quote: Any = quote_contract if quote_contract else (None if stale_quote_cleared else current["quote_contract"])
    needs_human_verify = False
    text = str(user_text or "")

    if _hit(text, list(spec["decline_keywords"])):
        state, reason = STATE_POLITE_EXIT, "customer_declined_or_postponed"
        missing = [s for s in get_order_flow_spec(root)["required_discovery_slots"] if not str(merged_slots.get(s) or "").strip()]
    elif detect_ea_credential_solicitation(text, allow_ea_in_live_chat=False) or _account_payload_seen(text):
        state, reason = STATE_HUMAN_HANDOFF, "ea_credentials_in_live_chat"
        missing = [s for s in get_order_flow_spec(root)["required_discovery_slots"] if not str(merged_slots.get(s) or "").strip()]
    elif _hit(text, list(spec["payment_claim_keywords"])):
        state, reason = STATE_CLOSING_PENDING_VERIFY, "unverified_payment_claim"
        needs_human_verify = True
        missing = [s for s in get_order_flow_spec(root)["required_discovery_slots"] if not str(merged_slots.get(s) or "").strip()]
    elif _hit(text, list(spec["objection_keywords"])):
        state, reason = STATE_OBJECTION, "objection_detected"
        missing = [s for s in get_order_flow_spec(root)["required_discovery_slots"] if not str(merged_slots.get(s) or "").strip()]
    else:
        state, missing, reason = _natural_state(
            root,
            slots=merged_slots,
            user_text=text,
            confirmed=bool(confirmed),
            pricing_published=bool(pricing_published),
            quote_contract=next_quote,
        )
        if state == STATE_CLOSING_PENDING_VERIFY:
            needs_human_verify = True

    if stale_quote_cleared:
        next_quote = quote_contract if quote_contract else None

    fence_token = int(current["fence_token"])
    mutated = False
    if do_write:
        fence_token += 1
        ttl_stamp = _ttl_stamp(root, spec)
        stamp = now_iso()
        con = _open_sales_db(root)
        try:
            con.execute("BEGIN IMMEDIATE;")
            con.execute(
                """
                INSERT INTO tg_sales_states
                    (customer_id, schema_version, state, direction, slots_json, quote_contract_json,
                     fence_token, last_idempotency_key, ttl_expires_at, updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(customer_id) DO UPDATE SET
                    schema_version=excluded.schema_version,
                    state=excluded.state,
                    direction=excluded.direction,
                    slots_json=excluded.slots_json,
                    quote_contract_json=excluded.quote_contract_json,
                    fence_token=excluded.fence_token,
                    last_idempotency_key=excluded.last_idempotency_key,
                    ttl_expires_at=excluded.ttl_expires_at,
                    updated_at=excluded.updated_at
                """,
                (
                    str(customer_id),
                    str(spec["schema_version"]),
                    state,
                    direction,
                    json.dumps(merged_slots, ensure_ascii=False),
                    json.dumps(next_quote, ensure_ascii=False) if next_quote else "",
                    fence_token,
                    key,
                    ttl_stamp,
                    stamp,
                ),
            )
            con.execute(
                "INSERT INTO tg_sales_events (customer_id, prev_state, state, reason, fence_token, idempotency_key, created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                (str(customer_id), prev_state, state, reason, fence_token, key, stamp),
            )
            con.execute("COMMIT;")
            mutated = True
        finally:
            con.close()

    return {
        "ok": True,
        "customer_id": str(customer_id),
        "prev_state": prev_state,
        "state": state,
        "fence_token": fence_token,
        "slots": merged_slots,
        "missing_slots": missing,
        "suggested_template_hint": _hint_for_state(state, master, domain, text),
        "shadow_mode": bool(spec["shadow_mode"]),
        "mutated": mutated,
        "idempotent_replay": False,
        "stale_quote_cleared": bool(stale_quote_cleared),
        "needs_human_verify": bool(needs_human_verify),
        "reason": reason,
        "expired_reset": bool(current["expired_reset"]),
    }
