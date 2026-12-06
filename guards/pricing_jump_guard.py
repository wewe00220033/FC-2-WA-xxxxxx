# -*- coding: utf-8 -*-
"""
Tiered-pricing jump guard ('حارس القفزات 800 vs 8000') as a puzzle piece.

Reuses the audited number/percentage extraction helpers from
`telegram_bot.simulator` (no regex or logic duplication) and emits strict
`GuardVerdict` / `GuardViolation` contracts ready to plug straight into
`engines.puzzle_kernel.execute_with_guard_loop`.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from typing import Any

from engines.puzzle_contracts import GuardVerdict, GuardViolation, PieceOutput, PuzzleContext
from telegram_bot.simulator import (
    _CURRENCY_PRICE_MENTION_RE,
    _DISCOUNT_PCT_RE,
    _PRICE_NUM_EXTRACT_PATTERNS,
    _STANDALONE_PRICE_NUM_RE,
    _collect_allowed_pricing_values,
)

_LOGGER = logging.getLogger(__name__)

UNPUBLISHED_PRICE_INVENTION = "UNPUBLISHED_PRICE_INVENTION"
MAGNITUDE_X10_JUMP = "MAGNITUDE_X10_JUMP"
MAGNITUDE_X01_DROP = "MAGNITUDE_X01_DROP"
WRONG_TIER_RATE = "WRONG_TIER_RATE"
TIER_DIRECTION_REVERSED = "TIER_DIRECTION_REVERSED"
NOT_IN_ALLOWED_PRICING = "NOT_IN_ALLOWED_PRICING"
TIER_STEP_OVERFLOW = "TIER_STEP_OVERFLOW"
TOTAL_PAYOUT_NON_MONOTONIC = "TOTAL_PAYOUT_NON_MONOTONIC"

_TOL = 1.0

# '8k جنيه' / '٨ك جنيه' / '8 آلاف جنيه' => 8000 (currency-bound only, never coin amounts like '500K كوينز')
_CURRENCY_WORDS = r"(?:جنيه|جنية|ج\.?م|EGP|egp|LE|le|\$|دولار|USD|usd|ريال|درهم)"
_THOUSANDS_CURRENCY_RE = re.compile(
    rf"(\d+(?:\.\d+)?)\s*(?:k|K|ك|الاف|آلاف|ألف|الف)\s*{_CURRENCY_WORDS}"
)
_NONPOS_CURRENCY_RE = re.compile(rf"(-\s*\d+(?:\.\d+)?|\b0+(?:\.0+)?)\s*{_CURRENCY_WORDS}")

PAYOUT_GRID: tuple[tuple[str, float], ...] = (
    ("50K", 0.05),
    ("100K", 0.1),
    ("200K", 0.2),
    ("499K", 0.499),
    ("500K", 0.5),
    ("999K", 0.999),
    ("1M", 1.0),
    ("5M", 5.0),
    ("50M", 50.0),
)


def _norm(txt: str) -> str:
    base = re.sub(r"[\u200b-\u200f\ufeff]", "", str(txt or "")).translate(
        str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫", "01234567890123456789.")
    )
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", base)


def _extract_quoted_numbers(text: str) -> list[float]:
    clean = _norm(text)
    nums: list[float] = []
    for pat in _PRICE_NUM_EXTRACT_PATTERNS:
        for m in pat.finditer(clean):
            try:
                nums.append(float(m.group(1)))
            except (TypeError, ValueError):
                pass
    for km in _THOUSANDS_CURRENCY_RE.finditer(clean):
        try:
            nums.append(float(km.group(1)) * 1000.0)
        except (TypeError, ValueError):
            pass
    for sm in _STANDALONE_PRICE_NUM_RE.finditer(clean):
        try:
            val = float(sm.group(1))
        except (TypeError, ValueError):
            continue
        if val >= 100.0:
            nums.append(val)
    seen: set[float] = set()
    out: list[float] = []
    for num in nums:
        if num not in seen:
            seen.add(num)
            out.append(num)
    return out


def _has_money_mention(text: str) -> bool:
    clean = _norm(text)
    return bool(_CURRENCY_PRICE_MENTION_RE.search(clean) or _DISCOUNT_PCT_RE.search(clean))


def _tier_rates_from_cfg(pricing_cfg: dict[str, Any] | None) -> dict[str, float]:
    rates = (pricing_cfg or {}).get("rates_per_1m") or {}
    out: dict[str, float] = {}
    for key in (
        "tier_small_50k_to_under_500k",
        "tier_mid_500k_to_under_1m",
        "tier_large_1m_to_50m",
        "merchant_sell_per_1m",
        "foreign_supplier_sell_per_1m",
    ):
        val = rates.get(key)
        if val is None:
            continue
        try:
            out[key] = float(val)
        except (TypeError, ValueError):
            pass
    return out


def inspect_pricing_reply(
    output: PieceOutput,
    context: PuzzleContext,
    *,
    root: str | None = None,
) -> GuardVerdict:
    """Classify every money figure in a provider reply against the grounded allowed pricing.

    Expected `context.piece_input.payload` keys (all optional):
      published, pricing_cfg, pricing_quote, expected_rate, allowed_values, intent.
    """
    payload = context.piece_input.payload if isinstance(context.piece_input.payload, dict) else {}
    pricing_cfg = payload.get("pricing_cfg") if isinstance(payload.get("pricing_cfg"), dict) else None
    pricing_quote = payload.get("pricing_quote") if isinstance(payload.get("pricing_quote"), dict) else None

    published = payload.get("published")
    if published is None and pricing_cfg is not None:
        published = bool(pricing_cfg.get("published"))
    published = bool(published)

    try:
        raw_expected = payload.get("expected_rate")
        expected_rate = float(raw_expected) if raw_expected is not None else None
    except (TypeError, ValueError):
        expected_rate = None

    text = output.text or ""
    quoted = _extract_quoted_numbers(text)
    money_mention = _has_money_mention(text)

    if not published:
        if money_mention or quoted:
            return GuardVerdict(
                passed=False,
                violations=[
                    GuardViolation(
                        violation_code=UNPUBLISHED_PRICE_INVENTION,
                        expected_hint="ممنوع ذكر أي سعر أو نسبة أو عملة قبل نشر المالك للأسعار (published=false)",
                        bad_value=quoted[0] if quoted else text.strip()[:60],
                        message="pricing table is unpublished; any price is invented",
                    )
                ],
            )
        return GuardVerdict(passed=True)

    allowed: set[float] = set()
    for val in payload.get("allowed_values") or []:
        try:
            allowed.add(float(val))
        except (TypeError, ValueError):
            pass
    try:
        # When the customer's tier is known, other tiers must not be whitelisted from the cfg.
        cfg_for_allowed = None if (expected_rate is not None and pricing_quote is None) else pricing_cfg
        allowed_vals, _allowed_fees = _collect_allowed_pricing_values(pricing_quote, cfg_for_allowed)
        allowed |= set(allowed_vals)
    except Exception as exc:
        _LOGGER.warning("allowed pricing extraction degraded: %s", exc)
    if expected_rate is not None:
        allowed.add(expected_rate)

    tier_rates = _tier_rates_from_cfg(pricing_cfg)
    violations: list[GuardViolation] = []

    # Published pricing must never emit a non-positive currency amount (negative or zero with جنيه/EGP/$)
    for npm in _NONPOS_CURRENCY_RE.finditer(_norm(text)):
        raw = npm.group(1).replace(" ", "")
        try:
            bad_num = float(raw)
        except (TypeError, ValueError):
            bad_num = 0.0
        if bad_num <= 0.0:
            violations.append(
                GuardViolation(
                    violation_code=NOT_IN_ALLOWED_PRICING,
                    expected_hint="ممنوع سعر نقدي سالب أو صفر مقترن بعملة",
                    bad_value=bad_num,
                    message="non-positive currency-bound price is never allowed",
                )
            )

    for qv in quoted:
        if any(abs(qv - av) <= _TOL for av in allowed):
            continue

        if expected_rate and expected_rate > 0:
            ratio = qv / expected_rate
            if 8.0 <= ratio <= 12.0:
                violations.append(
                    GuardViolation(
                        violation_code=MAGNITUDE_X10_JUMP,
                        expected_hint=f"السعر الصحيح ~{expected_rate:g} من غير صفر زائد",
                        bad_value=qv,
                        message="suspected extra zero (x10 jump)",
                    )
                )
                continue
            if 0.08 <= ratio <= 0.12:
                violations.append(
                    GuardViolation(
                        violation_code=MAGNITUDE_X01_DROP,
                        expected_hint=f"السعر الصحيح ~{expected_rate:g} من غير صفر ناقص",
                        bad_value=qv,
                        message="suspected dropped zero (x0.1 drop)",
                    )
                )
                continue

        tier_hit = next((name for name, rv in tier_rates.items() if abs(qv - rv) <= _TOL), None)
        if tier_hit is not None:
            if expected_rate is not None and qv < expected_rate - _TOL:
                violations.append(
                    GuardViolation(
                        violation_code=TIER_DIRECTION_REVERSED,
                        expected_hint="الكمية الأكبر ماينفعش تاخد سعر أقل من شريحتها",
                        bad_value=qv,
                        message=f"quoted lower tier rate ({tier_hit}) breaking monotonic direction",
                    )
                )
            else:
                violations.append(
                    GuardViolation(
                        violation_code=WRONG_TIER_RATE,
                        expected_hint=(
                            f"ده سعر شريحة تانية ({tier_hit}) مش شريحة العميل (~{expected_rate:g})"
                            if expected_rate is not None
                            else f"سعر شريحة تانية ({tier_hit}) مش شريحة الطلب"
                        ),
                        bad_value=qv,
                        message=f"quoted another configured tier rate ({tier_hit})",
                    )
                )
            continue

        violations.append(
            GuardViolation(
                violation_code=NOT_IN_ALLOWED_PRICING,
                expected_hint="رقم نقدي خارج القيم المسموحة المستخرجة من الإعدادات",
                bad_value=qv,
                message="number not in grounded allowed pricing set",
            )
        )

    return GuardVerdict(passed=not violations, violations=violations)


def build_pricing_guard(root: str | None = None) -> Callable[[PieceOutput, PuzzleContext], GuardVerdict]:
    """Return a guard callable matching the signature expected by execute_with_guard_loop(...)."""

    def _guard(output: PieceOutput, context: PuzzleContext) -> GuardVerdict:
        return inspect_pricing_reply(output, context, root=root)

    return _guard


def _safe_float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _tier_rate_for_millions(millions: float, rates: dict[str, Any], rules: dict[str, Any]) -> float | None:
    flat = bool(rates.get("flat_mode"))
    small = rates.get("tier_small_50k_to_under_500k")
    mid = rates.get("tier_mid_500k_to_under_1m")
    large = rates.get("tier_large_1m_to_50m")
    mid_thr = _safe_float(rules.get("mid_threshold_millions", 0.5)) or 0.5
    large_thr = _safe_float(rules.get("large_threshold_millions", 1.0)) or 1.0

    if flat and large is not None:
        return _safe_float(large)
    if millions >= large_thr and large is not None:
        return _safe_float(large)
    if millions >= mid_thr and mid is not None:
        return _safe_float(mid)
    return _safe_float(small)


def tier_payout_grid(cfg: dict[str, Any], *, settings: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Total gross EGP across the 50K..50M grid, carrying unit_label_note for 100K/200K."""
    rates = cfg.get("rates_per_1m") or {}
    rules = cfg.get("amount_unit_rules") or {}
    reject = {str(x).upper() for x in (rules.get("reject_mid_small_labels") or [])}
    rows: list[dict[str, Any]] = []
    for label, millions in PAYOUT_GRID:
        rate = _tier_rate_for_millions(millions, rates, rules)
        rows.append(
            {
                "label": label,
                "millions": millions,
                "rate_per_1m": rate,
                "gross_amount": round(millions * rate, 2) if rate is not None else None,
                "unit_label_note": (
                    "تذكير: شرائح السوق المعتمدة هي 50K و500K و1M..50M" if label.upper() in reject else ""
                ),
            }
        )
    return rows


