# -*- coding: utf-8 -*-
"""
Manual Tiered FC Coins Pricing Engine, Stop-Guard ('ستوب رقم غلط!'), VIP Toggle, and Transfer Fee Calculator.
Strictly refuses inventing unpublished rates or unverified transfer discount percentages.
"""

from __future__ import annotations

import pathlib
import re
from typing import Any

from engines.store import atomic_write_json, load_settings, now_iso, read_json, resolve_cfg_path

VALID_TRANSFER_METHODS = (
    "vodafone_cash",
    "other_wallets",
    "instapay",
    "binance_usdt",
    "traders_suppliers",
)


def default_pricing_schema() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "published": False,
        "updated_at": now_iso(),
        "roles": {
            "with_customers": "تاجر",
            "with_traders_and_foreign": "مورد",
        },
        "amount_unit_rules": {
            "min_amount_label": "50K",
            "min_millions": 0.05,
            "mid_threshold_millions": 0.5,
            "large_threshold_millions": 1.0,
            "max_amount_label": "50M",
            "max_millions": 50.0,
            "allowed_units": ["K", "M"],
            "reject_mid_small_labels": ["100K", "200K"],
        },
        "rates_per_1m": {
            "flat_mode": False,
            "merchant_sell_per_1m": None,
            "foreign_supplier_sell_per_1m": None,
            "tier_small_50k_to_under_500k": None,
            "tier_mid_500k_to_under_1m": None,
            "tier_large_1m_to_50m": None,
            "vip": {
                "enabled": False,
                "price_per_1m": None,
                "member_ids": [],
            },
            "min_margin_per_1m": 25.0,
        },
        "transfer_fees_pct": {
            "vodafone_cash": None,
            "other_wallets": None,
            "instapay": None,
            "binance_usdt": None,
            "traders_suppliers": None,
            "extraction_status": "pending_provider_extraction",
        },
    }


def _pricing_path(root: str | pathlib.Path) -> pathlib.Path:
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    if "pricing_live_json" in settings.get("paths", {}):
        return resolve_cfg_path(root_path, settings, "pricing_live_json")
    return root_path / "config" / "pricing_live.json"


def load_pricing_config(root: str | pathlib.Path) -> dict[str, Any]:
    p = _pricing_path(root)
    if not p.is_file():
        return default_pricing_schema()
    data = read_json(p, default={})
    base = default_pricing_schema()
    if isinstance(data, dict):
        base.update(data)
    return base


def parse_coin_amount_millions(text_or_num: str | float | int) -> dict[str, Any]:
    """Parse FC coin quantities strictly in K / M business units (50K..50M)."""
    if isinstance(text_or_num, (int, float)):
        val_m = float(text_or_num)
        return {"ok": True, "millions": val_m, "label": f"{val_m:g}M"}

    raw = str(text_or_num or "").strip().lower()
    raw = raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")).replace(",", "")
    if "نص مليون" in raw:
        return {"ok": True, "millions": 0.5, "label": "500K"}
    if raw == "مليون":
        return {"ok": True, "millions": 1.0, "label": "1M"}

    m = re.search(r"(\d+(?:\.\d+)?)\s*(m|k|مليون|الف|ألف|كي)\b", raw, re.I)
    if not m:
        return {"ok": False, "millions": 0.0, "reason": "unrecognized_amount_unit"}
    num = float(m.group(1))
    unit = m.group(2).lower()
    if unit in {"k", "الف", "ألف", "كي"}:
        val_m = num / 1000.0
        lbl = f"{int(num)}K" if num.is_integer() else f"{num:g}K"
    else:
        val_m = num
        lbl = f"{int(num)}M" if num.is_integer() else f"{num:g}M"
    return {"ok": True, "millions": round(val_m, 6), "label": lbl}


