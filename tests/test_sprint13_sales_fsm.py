# -*- coding: utf-8 -*-
"""Sprint 13 / T27-04..T27-05: deterministic SQLite Sales Closer FSM."""

from __future__ import annotations

import json
import os
import pathlib
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.sales_state_machine import get_sales_state, step_sales_fsm


def _root(tmp_path: pathlib.Path) -> pathlib.Path:
    settings = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    settings["paths"]["telegram_bot_db"] = "state/telegram_bot.db"
    settings["sales_fsm"] = dict(settings.get("sales_fsm") or {})
    settings["sales_fsm"].update({"enabled": False, "shadow_mode": True, "ttl_hours": 48})
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "templates" / "domains").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
    for rel in ("config/commerce_cashier_master.json", "templates/domains/fc26_coins_saynora.json"):
        target = tmp_path / rel
        target.write_text((ROOT / rel).read_text(encoding="utf-8"), encoding="utf-8")
    return tmp_path


def _complete(**extra):
    slots = {"direction": "buy_from_merchant", "platform": "PS", "market_open": True, "amount": 1000}
    slots.update(extra)
    return slots


def test_shadow_default_does_not_mutate(tmp_path):
    root = _root(tmp_path)
    result = step_sales_fsm(root, customer_id="c1", user_text="", slots={})
    assert result["state"] == "greeting"
    assert result["shadow_mode"] is True
    assert result["mutated"] is False
    assert result["fence_token"] == 0
    assert get_sales_state(root, customer_id="c1")["exists"] is False


def test_explicit_write_increments_fence_and_audits(tmp_path):
    root = _root(tmp_path)
    first = step_sales_fsm(root, customer_id="c2", user_text="عايز أشتري", intent="buy_coins", slots={"platform": "PS"}, write=True)
    second = step_sales_fsm(root, customer_id="c2", user_text="الماركت مفتوح", slots={"market_open": True}, write=True)
    assert (first["fence_token"], second["fence_token"]) == (1, 2)
    assert first["mutated"] is True and second["mutated"] is True
    con = sqlite3.connect(root / "state" / "telegram_bot.db")
    try:
        assert con.execute("SELECT COUNT(*) FROM tg_sales_events WHERE customer_id='c2'").fetchone()[0] == 2
        assert con.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    finally:
        con.close()


def test_idempotent_replay_does_not_repeat_transition(tmp_path):
    root = _root(tmp_path)
    first = step_sales_fsm(root, customer_id="c3", user_text="عرض", slots=_complete(), pricing_published=True, idempotency_key="evt-1", write=True)
    replay = step_sales_fsm(root, customer_id="c3", user_text="غير مهم", slots={"amount": 9000}, idempotency_key="evt-1", write=True)
    assert first["state"] == "grounded_quote"
    assert replay["idempotent_replay"] is True
    assert replay["mutated"] is False
    assert replay["fence_token"] == first["fence_token"] == 1
    assert replay["slots"]["amount"] == 1000


def test_mid_deal_slot_override_clears_stale_quote(tmp_path):
    root = _root(tmp_path)
    step_sales_fsm(root, customer_id="c4", user_text="عرض", slots=_complete(payment_method="USDT"), quote_contract={"quote_id": "q1"}, pricing_published=True, write=True)
    changed = step_sales_fsm(root, customer_id="c4", user_text="غيرت الكمية والدفع", slots={"amount": 2000, "payment_method": "InstaPay"}, write=True)
    stored = get_sales_state(root, customer_id="c4")
    assert changed["stale_quote_cleared"] is True
    assert changed["slots"]["amount"] == 2000
    assert changed["slots"]["payment_method"] == "InstaPay"
    assert stored["quote_contract"] is None


def test_objection_preserves_current_slots(tmp_path):
    root = _root(tmp_path)
    step_sales_fsm(root, customer_id="c5", user_text="طلب", slots=_complete(), write=True)
    result = step_sales_fsm(root, customer_id="c5", user_text="السعر غالي", write=True)
    assert result["state"] == "objection_handling"
    assert result["slots"]["amount"] == 1000
    assert result["suggested_template_hint"]


def test_decline_has_priority_and_polite_exit_hint(tmp_path):
    root = _root(tmp_path)
    result = step_sales_fsm(root, customer_id="c6", user_text="مش دلوقتي، حولت قبل كده", write=True)
    assert result["state"] == "polite_exit"
    assert result["reason"] == "customer_declined_or_postponed"
    assert "تحت أمرك" in result["suggested_template_hint"]


def test_ea_credential_request_or_payload_hands_off(tmp_path):
    root = _root(tmp_path)
    requested = step_sales_fsm(root, customer_id="c7", user_text="ابعت باسورد EA", write=True)
    supplied = step_sales_fsm(root, customer_id="c8", user_text="mail@example.com والباسورد: secret123", write=True)
    assert requested["state"] == "human_handoff"
    assert supplied["state"] == "human_handoff"


def test_payment_claim_requires_human_verification(tmp_path):
    root = _root(tmp_path)
    result = step_sales_fsm(root, customer_id="c9", user_text="تم التحويل", write=True)
    assert result["state"] == "closing_pending_verify"
    assert result["needs_human_verify"] is True
    assert result["reason"] == "unverified_payment_claim"


def test_natural_progression_and_confirmation(tmp_path):
    root = _root(tmp_path)
    discovery = step_sales_fsm(root, customer_id="c10", user_text="عايز أشتري", intent="buy_coins", slots={"platform": "PC"})
    quote = step_sales_fsm(root, customer_id="c10", user_text="عرض", slots=_complete(), pricing_published=True)
    payment = step_sales_fsm(root, customer_id="c10", user_text="اختياري", slots=_complete(payment_method="USDT", transfer_type="instant"))
    closing = step_sales_fsm(root, customer_id="c10", user_text="تمام", slots=_complete(), confirmed=True)
    assert discovery["state"] == "discovery"
    assert quote["state"] == "grounded_quote"
    assert payment["state"] == "payment_selected"
    assert closing["state"] == "closing_pending_verify" and closing["needs_human_verify"] is True


def test_ttl_expiry_resets_state(tmp_path):
    root = _root(tmp_path)
    step_sales_fsm(root, customer_id="c11", user_text="طلب", slots={"platform": "Xbox"}, write=True)
    con = sqlite3.connect(root / "state" / "telegram_bot.db")
    try:
        con.execute("UPDATE tg_sales_states SET ttl_expires_at='2000-01-01T00:00:00+02:00' WHERE customer_id='c11'")
        con.commit()
    finally:
        con.close()
    state = get_sales_state(root, customer_id="c11")
    assert state["expired_reset"] is True
    assert state["exists"] is False and state["state"] == "" and state["fence_token"] == 0


def test_force_stdlib(tmp_path):
    root = _root(tmp_path)
    code = (
        "from engines.sales_state_machine import step_sales_fsm,get_sales_state; "
        f"r={str(root)!r}; "
        "x=step_sales_fsm(r,customer_id='stdlib',user_text='تم التحويل',write=True); "
        "assert x['state']=='closing_pending_verify' and x['needs_human_verify']; "
        "assert get_sales_state(r,customer_id='stdlib')['fence_token']==1"
    )
    env = dict(os.environ, PUZZLE_FORCE_STDLIB="1", PYTHONPATH=str(ROOT))
    proc = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=ROOT, env=env, text=True, capture_output=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