def validate_tier_monotonic_and_steps(
    cfg: dict[str, Any],
    *,
    settings: dict[str, Any] | None = None,
) -> GuardVerdict:
    """Check ladder order, max_tier_step_pct and monotonic totals across 50K..50M."""
    rates = cfg.get("rates_per_1m") or {}
    flat_mode = bool(rates.get("flat_mode"))
    max_step = _safe_float(((settings or {}).get("puzzle_kernel") or {}).get("max_tier_step_pct", 25.0))
    if max_step is None or max_step <= 0:
        max_step = 25.0

    small = _safe_float(rates.get("tier_small_50k_to_under_500k"))
    mid = _safe_float(rates.get("tier_mid_500k_to_under_1m"))
    large = _safe_float(rates.get("tier_large_1m_to_50m"))
    merchant = _safe_float(rates.get("merchant_sell_per_1m"))

    violations: list[GuardViolation] = []

    if not flat_mode:
        ladder = [(n, v) for n, v in (("small", small), ("mid", mid), ("large", large), ("merchant_sell", merchant)) if v is not None]
        for (na, va), (nb, vb) in zip(ladder, ladder[1:]):
            if not va < vb:
                violations.append(
                    GuardViolation(
                        violation_code=TIER_DIRECTION_REVERSED,
                        expected_hint=f"{nb} لازم يكون أكبر من {na} (ترتيب تصاعدي صارم)",
                        bad_value=vb,
                        message=f"tier ladder reversed at {na}->{nb}",
                    )
                )

        buy = [(n, v) for n, v in (("small", small), ("mid", mid), ("large", large)) if v is not None and v > 0]
        for (na, va), (nb, vb) in zip(buy, buy[1:]):
            step_pct = (vb - va) / va * 100.0
            if step_pct > max_step + 1e-9:
                violations.append(
                    GuardViolation(
                        violation_code=TIER_STEP_OVERFLOW,
                        expected_hint=f"الفجوة بين {na} و{nb} ({step_pct:.1f}%) تتجاوز الحد {max_step:.1f}%",
                        bad_value=vb,
                        message=f"tier step {na}->{nb} exceeds max_tier_step_pct",
                    )
                )

    prev_gross: float | None = None
    prev_label = ""
    for row in tier_payout_grid(cfg, settings=settings):
        gross = row["gross_amount"]
        if gross is None:
            continue
        if prev_gross is not None and gross < prev_gross - 1e-6:
            violations.append(
                GuardViolation(
                    violation_code=TOTAL_PAYOUT_NON_MONOTONIC,
                    expected_hint=f"إجمالي {row['label']} ({gross}) ماينفعش يقل عن {prev_label} ({prev_gross})",
                    bad_value=gross,
                    message="total payout dropped as quantity increased",
                )
            )
        prev_gross = gross
        prev_label = row["label"]

    return GuardVerdict(passed=not violations, violations=violations)