def validate_pricing_config(cfg: dict[str, Any]) -> dict[str, Any]:
    """
    Hard Stop Guard ('ستوب رقم غلط!'):
    Blocks reversed tiers, typo spikes (+1000 / exceeding sell rate), or margin < 25 per 1M.
    """
    errors: list[str] = []
    rates = cfg.get("rates_per_1m") or {}
    sell_ref = rates.get("merchant_sell_per_1m")
    min_margin = float(rates.get("min_margin_per_1m", 25.0) or 25.0)
    flat_mode = bool(rates.get("flat_mode", False))

    t_small = rates.get("tier_small_50k_to_under_500k")
    t_mid = rates.get("tier_mid_500k_to_under_1m")
    t_large = rates.get("tier_large_1m_to_50m")
    vip = rates.get("vip") or {}
    vip_on = bool(vip.get("enabled", False))
    vip_price = vip.get("price_per_1m")

    if sell_ref is None:
        errors.append("MISSING_SELL_REF: لازم تحديد سعر البيع المرجعي للتاجر (merchant_sell_per_1m).")
        return {"ok": False, "stop_alert": True, "errors": errors}

    sell_f = float(sell_ref)
    if sell_f <= 0:
        errors.append("ستوب رقم غلط! سعر البيع المرجعي لا يمكن أن يكون صفر أو سالب.")

    foreign_sell = rates.get("foreign_supplier_sell_per_1m")
    if foreign_sell is not None and float(foreign_sell) <= 0:
        errors.append("ستوب رقم غلط! سعر المورد الأجنبي لا يمكن أن يكون صفر أو سالب.")

    if flat_mode and t_large is None:
        errors.append("ستوب رقم غلط! وضع السعر الموحد (flat_mode) مفعل بدون إدخال سعر الشريحة الموحدة (tier_large_1m_to_50m).")

    named_buy_tiers: list[tuple[str, Any]] = [("tier_large_1m_to_50m", t_large)]
    if not flat_mode:
        named_buy_tiers.extend([("tier_mid_500k_to_under_1m", t_mid), ("tier_small_50k_to_under_500k", t_small)])

    for name, val in named_buy_tiers:
        if val is None:
            continue
        vf = float(val)
        if vf <= 0:
            errors.append(f"ستوب رقم غلط! شريحة {name} قيمتها غير صالحة ({vf}).")
        if vf > sell_f * 1.5 or (vf - sell_f) >= 500:
            errors.append(
                f"ستوب رقم غلط! قفزة سعر غير منطقية في {name} ({vf} مقابل بيع {sell_f}) — راجع الصفر/الرقم!"
            )
        elif (sell_f - vf) < min_margin:
            errors.append(
                f"ستوب رقم غلط! المكسب في {name} ({sell_f - vf:.2f}) أقل من الحد الأدنى المعتمد ({min_margin:.0f}) مقابل البيع ({sell_f})."
            )

    if not flat_mode and t_small is not None and t_mid is not None and float(t_mid) <= float(t_small):
        errors.append(f"ستوب رقم غلط! ترتيب الشرائح مقلوب: الوسط ({t_mid}) لازم يكون أكبر من الصغرى ({t_small}).")
    if not flat_mode and t_mid is not None and t_large is not None and float(t_large) <= float(t_mid):
        errors.append(f"ستوب رقم غلط! ترتيب الشرائح مقلوب: الكبرى ({t_large}) لازم تكون أكبر من الوسط ({t_mid}).")
    if not flat_mode and t_small is not None and t_large is not None and float(t_large) <= float(t_small):
        errors.append(f"ستوب رقم غلط! ترتيب الشرائح مقلوب: الكبرى ({t_large}) أقل أو تساوي الصغرى ({t_small}).")

    if vip_on:
        if vip_price is None:
            errors.append("ستوب رقم غلط! الـ VIP مفعل (On) بدون إدخال سعر VIP.")
        else:
            vf = float(vip_price)
            if vf > sell_f * 1.5 or (vf - sell_f) >= 500:
                errors.append(f"ستوب رقم غلط! قفزة رقم غلط في سعر VIP ({vf} مقابل بيع {sell_f})!")
            elif (sell_f - vf) < min_margin:
                errors.append(
                    f"ستوب رقم غلط! سعر VIP ({vf}) بيكسر حد أدنى مكسب {min_margin:.0f} عن سعر البيع ({sell_f})."
                )
            elif (not flat_mode) and t_large is not None and vf <= float(t_large):
                errors.append(f"ستوب رقم غلط! سعر VIP ({vf}) لازم يكون أكبر من السعر العادي للأعلى شريحة ({t_large}).")

    tf_cfg = cfg.get("transfer_fees_pct") or {}
    for m_key in VALID_TRANSFER_METHODS:
        m_val = tf_cfg.get(m_key)
        if m_val is not None:
            mv = float(m_val)
            if mv < 0.0 or mv >= 50.0:
                errors.append(f"ستوب رقم غلط! نسبة خصم وسيلة {m_key} غير منطقية ({mv}%) — راجع الرقم!")

    return {
        "ok": len(errors) == 0,
        "stop_alert": len(errors) > 0,
        "errors": errors,
    }


