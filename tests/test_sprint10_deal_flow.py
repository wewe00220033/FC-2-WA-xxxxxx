# -*- coding: utf-8 -*-
"""Sprint 10B: deterministic deal flow, unified catalog defaults, and safe replies."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.deal_flow import _extract_backup_codes, advance_deal_flow, deal_stage_for_slots
from engines.menu_catalog import (
    DEFAULT_AMOUNT_RANGE,
    DEFAULT_DEAL_STAGES,
    DEFAULT_ONBOARDING_QUESTIONS,
    DEFAULT_PAYMENT_CHANNELS,
    sync_business_menu_catalog,
)
from telegram_bot.simulator import generate_smart_reply


def _root(tmp_path: pathlib.Path, *, enabled: bool = False, shadow: bool = True) -> pathlib.Path:
    settings = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    settings["order_flow"] = {"enabled": enabled, "shadow_mode": shadow}
    settings["paths"]["telegram_bot_db"] = "state/telegram_bot.db"
    settings["paths"]["order_ops_db"] = "state/order_ops.db"
    settings["paths"]["pricing_live_json"] = "config/pricing_live.json"
    settings["paths"]["pricing_runtime_json"] = "state/pricing_live.json"
    settings["paths"]["dual_profiles_dir"] = "archive/profiles"
    settings["paths"]["live_profiles_dir"] = "state/live_profiles"
    settings["knowledge_mining"]["business_menu_file"] = "archive/knowledge/business_menu_schema.json"
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
    return tmp_path


def _full_slots(transfer_type: str = "فوري خلال ساعة") -> dict[str, str]:
    return {
        "platform": "PC",
        "market_open": "yes",
        "amount": "1M",
        "transfer_type": transfer_type,
        "payment_method": "InstaPay",
    }


def test_speed_substring_fawry_is_instant(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    out = advance_deal_flow(root, user_id=1, user_text="يلا ننفذ test@example.com باسورد secret", intent="sell_coins", slots=_full_slots())
    assert out["actions"][0]["result"]["transfer_speed"] == "instant"


def test_speed_substring_instant_is_instant(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    out = advance_deal_flow(root, user_id=2, user_text="يلا ننفذ a@b.com password secret", intent="sell_coins", slots=_full_slots("instant transfer"))
    assert out["actions"][0]["result"]["transfer_speed"] == "instant"


def test_speed_substring_1h_is_instant(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    out = advance_deal_flow(root, user_id=3, user_text="يلا ننفذ a@b.com pass secret", intent="sell_coins", slots=_full_slots("delivery 1h now"))
    assert out["actions"][0]["result"]["transfer_speed"] == "instant"


def test_stage_one_requires_market_open(tmp_path):
    slots = _full_slots()
    slots.pop("market_open")
    out = deal_stage_for_slots(intent="sell_coins", slots=slots)
    assert out["stage"] == 1
    assert "market_open" in out["missing_slots"]


def test_stage_four_account_intake(tmp_path):
    out = deal_stage_for_slots(intent="sell_coins", slots=_full_slots(), confirmed=True, account_payload_seen=True)
    assert (out["stage"], out["stage_name"]) == (4, "account_intake")


def test_shadow_mode_has_no_order_writes(tmp_path):
    root = _root(tmp_path, enabled=False, shadow=True)
    out = advance_deal_flow(root, user_id=4, user_text="يلا ننفذ a@b.com باسورد secret", intent="sell_coins", slots=_full_slots())
    assert out["stage"] == 4
    assert out["actions"] == []
    assert out["shadow_mode"] is True


def test_raw_password_is_not_saved_in_order_db(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    secret = "NeverStoreThisPassword"
    advance_deal_flow(root, user_id=5, user_text=f"يلا ننفذ a@b.com باسورد {secret}", intent="sell_coins", slots=_full_slots())
    raw = (root / "state" / "order_ops.db").read_bytes()
    assert secret.encode() not in raw


def test_catalog_defaults_are_unified(tmp_path):
    assert DEFAULT_ONBOARDING_QUESTIONS == ["1. كونسول ولا كمبيوتر؟", "2. هل الماركت مفتوح؟", "3. كم الكمية لديك؟"]
    assert DEFAULT_AMOUNT_RANGE == {"min_label": "50K", "max_label": "50M"}
    assert list(DEFAULT_DEAL_STAGES.values())[3] == "account_intake"


def test_catalog_has_exact_eight_payment_channels(tmp_path):
    assert DEFAULT_PAYMENT_CHANNELS == [
        "InstaPay", "Vodafone Cash", "Etisalat Cash", "Orange Cash", "WE Pay", "Telda", "تحويل بنكي", "Binance USDT"
    ]


def test_synced_catalog_uses_defaults_and_market_slot(tmp_path):
    root = _root(tmp_path)
    sync_business_menu_catalog(root)
    doc = json.loads((root / "archive" / "knowledge" / "business_menu_schema.json").read_text(encoding="utf-8"))
    assert doc["payment_channels"] == DEFAULT_PAYMENT_CHANNELS
    assert doc["amount_range"] == DEFAULT_AMOUNT_RANGE
    assert doc["deal_stages"] == {str(k): v for k, v in DEFAULT_DEAL_STAGES.items()}
    coins = doc["categories"][0]["items"]
    assert all("market_open" in item["required_slots"] for item in coins)


def test_unselected_method_reply_never_prints_none(tmp_path):
    root = _root(tmp_path)
    pricing = {
        "published": True,
        "rates_per_1m": {"tier_large_1m_to_50m": 1000, "merchant_sell_per_1m": 1200},
    }
    (root / "state").mkdir(exist_ok=True)
    (root / "state" / "pricing_live.json").write_text(json.dumps(pricing), encoding="utf-8")
    out = generate_smart_reply(root, user_id=10, user_text="عايز ابيع 1M على PC الماركت مفتوح فوري", use_llm=False, persist_profile=False)
    assert "`None`" not in out["reply"]
    assert "Binance USDT" in out["reply"]
    assert "عادي `24h` / فوري `1h`" in out["reply"]


def test_generate_reply_returns_flat_flow_fields_and_stage4_reply(tmp_path):
    root = _root(tmp_path)
    text = "عايز ابيع 1M PC الماركت مفتوح فوري InstaPay يلا ننفذ test@example.com باسورد HiddenPass A1B2 C3D4 E5F6 G7H8 I9J0 K1L2"
    out = generate_smart_reply(root, user_id=11, user_text=text, use_llm=False, persist_profile=False)
    assert out["deal_stage"] == 4
    assert out["stage_name"] == "account_intake"
    assert isinstance(out["profile_suggestions"], list)
    assert isinstance(out["order_flow_actions"], list)
    assert "https://myaccount.ea.com/cp-ui/security/index" in out["reply"]
    assert "هتأكدلك من التسعير" not in out["reply"]
    db = sqlite3.connect(root / "state" / "telegram_bot.db")
    try:
        saved = "\n".join(r[0] for r in db.execute("SELECT text FROM tg_conversations").fetchall())
    finally:
        db.close()
    assert "HiddenPass" not in saved


# ---------- Sprint 10E #5: one open order per customer + backup-code regex ----------

def test_sprint10e_second_turn_reuses_existing_order_without_duplicate(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    text = "يلا ننفذ a@b.com باسورد secret"
    first = advance_deal_flow(root, user_id=501, user_text=text, intent="sell_coins", slots=_full_slots())
    second = advance_deal_flow(root, user_id=501, user_text=text, intent="sell_coins", slots=_full_slots())
    assert first["actions"][0]["type"] == "register_order_intent"
    assert second["actions"][0]["type"] == "reuse_existing_order"
    assert second["actions"][0]["result"]["reused"] is True
    assert second["actions"][0]["result"]["ok"] is True
    assert second["actions"][0]["result"]["order_id"] == first["actions"][0]["result"]["order_id"]
    assert second["actions"][0]["result"]["transfer_speed"] == "instant"
    assert not any(a["type"] == "register_order_intent" for a in second["actions"])
    con = sqlite3.connect(str(root / "state" / "order_ops.db"))
    try:
        cnt, state = con.execute("SELECT COUNT(*), MAX(state) FROM customer_orders WHERE customer_id = '501'").fetchone()
        snaps = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='coin_snapshots'").fetchone()[0]
        zero_snaps = 0
        if snaps:
            zero_snaps = con.execute(
                "SELECT COUNT(*) FROM coin_snapshots WHERE order_id = ? AND coins_balance = 0",
                (first["actions"][0]["result"]["order_id"],),
            ).fetchone()[0]
    finally:
        con.close()
    assert int(cnt) == 1
    assert state == "need_codes"
    assert int(zero_snaps) == 0


def test_sprint10e_new_order_registered_when_previous_is_terminal(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    text = "يلا ننفذ a@b.com باسورد secret"
    first = advance_deal_flow(root, user_id=502, user_text=text, intent="sell_coins", slots=_full_slots())
    con = sqlite3.connect(str(root / "state" / "order_ops.db"))
    try:
        con.execute("UPDATE customer_orders SET state = 'completed' WHERE customer_id = '502'")
        con.commit()
    finally:
        con.close()
    second = advance_deal_flow(root, user_id=502, user_text=text, intent="sell_coins", slots=_full_slots())
    assert second["actions"][0]["type"] == "register_order_intent"
    assert second["actions"][0]["result"]["order_id"] != first["actions"][0]["result"]["order_id"]


def test_sprint10e_backup_codes_ignore_plain_english_words_and_coin_amounts():
    assert _extract_backup_codes("pass secret com example password yalla") == []
    assert _extract_backup_codes("عايز ابيع 100K ولا 50M على PC") == []
    codes = _extract_backup_codes("test1234@example.com باسورد Pass1234 A1B2 C3D4 E5F6 G7H8 I9J0 K1L2 1234-5678")
    assert codes == ["A1B2", "C3D4", "E5F6", "G7H8", "I9J0", "K1L2", "1234-5678"]
    assert "Pass1234" not in codes
    assert "test1234" not in codes


# ---------- Sprint 10E #6/#7: questions never confirm, no Stage 4 jump ----------

def test_sprint10e_question_about_email_stays_stage_three(tmp_path):
    root = _root(tmp_path, enabled=True, shadow=False)
    for text in ("تمام، أبعت الايميل؟", "تمام؟", "ننفذ a@b.com?", "هل ننفذ دلوقتي", "أبعت الايميل"):
        out = advance_deal_flow(root, user_id=503, user_text=text, intent="sell_coins", slots=_full_slots())
        assert out["stage"] == 3, text
        assert out["stage_name"] == "pricing_confirmation", text
        assert out["missing_slots"] == ["confirmation"], text
        assert out["actions"] == [], text
    assert not (root / "state" / "order_ops.db").exists() or sqlite3.connect(
        str(root / "state" / "order_ops.db")
    ).execute("SELECT COUNT(*) FROM customer_orders WHERE customer_id = '503'").fetchone()[0] == 0


def test_sprint10e_question_with_confirm_word_but_no_payload_is_not_account_intake(tmp_path):
    out = deal_stage_for_slots(intent="sell_coins", slots=_full_slots(), confirmed=False, account_payload_seen=False)
    assert out["stage"] == 3
    root = _root(tmp_path)
    out2 = advance_deal_flow(root, user_id=504, user_text="تمام أبعت الباسورد؟", intent="sell_coins", slots=_full_slots())
    assert out2["stage"] == 3
    out3 = advance_deal_flow(root, user_id=504, user_text="تمام ننفذ a@b.com باسورد Xy12345", intent="sell_coins", slots=_full_slots())
    assert out3["stage"] == 4


# ---------- Sprint 10E #8: pricing quote only when published ----------

def test_sprint10e_unpublished_pricing_returns_none_quote(tmp_path):
    root = _root(tmp_path)
    (root / "state").mkdir(exist_ok=True)
    (root / "state" / "pricing_live.json").write_text(
        json.dumps({"published": False, "rates_per_1m": {"tier_large_1m_to_50m": 1000, "merchant_sell_per_1m": 1200}}), encoding="utf-8"
    )
    out = advance_deal_flow(root, user_id=505, user_text="يلا ننفذ", intent="sell_coins", slots=_full_slots())
    assert out["stage"] >= 3
    assert out["pricing_quote"] is None
    (root / "state" / "pricing_live.json").write_text(
        json.dumps({"published": True, "rates_per_1m": {"tier_large_1m_to_50m": 1000, "merchant_sell_per_1m": 1200}}), encoding="utf-8"
    )
    out2 = advance_deal_flow(root, user_id=505, user_text="يلا ننفذ", intent="sell_coins", slots=_full_slots())
    assert isinstance(out2["pricing_quote"], dict)


# ---------- Sprint 10E #9: simulator never persists raw password ----------

def test_sprint10e_simulator_redacts_password_in_pending_questions_profiles_and_sqlite(tmp_path):
    root = _root(tmp_path)
    secret = "HiddenPass77Zq"
    text = f"عندكم شحن ببجي؟ test@example.com باسورد {secret}"
    out = generate_smart_reply(root, user_id=506, user_text=text, use_llm=False, persist_profile=True)
    assert secret not in out["reply"]
    pending = root / "state" / "pending_owner_questions.json"
    if pending.is_file():
        assert secret not in pending.read_text(encoding="utf-8")
    scanned = 0
    for base in (root / "state", root / "archive"):
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file():
                scanned += 1
                assert secret.encode() not in p.read_bytes(), str(p)
    assert scanned > 0
    db = sqlite3.connect(str(root / "state" / "telegram_bot.db"))
    try:
        saved = "\n".join(r[0] for r in db.execute("SELECT text FROM tg_conversations WHERE user_id = 506").fetchall())
    finally:
        db.close()
    assert secret not in saved
    assert "test@example.com" in saved or "[REDACTED" in saved or saved
