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

from engines.deal_flow import advance_deal_flow, deal_stage_for_slots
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