def save_manual_pricing(root: str | pathlib.Path, updates: dict[str, Any], *, publish: bool = True) -> dict[str, Any]:
    """Validate manual owner pricing strictly with Stop Guard before persisting config/pricing_live.json."""
    cfg = load_pricing_config(root)
    rates = dict(cfg.get("rates_per_1m") or {})
    for k in (
        "flat_mode",
        "merchant_sell_per_1m",
        "foreign_supplier_sell_per_1m",
        "tier_small_50k_to_under_500k",
        "tier_mid_500k_to_under_1m",
        "tier_large_1m_to_50m",
        "min_margin_per_1m",
    ):
        if k in updates:
            rates[k] = updates[k]
    if "vip" in updates and isinstance(updates["vip"], dict):
        vip = dict(rates.get("vip") or {})
        vip.update(updates["vip"])
        rates["vip"] = vip

    cfg["rates_per_1m"] = rates
    if "transfer_fees_pct" in updates and isinstance(updates["transfer_fees_pct"], dict):
        tf = dict(cfg.get("transfer_fees_pct") or {})
        tf.update(updates["transfer_fees_pct"])
        cfg["transfer_fees_pct"] = tf

    guard = validate_pricing_config(cfg)
    if not guard["ok"]:
        return {"saved": False, **guard}

    cfg["published"] = bool(publish)
    cfg["updated_at"] = now_iso()
    atomic_write_json(_pricing_path(root), cfg)
    return {"saved": True, "stop_alert": False, "errors": [], "config": cfg}


