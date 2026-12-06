# -*- coding: utf-8 -*-
"""
Manual Tiered FC Coins Pricing Engine, Stop-Guard ('ستوب رقم غلط!'), VIP Toggle, and Transfer Fee Calculator.
Strictly refuses inventing unpublished rates or unverified transfer discount percentages.
"""

from __future__ import annotations

import math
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


def _pricing_runtime_path(root: str | pathlib.Path) -> pathlib.Path:
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    if "pricing_runtime_json" in settings.get("paths", {}):
        return resolve_cfg_path(root_path, settings, "pricing_runtime_json")
    return root_path / "state" / "pricing_live.json"


def _deep_merge_pricing(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, val in override.items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge_pricing(out[key], val)
        else:
            out[key] = val
    return out


def load_pricing_config(root: str | pathlib.Path) -> dict[str, Any]:
    rt = _pricing_runtime_path(root)
    tmpl = _pricing_path(root)
    base = default_pricing_schema()
    if tmpl.is_file():
        tdata = read_json(tmpl, default={})
        if isinstance(tdata, dict):
            base = _deep_merge_pricing(base, tdata)
    if rt.is_file():
        rdata = read_json(rt, default={})
        if isinstance(rdata, dict):
            base = _deep_merge_pricing(base, rdata)
    return base


_GLOSSARY_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def load_dialect_glossary(root: str | pathlib.Path | None = None) -> dict[str, Any]:
    """Load config/dialect_glossary.json dynamically (mtime-cached) so glossary edits apply without code changes."""
    if root is None:
        return {}
    root_path = pathlib.Path(root).resolve()
    try:
        settings = load_settings(root_path)
        rel = (settings.get("paths") or {}).get("dialect_glossary_json", "config/dialect_glossary.json")
        g_path = root_path / rel
    except Exception:
        g_path = root_path / "config" / "dialect_glossary.json"
    if not g_path.is_file():
        return {}
    key = str(g_path)
    try:
        mtime = float(g_path.stat().st_mtime)
    except OSError:
        mtime = 0.0
    cached = _GLOSSARY_CACHE.get(key)
    if cached and cached[0] == mtime:
        return cached[1]
    data = read_json(g_path, default={})
    doc = data if isinstance(data, dict) else {}
    _GLOSSARY_CACHE[key] = (mtime, doc)
    return doc


def parse_coin_amount_millions(
    text_or_num: str | float | int,
    *,
    root: str | pathlib.Path | None = None,
    prefer_latest: bool = False,
) -> dict[str, Any]:
    """Parse FC coin quantities strictly in K / M business units (50K..50M) including Egyptian fractions."""
    if isinstance(text_or_num, (int, float)):
        val_m = float(text_or_num)
        return {"ok": True, "millions": val_m, "label": f"{val_m:g}M"}

    raw = re.sub(r"[\u200b-\u200f\ufeff\u0640]", "", str(text_or_num or "")).strip().lower()
    raw = raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫،", "01234567890123456789.,"))
    # Convert decimal comma (e.g. '1,5m' or '3,25 مليون') while removing thousands separators ('1,000')
    raw = re.sub(r"(\d+),(\d{1,2})(?=\s*(?:m|k|مليون|الف|ألف|كي|\b))", r"\1.\2", raw, flags=re.I)
    raw = raw.replace(",", "")

    glossary = load_dialect_glossary(root) if root is not None else {}
    cfa = glossary.get("coin_fraction_aliases") or {}
    dyn_suffixes = cfa.get("fraction_suffixes") if isinstance(cfa.get("fraction_suffixes"), dict) else {}
    dyn_exact = cfa.get("exact_millions") if isinstance(cfa.get("exact_millions"), dict) else {}

    default_suffixes: dict[str, float] = {
        "وربع": 0.25,
        "وتلت": 1.0 / 3.0,
        "ونص": 0.5,
        "ونصف": 0.5,
        "الا ربع": -0.25,
        "إلا ربع": -0.25,
    }
    merged_suffixes = {**default_suffixes, **{str(k): float(v) for k, v in dyn_suffixes.items()}}

    default_exact: list[tuple[str, float, str]] = [
        ("مليونين ونصف", 2.5, "2.5M"),
        ("مليونين و نصف", 2.5, "2.5M"),
        ("مليونين ونص", 2.5, "2.5M"),
        ("مليونين و نص", 2.5, "2.5M"),
        ("مليونين وربع", 2.25, "2.25M"),
        ("مليونين و ربع", 2.25, "2.25M"),
        ("مليون ونصف", 1.5, "1.5M"),
        ("مليون و نصف", 1.5, "1.5M"),
        ("مليون ونص", 1.5, "1.5M"),
        ("مليون و نص", 1.5, "1.5M"),
        ("مليون وربع", 1.25, "1.25M"),
        ("مليون و ربع", 1.25, "1.25M"),
        ("مليون وتلت", 1.333, "1.333M"),
        ("مليون و تلت", 1.333, "1.333M"),
        ("مليون الا ربع", 0.75, "750K"),
        ("مليون إلا ربع", 0.75, "750K"),
        ("ربع مليون", 0.25, "250K"),
        ("نصف مليون", 0.5, "500K"),
        ("نص مليون", 0.5, "500K"),
        ("مليونين", 2.0, "2M"),
        ("اتنين مليون", 2.0, "2M"),
    ]
    exact_map: dict[str, tuple[float, str]] = {p: (vm, lb) for p, vm, lb in default_exact}
    for phrase, vm_raw in dyn_exact.items():
        p_norm = str(phrase).strip().lower()
        if not p_norm:
            continue
        vm = float(vm_raw)
        if vm < 1.0:
            k_val = round(vm * 1000.0, 3)
            lb = f"{int(k_val)}K" if float(k_val).is_integer() else f"{k_val:g}K"
        else:
            lb = f"{int(vm)}M" if float(vm).is_integer() else f"{vm:g}M"
        exact_map[p_norm] = (vm, lb)

    candidates: list[tuple[int, int, float, str]] = []

    for suf_key, frac_delta in merged_suffixes.items():
        if suf_key.startswith("و") and not suf_key.startswith("و "):
            suf_pat = r"و\s*" + r"\s+".join(re.escape(part) for part in suf_key[1:].split())
        else:
            suf_pat = r"\s+".join(re.escape(part) for part in suf_key.split())
        pat = rf"(\d+(?:\.\d+)?)\s*مليون\s+{suf_pat}"
        for fm in re.finditer(pat, raw):
            val_m = round(float(fm.group(1)) + float(frac_delta), 3)
            lbl = f"{int(val_m)}M" if float(val_m).is_integer() else f"{val_m:g}M"
            candidates.append((fm.start(), fm.end(), val_m, lbl))

    for phrase in sorted(exact_map.keys(), key=len, reverse=True):
        if phrase == "مليون":
            continue
        val_m, lbl = exact_map[phrase]
        for em in re.finditer(re.escape(phrase), raw):
            if any(c_pos <= em.start() < c_end for c_pos, c_end, _, _ in candidates):
                continue
            candidates.append((em.start(), em.end(), val_m, lbl))

    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(m|k|مليون|الف|ألف|كي)\b", raw, re.I):
        num = float(m.group(1))
        if not math.isfinite(num):
            continue
        unit = m.group(2).lower()
        if unit in {"k", "الف", "ألف", "كي"}:
            val_m = round(num / 1000.0, 6)
            lbl = f"{int(num)}K" if num.is_integer() else f"{num:g}K"
        else:
            val_m = round(num, 6)
            lbl = f"{int(num)}M" if num.is_integer() else f"{num:g}M"
        if any(c_pos <= m.start() < c_end for c_pos, c_end, _, _ in candidates):
            continue
        candidates.append((m.start(), m.end(), val_m, lbl))

    for sm in re.finditer(r"(?<![\d.])\bمليون\b", raw):
        if any(c_pos <= sm.start() < c_end for c_pos, c_end, _, _ in candidates):
            continue
        candidates.append((sm.start(), sm.end(), 1.0, "1M"))

    if candidates:
        candidates.sort(key=lambda item: item[0])
        chosen = candidates[-1] if prefer_latest else candidates[0]
        return {"ok": True, "millions": chosen[2], "label": chosen[3]}

    if re.search(r"\bمليون\b", raw):
        return {"ok": True, "millions": 1.0, "label": "1M"}
    return {"ok": False, "millions": 0.0, "reason": "unrecognized_amount_unit"}


def _safe_finite_float(val: Any) -> float | None:
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def validate_pricing_config(cfg: dict[str, Any], *, settings: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Hard Stop Guard ('ستوب رقم غلط!'):
    Blocks reversed tiers, typo spikes (+1000 / exceeding sell rate), unknown transfer methods, or margin below floor.
    """
    errors: list[str] = []
    pricing_cfg = (settings or {}).get("pricing") if isinstance(settings, dict) else {}
    default_margin = _safe_finite_float((pricing_cfg or {}).get("min_margin_per_1m", 25.0)) or 25.0
    default_ratio = _safe_finite_float((pricing_cfg or {}).get("min_buy_to_sell_ratio", 0.5)) or 0.5
    max_fee_pct = _safe_finite_float((pricing_cfg or {}).get("max_fee_pct", 50.0)) or 50.0

    rates = cfg.get("rates_per_1m") or {}
    sell_ref = rates.get("merchant_sell_per_1m")
    min_margin = _safe_finite_float(rates.get("min_margin_per_1m", default_margin))
    if min_margin is None or min_margin < 0:
        min_margin = default_margin
    min_ratio = _safe_finite_float(rates.get("min_buy_to_sell_ratio", default_ratio))
    if min_ratio is None or not (0.0 < min_ratio < 1.0):
        min_ratio = default_ratio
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

    sell_f = _safe_finite_float(sell_ref)
    if sell_f is None or sell_f <= 0:
        errors.append("ستوب رقم غلط! سعر البيع المرجعي غير صالح أو صفر/سالب.")
        return {"ok": False, "stop_alert": True, "errors": errors}

    foreign_sell = rates.get("foreign_supplier_sell_per_1m")
    if foreign_sell is not None:
        fs_f = _safe_finite_float(foreign_sell)
        if fs_f is None or fs_f <= 0:
            errors.append("ستوب رقم غلط! سعر المورد الأجنبي غير صالح أو صفر/سالب.")

    if flat_mode and t_large is None:
        errors.append("ستوب رقم غلط! وضع السعر الموحد (flat_mode) مفعل بدون إدخال سعر الشريحة الموحدة (tier_large_1m_to_50m).")
    if bool(cfg.get("published", True)) and all(v is None for v in (t_small, t_mid, t_large)):
        errors.append("ستوب رقم غلط! لا يمكن نشر الجدول بدون إدخال سعر شريحة واحدة على الأقل (50K / 500K / 1M).")

    named_buy_tiers: list[tuple[str, Any]] = [("tier_large_1m_to_50m", t_large)]
    if not flat_mode:
        named_buy_tiers.extend([("tier_mid_500k_to_under_1m", t_mid), ("tier_small_50k_to_under_500k", t_small)])

    for name, val in named_buy_tiers:
        if val is None:
            continue
        vf = _safe_finite_float(val)
        if vf is None or vf <= 0:
            errors.append(f"ستوب رقم غلط! شريحة {name} قيمتها غير صالحة ({val}).")
            continue
        if vf > sell_f * 1.5 or (vf - sell_f) >= 500:
            errors.append(
                f"ستوب رقم غلط! قفزة سعر غير منطقية في {name} ({vf} مقابل بيع {sell_f}) — راجع الصفر/الرقم!"
            )
        elif vf < sell_f * min_ratio:
            errors.append(
                f"ستوب رقم غلط! هبوط حاد غير منطقي في {name} ({vf} مقابل بيع {sell_f}) — راجع الصفر الناقص!"
            )
        elif (sell_f - vf) < min_margin:
            errors.append(
                f"ستوب رقم غلط! المكسب في {name} ({sell_f - vf:.2f}) أقل من الحد الأدنى المعتمد ({min_margin:.0f}) مقابل البيع ({sell_f})."
            )

    f_small = _safe_finite_float(t_small) if t_small is not None else None
    f_mid = _safe_finite_float(t_mid) if t_mid is not None else None
    f_large = _safe_finite_float(t_large) if t_large is not None else None
    if not flat_mode and f_small is not None and f_mid is not None and f_mid <= f_small:
        errors.append(f"ستوب رقم غلط! ترتيب الشرائح مقلوب: الوسط ({t_mid}) لازم يكون أكبر من الصغرى ({t_small}).")
    if not flat_mode and f_mid is not None and f_large is not None and f_large <= f_mid:
        errors.append(f"ستوب رقم غلط! ترتيب الشرائح مقلوب: الكبرى ({t_large}) لازم تكون أكبر من الوسط ({t_mid}).")
    if not flat_mode and f_small is not None and f_large is not None and f_large <= f_small:
        errors.append(f"ستوب رقم غلط! ترتيب الشرائح مقلوب: الكبرى ({t_large}) أقل أو تساوي الصغرى ({t_small}).")

    if vip_on:
        if vip_price is None:
            errors.append("ستوب رقم غلط! الـ VIP مفعل (On) بدون إدخال سعر VIP.")
        else:
            vf = _safe_finite_float(vip_price)
            if vf is None or vf <= 0:
                errors.append(f"ستوب رقم غلط! قيمة سعر VIP غير صالحة ({vip_price}).")
            elif vf > sell_f * 1.5 or (vf - sell_f) >= 500:
                errors.append(f"ستوب رقم غلط! قفزة رقم غلط في سعر VIP ({vf} مقابل بيع {sell_f})!")
            elif vf < sell_f * min_ratio:
                errors.append(f"ستوب رقم غلط! هبوط حاد في سعر VIP ({vf} مقابل بيع {sell_f}) — راجع الصفر الناقص!")
            elif (sell_f - vf) < min_margin:
                errors.append(
                    f"ستوب رقم غلط! سعر VIP ({vf}) بيكسر حد أدنى مكسب {min_margin:.0f} عن سعر البيع ({sell_f})."
                )
            elif f_large is not None and vf <= f_large:
                errors.append(f"ستوب رقم غلط! سعر VIP ({vf}) لازم يكون أكبر من السعر العادي للأعلى شريحة ({t_large}).")

    tf_cfg = cfg.get("transfer_fees_pct") or {}
    allowed_fee_keys = set(VALID_TRANSFER_METHODS) | {"extraction_status"}
    for extra_k in sorted(tf_cfg.keys()):
        if extra_k not in allowed_fee_keys:
            errors.append(
                f"ستوب رقم غلط! وسيلة التحويل '{extra_k}' غير معروفة أو غير معتمدة — المتاح: {', '.join(VALID_TRANSFER_METHODS)}"
            )
    for m_key in VALID_TRANSFER_METHODS:
        m_val = tf_cfg.get(m_key)
        if m_val is not None:
            mv = _safe_finite_float(m_val)
            if mv is None or mv < 0.0 or mv >= max_fee_pct:
                errors.append(f"ستوب رقم غلط! نسبة خصم وسيلة {m_key} غير منطقية ({m_val}%) — راجع الرقم!")

    return {
        "ok": len(errors) == 0,
        "stop_alert": len(errors) > 0,
        "errors": errors,
    }


def save_manual_pricing(root: str | pathlib.Path, updates: dict[str, Any], *, publish: bool = True) -> dict[str, Any]:
    """Validate manual owner pricing strictly with Stop Guard before persisting config/pricing_live.json."""
    cfg = load_pricing_config(root)
    settings_doc = load_settings(root)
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

    cfg["published"] = bool(publish)
    cfg["updated_at"] = now_iso()

    guard = validate_pricing_config(cfg, settings=settings_doc)
    if not guard["ok"]:
        return {"saved": False, **guard}

    atomic_write_json(_pricing_runtime_path(root), cfg)
    return {"saved": True, "stop_alert": False, "errors": [], "config": cfg}


def calculate_payout(
    root: str | pathlib.Path,
    *,
    amount_input: str | float,
    transfer_method: str | None = "vodafone_cash",
    is_vip: bool = False,
    customer_id: str | int | None = None,
    override_per_1m: float | None = None,
    direction: str = "sell_to_merchant",
) -> dict[str, Any]:
    """
    Calculate gross & net payout for 50K..50M based on manual owner rates + transfer fee %.
    `direction='sell_to_merchant'` uses customer buyback tiers; `direction='buy_from_merchant'` uses merchant_sell_per_1m.
    Never guesses unpublished fees or unconfirmed pricing tables.
    """
    method_unselected = transfer_method is None or str(transfer_method).strip() == ""
    if not method_unselected and transfer_method not in VALID_TRANSFER_METHODS:
        return {"ok": False, "reason": f"UNKNOWN_TRANSFER_METHOD:{transfer_method}"}
    cfg = load_pricing_config(root)
    parsed = parse_coin_amount_millions(amount_input, root=root)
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
    vip = rates.get("vip") or {}
    vip_ignored_note = ""

    if per_1m is None:
        if not cfg.get("published"):
            return {"ok": False, "reason": "PRICING_NOT_PUBLISHED_BY_OWNER", "label": parsed["label"]}
        if direction == "buy_from_merchant":
            if rates.get("merchant_sell_per_1m") is None:
                return {"ok": False, "reason": "MERCHANT_SELL_RATE_UNSET", "label": parsed["label"]}
            per_1m = float(rates["merchant_sell_per_1m"])
            tier_used = "merchant_sell_per_1m"
        else:
            vip_members = {str(x) for x in (vip.get("member_ids") or [])}
            wants_vip = bool(is_vip) or (customer_id is not None and str(customer_id) in vip_members)
            if wants_vip and not bool(vip.get("enabled")):
                vip_ignored_note = "تنبيه: ميزة VIP غير مفعّلة حالياً في الإعدادات — تم الحساب بالسعر العادي."
            if wants_vip and bool(vip.get("enabled")) and vip.get("price_per_1m") is not None:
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
    method_key = None if method_unselected else transfer_method
    rejected_mid = {str(x).upper() for x in (rules.get("reject_mid_small_labels") or [])}
    unit_note = "تذكير: شرائح السوق المعتمدة هي 50K و500K و1M..50M" if parsed["label"].upper() in rejected_mid else ""

    if method_unselected:
        out_unselected: dict[str, Any] = {
            "ok": True,
            "direction": direction,
            "label": parsed["label"],
            "millions": millions,
            "tier_used": tier_used,
            "rate_per_1m": per_1m,
            "gross_amount": gross,
            "transfer_method": None,
            "fee_pct": None,
            "fee_amount": None,
            "net_payout": None,
            "transfer_method_missing": True,
            "pending_provider_extraction": False,
            "note": "التسعير المبدئي بالإجمالي فقط — الصافي يتحدد بعد ما العميل يختار وسيلة التحويل بنفسه.",
        }
        if unit_note:
            out_unselected["unit_label_note"] = unit_note
        if vip_ignored_note:
            out_unselected["vip_ignored_note"] = vip_ignored_note
        return out_unselected

    fee_pct = None if direction == "buy_from_merchant" else tf.get(method_key)
    if fee_pct is None:
        out_pending: dict[str, Any] = {
            "ok": True,
            "direction": direction,
            "label": parsed["label"],
            "millions": millions,
            "tier_used": tier_used,
            "rate_per_1m": per_1m,
            "gross_amount": gross,
            "transfer_method": method_key,
            "fee_pct": None,
            "fee_amount": None,
            "net_payout": None,
            "pending_provider_extraction": direction != "buy_from_merchant",
            "note": (
                "حسبة بيع المتجر للعميل بالسعر المرجعي المعتمد."
                if direction == "buy_from_merchant"
                else f"نسبة خصم وسيلة {method_key} لسه قيد الاستخراج عبر المزودين أو الإدخال اليدوي."
            ),
        }
        if unit_note:
            out_pending["unit_label_note"] = unit_note
        if vip_ignored_note:
            out_pending["vip_ignored_note"] = vip_ignored_note
        return out_pending

    pct_f = float(fee_pct)
    fee_amt = round(gross * (pct_f / 100.0), 2)
    net_amt = round(gross - fee_amt, 2)
    out_ok: dict[str, Any] = {
        "ok": True,
        "direction": direction,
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
    if vip_ignored_note:
        out_ok["vip_ignored_note"] = vip_ignored_note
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
    atomic_write_json(_pricing_runtime_path(root), cfg)
    return {"ok": True, "member_ids": vip["member_ids"], "vip_enabled": bool(vip.get("enabled"))}