def calculate_payout(
    root: str | pathlib.Path,
    *,
    amount_input: str | float,
    transfer_method: str = "vodafone_cash",
    is_vip: bool = False,
    customer_id: str | int | None = None,
    override_per_1m: float | None = None,
) -> dict[str, Any]:
    """
    Calculate gross & net payout for 50K..50M based on manual owner rates + transfer fee %.
    Never guesses unpublished fees or unconfirmed pricing tables.
    """
    cfg = load_pricing_config(root)
    parsed = parse_coin_amount_millions(amount_input)
    if not parsed["ok"]:
        return {"ok": False, "reason": parsed.get("reason", "invalid_amount")}
    millions = float(parsed["millions"])
    rules = cfg.get("amount_unit_rules") or {}
    if millions < float(rules.get("min_millions", 0.05)):
        return {"ok": False, "reason": "BELOW_MIN_50K", "label": parsed["label"]}
    if millions > float(rules.get("max_millions", 50.0)):
        return {"ok": False, "reason": "ABOVE_MAX_50M", "label": parsed["label"]}

    rates = cfg.get("rates_per_1m") or {}
    per_1m: float | None = float(override_per_1m) if override_per_1m is not None else None
    tier_used = "manual_override"

    if per_1m is None:
        if not cfg.get("published"):
            return {"ok": False, "reason": "PRICING_NOT_PUBLISHED_BY_OWNER", "label": parsed["label"]}
        vip = rates.get("vip") or {}
        vip_members = {str(x) for x in (vip.get("member_ids") or [])}
        use_vip = bool(vip.get("enabled")) and (is_vip or (customer_id is not None and str(customer_id) in vip_members))
        if use_vip and vip.get("price_per_1m") is not None:
            per_1m = float(vip["price_per_1m"])
            tier_used = "vip"
        elif rates.get("flat_mode") and rates.get("tier_large_1m_to_50m") is not None:
            per_1m = float(rates["tier_large_1m_to_50m"])
            tier_used = "flat_single_rate"
        elif millions >= 1.0 and rates.get("tier_large_1m_to_50m") is not None:
            per_1m = float(rates["tier_large_1m_to_50m"])
            tier_used = "tier_large_1m_to_50m"
        elif millions >= 0.5 and rates.get("tier_mid_500k_to_under_1m") is not None:
            per_1m = float(rates["tier_mid_500k_to_under_1m"])
            tier_used = "tier_mid_500k_to_under_1m"
        elif rates.get("tier_small_50k_to_under_500k") is not None:
            per_1m = float(rates["tier_small_50k_to_under_500k"])
            tier_used = "tier_small_50k_to_under_500k"

    if per_1m is None:
        return {"ok": False, "reason": "TIER_RATE_UNSET", "label": parsed["label"]}

    gross = round(millions * per_1m, 2)
    tf = cfg.get("transfer_fees_pct") or {}
    method_key = transfer_method if transfer_method in VALID_TRANSFER_METHODS else "vodafone_cash"
    rejected_mid = {str(x).upper() for x in (rules.get("reject_mid_small_labels") or [])}
    unit_note = "تذكير: شرائح السوق المعتمدة هي 50K و500K و1M..50M" if parsed["label"].upper() in rejected_mid else ""
    fee_pct = tf.get(method_key)
    if fee_pct is None:
        out_pending: dict[str, Any] = {
            "ok": True,
            "label": parsed["label"],
            "millions": millions,
            "tier_used": tier_used,
            "rate_per_1m": per_1m,
            "gross_amount": gross,
            "transfer_method": method_key,
            "fee_pct": None,
            "fee_amount": None,
            "net_payout": None,
            "pending_provider_extraction": True,
            "note": f"نسبة خصم وسيلة {method_key} لسه قيد الاستخراج عبر المزودين أو الإدخال اليدوي.",
        }
        if unit_note:
            out_pending["unit_label_note"] = unit_note
        return out_pending

    pct_f = float(fee_pct)
    fee_amt = round(gross * (pct_f / 100.0), 2)
    net_amt = round(gross - fee_amt, 2)
    out_ok: dict[str, Any] = {
        "ok": True,
        "label": parsed["label"],
        "millions": millions,
        "tier_used": tier_used,
        "rate_per_1m": per_1m,
        "gross_amount": gross,
        "transfer_method": method_key,
        "fee_pct": pct_f,
        "fee_amount": fee_amt,
        "net_payout": net_amt,
        "pending_provider_extraction": False,
    }
    if unit_note:
        out_ok["unit_label_note"] = unit_note
    return out_ok


def update_vip_members(
    root: str | pathlib.Path,
    *,
    add_ids: list[str | int] | None = None,
    remove_ids: list[str | int] | None = None,
) -> dict[str, Any]:
    """Add or remove specific VIP customer IDs inside config/pricing_live.json."""
    cfg = load_pricing_config(root)
    rates = dict(cfg.get("rates_per_1m") or {})
    vip = dict(rates.get("vip") or {"enabled": False, "price_per_1m": None, "member_ids": []})
    members = {str(x).strip() for x in (vip.get("member_ids") or []) if str(x).strip()}
    for aid in add_ids or []:
        s = str(aid).strip()
        if s:
            members.add(s)
    for rid in remove_ids or []:
        members.discard(str(rid).strip())
    vip["member_ids"] = sorted(members)
    rates["vip"] = vip
    cfg["rates_per_1m"] = rates
    cfg["updated_at"] = now_iso()
    atomic_write_json(_pricing_path(root), cfg)
    return {"ok": True, "member_ids": vip["member_ids"], "vip_enabled": bool(vip.get("enabled"))}
