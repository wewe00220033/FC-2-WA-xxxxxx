# -*- coding: utf-8 -*-
"""
Single Source of Truth Domain Registry (System Rules v1 — Config-Driven / Zero Hardcoding):
Reads dynamic business rules, stages, canonical payment channels & aliases, order_ops lifecycle states,
worker schedules, and drive media adapters from config/settings.json with clean fallbacks for isolated tests.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from typing import Any

from engines.store import load_settings

SYSTEM_RULES_MARKERS = ("<!-- SYSTEM_RULES_V1_START -->", "<!-- SYSTEM_RULES_V1_END -->")
SYSTEM_RULES_ENTRY_DOCS = ("AGENTS.md", "OpenCode/INDEX.md", "NEW_CHAT_HANDOFF.md")

FALLBACK_STAGES: tuple[str, ...] = (
    "discovery",
    "execution_terms",
    "pricing_confirmation",
    "account_intake",
    "execution_followup",
)
FALLBACK_DISCOVERY_SLOTS: tuple[str, ...] = ("direction", "platform", "market_open", "amount")
FALLBACK_TERMS_SLOTS: tuple[str, ...] = ("transfer_type", "payment_method")
FALLBACK_AMOUNT_RANGE: dict[str, str] = {"min_label": "50K", "max_label": "50M"}
FALLBACK_ONBOARDING_QUESTIONS: tuple[str, ...] = (
    "1. كونسول ولا كمبيوتر؟",
    "2. هل الماركت مفتوح؟",
    "3. كم الكمية لديك؟",
)
FALLBACK_PAYMENT_CHANNELS: tuple[str, ...] = (
    "InstaPay",
    "Vodafone Cash",
    "Etisalat Cash",
    "Orange Cash",
    "WE Pay",
    "Telda",
    "تحويل بنكي",
    "Binance USDT",
)
FALLBACK_PAYMENT_ALIASES: dict[str, tuple[str, ...]] = {
    "InstaPay": ("instapay", "انستاباي", "انستا باي"),
    "Vodafone Cash": ("vodafone cash", "فودافون كاش", "فودافون"),
    "Etisalat Cash": ("etisalat cash", "اتصالات كاش", "اتصالات"),
    "Orange Cash": ("orange cash", "اورنج كاش", "اورنج", "أورنج"),
    "WE Pay": ("we pay", "وي باي"),
    "Telda": ("telda", "تيلدا"),
    "تحويل بنكي": ("تحويل بنكي", "بنك", "حساب بنكي"),
    "Binance USDT": ("binance usdt", "usdt", "binance / usdt", "binance", "باينانس", "كريبتو", "يو اس دي تي", "يوسدتي"),
}
FALLBACK_PAYMENT_CALC_MAP: dict[str, str] = {
    "InstaPay": "instapay",
    "Vodafone Cash": "vodafone_cash",
    "Etisalat Cash": "other_wallets",
    "Orange Cash": "other_wallets",
    "WE Pay": "other_wallets",
    "Telda": "other_wallets",
    "تحويل بنكي": "other_wallets",
    "Binance USDT": "binance_usdt",
    "USDT": "binance_usdt",
    "Binance / USDT": "binance_usdt",
}
FALLBACK_ORDER_OPS_REPLIES: dict[str, str] = {
    "instant": "﮼تمام ✅ التحويل الفوري بيتم خلال ~ساعة واحدة بعد تأكيد السحب مباشرة — نورتني #سنيورة_شهد 👑",
    "normal": "﮼تمام ✅ التحويل العادي بيتم خلال ~24 ساعة بمجرد دور الطلب — أول ما يتحول هبعتلك الإشعار فوراً 👑",
    "followup_5m": "ها يا صديقنا، إيه الدنيا؟ بعتت حاجة ولا لسه؟ في انتظارك عشان نبدأ طلبك فوراً 👑",
    "unselected": "﮼تمام ✅ قولي بس تحب التحويل يكون فوري (~ساعة) ولا عادي (~24 ساعة) وأنا أظبطهولك — #سنيورة_شهد 👑",
}
FALLBACK_ACTIVE_STATES: tuple[str, ...] = (
    "awaiting_customer_send",
    "need_password",
    "need_codes",
    "codes_verified",
    "coins_held",
)
FALLBACK_TERMINAL_STATES: tuple[str, ...] = ("completed", "closed", "cancelled", "expired")
FALLBACK_FOLLOWUP_DUE_STATES: tuple[str, ...] = ("awaiting_customer_send", "need_password", "need_codes")
FALLBACK_WORKER_SPEC: dict[str, Any] = {
    "models_order": ["gemini-3.5-transcribe", "gemini-3.6-flash"],
    "text_batch_size": 150,
    "media_batch_size": 1,
    "quota_pause_hour_cairo": 11,
    "quota_pause_minute_cairo": 0,
}
FALLBACK_DRIVE_ADAPTERS: dict[str, dict[str, Any]] = {
    "audio": {
        "media_type": "voice",
        "msg_type": 2,
        "extensions": [".opus", ".ogg", ".mp3", ".m4a"],
        "output_fields": ["raw_text", "polished_text"],
        "processor": "gemini_audio_transcribe",
    },
    "image": {
        "media_type": "image",
        "msg_type": 1,
        "extensions": [".jpg", ".jpeg", ".png", ".webp", ".heic"],
        "output_fields": ["caption", "ocr_text", "semantic_json"],
        "processor": "gemini_vision_extract",
    },
}


def _resolve_settings(root_or_settings: str | pathlib.Path | dict[str, Any] | None) -> dict[str, Any]:
    if isinstance(root_or_settings, dict):
        return root_or_settings
    if root_or_settings is None:
        return {}
    try:
        return load_settings(pathlib.Path(root_or_settings).resolve())
    except Exception:
        return {}


def compute_section_fingerprint(payload: Any) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def get_order_flow_spec(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None) -> dict[str, Any]:
    """Load canonical order_flow stages, slots, payment channels, aliases, and range from settings."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("order_flow") if isinstance(settings.get("order_flow"), dict) else {}
    stages_list = [str(s).strip() for s in (raw.get("stages") or FALLBACK_STAGES) if str(s).strip()]
    stage_map = {idx + 1: name for idx, name in enumerate(stages_list)}
    disc_slots = [str(s).strip() for s in (raw.get("required_discovery_slots") or FALLBACK_DISCOVERY_SLOTS) if str(s).strip()]
    term_slots = [str(s).strip() for s in (raw.get("required_terms_slots") or FALLBACK_TERMS_SLOTS) if str(s).strip()]
    required_slots = [str(s).strip() for s in (raw.get("required_slots") or (disc_slots + term_slots)) if str(s).strip()]
    raw_range = raw.get("amount_range") if isinstance(raw.get("amount_range"), dict) else {}
    amount_range = {
        "min_label": str(raw_range.get("min_label") or FALLBACK_AMOUNT_RANGE["min_label"]),
        "max_label": str(raw_range.get("max_label") or FALLBACK_AMOUNT_RANGE["max_label"]),
    }
    raw_channels = [str(c).strip() for c in (raw.get("payment_channels") or FALLBACK_PAYMENT_CHANNELS) if str(c).strip()]
    aliases: dict[str, list[str]] = {}
    src_aliases = raw.get("payment_aliases") if isinstance(raw.get("payment_aliases"), dict) else FALLBACK_PAYMENT_ALIASES
    for canon in raw_channels:
        vals = list(src_aliases.get(canon) or FALLBACK_PAYMENT_ALIASES.get(canon) or [])
        aliases[canon] = [str(v).strip() for v in vals if str(v).strip()]
    calc_map = dict(FALLBACK_PAYMENT_CALC_MAP)
    if isinstance(raw.get("payment_calc_map"), dict):
        for k, v in raw["payment_calc_map"].items():
            if str(k).strip() and str(v).strip():
                calc_map[str(k).strip()] = str(v).strip()

    owner_p = settings.get("owner_persona") if isinstance(settings.get("owner_persona"), dict) else {}
    onboarding_q = [str(q).strip() for q in (owner_p.get("onboarding_questions") or FALLBACK_ONBOARDING_QUESTIONS) if str(q).strip()]
    fp_payload = {
        "stages": stages_list,
        "required_discovery_slots": disc_slots,
        "required_terms_slots": term_slots,
        "amount_range": amount_range,
        "payment_channels": raw_channels,
        "onboarding_questions": onboarding_q,
    }
    return {
        "enabled": bool(raw.get("enabled", False)),
        "shadow_mode": bool(raw.get("shadow_mode", True)),
        "stages": stages_list,
        "stage_map": stage_map,
        "required_discovery_slots": disc_slots,
        "required_terms_slots": term_slots,
        "required_slots": required_slots,
        "amount_range": amount_range,
        "payment_channels": raw_channels,
        "payment_aliases": aliases,
        "payment_calc_map": calc_map,
        "onboarding_questions": onboarding_q,
        "config_fingerprint": compute_section_fingerprint(fp_payload),
    }


def normalize_payment_channel(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None, value: str = "") -> str:
    """Resolve channel variants ('USDT', 'Binance / USDT', etc.) to the single canonical channel name."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    spec = get_order_flow_spec(root_or_settings)
    low = raw.lower()
    for canon in spec["payment_channels"]:
        if low == canon.lower():
            return canon
    for canon, alias_list in spec["payment_aliases"].items():
        if any(low == al.lower() for al in alias_list):
            return canon
    for canon, alias_list in FALLBACK_PAYMENT_ALIASES.items():
        if low == canon.lower() or any(low == al.lower() for al in alias_list):
            return canon if canon in spec["payment_channels"] else raw
    return raw


def get_payment_calc_method(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None, label: str = "") -> str | None:
    """Map canonical or alias payment channel label to pricing_calculator transfer_method key."""
    if not str(label or "").strip():
        return None
    spec = get_order_flow_spec(root_or_settings)
    canon = normalize_payment_channel(root_or_settings, label)
    cmap = spec["payment_calc_map"]
    return cmap.get(canon) or cmap.get(str(label).strip())


def get_order_ops_spec(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None) -> dict[str, Any]:
    """Load order lifecycle states and saved customer replies from settings."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("order_ops") if isinstance(settings.get("order_ops"), dict) else {}
    saved = dict(FALLBACK_ORDER_OPS_REPLIES)
    if isinstance(raw.get("saved_replies"), dict):
        for k, v in raw["saved_replies"].items():
            if str(v or "").strip():
                saved[str(k)] = str(v)
    return {
        "ea_backup_codes_url": str(raw.get("ea_backup_codes_url") or "https://myaccount.ea.com/cp-ui/security/index"),
        "active_states": tuple(str(s).strip().lower() for s in (raw.get("active_states") or FALLBACK_ACTIVE_STATES) if str(s).strip()),
        "terminal_states": tuple(str(s).strip().lower() for s in (raw.get("terminal_states") or FALLBACK_TERMINAL_STATES) if str(s).strip()),
        "followup_due_states": tuple(str(s).strip().lower() for s in (raw.get("followup_due_states") or FALLBACK_FOLLOWUP_DUE_STATES) if str(s).strip()),
        "saved_replies": saved,
    }


def get_worker_spec(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None) -> dict[str, Any]:
    """Load worker model chain, batch sizes, and Cairo wake schedule from settings."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("worker") if isinstance(settings.get("worker"), dict) else {}
    models = [str(m).strip() for m in (raw.get("models_order") or FALLBACK_WORKER_SPEC["models_order"]) if str(m).strip()]
    return {
        "models_order": models or list(FALLBACK_WORKER_SPEC["models_order"]),
        "text_batch_size": max(1, int(raw.get("text_batch_size", FALLBACK_WORKER_SPEC["text_batch_size"]))),
        "media_batch_size": max(1, int(raw.get("media_batch_size", FALLBACK_WORKER_SPEC["media_batch_size"]))),
        "quota_pause_hour_cairo": int(raw.get("quota_pause_hour_cairo", FALLBACK_WORKER_SPEC["quota_pause_hour_cairo"])),
        "quota_pause_minute_cairo": int(raw.get("quota_pause_minute_cairo", FALLBACK_WORKER_SPEC["quota_pause_minute_cairo"])),
    }


def get_drive_media_spec(
    root_or_settings: str | pathlib.Path | dict[str, Any] | None = None,
    *,
    kind: str = "audio",
) -> dict[str, Any]:
    """Return normalized Drive/Colab media adapter specification for audio (voice) or image."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("drive_media") if isinstance(settings.get("drive_media"), dict) else {}
    raw_adapters = raw.get("adapters") if isinstance(raw.get("adapters"), dict) else {}
    norm_kind = "image" if str(kind or "audio").strip().lower() in {"image", "images", "vision", "img"} else "audio"
    base = dict(FALLBACK_DRIVE_ADAPTERS[norm_kind])
    if isinstance(raw_adapters.get(norm_kind), dict):
        base.update(raw_adapters[norm_kind])
    base["kind"] = norm_kind
    return base


FALLBACK_SALES_FSM_STATES: tuple[str, ...] = (
    "greeting",
    "discovery",
    "grounded_quote",
    "objection_handling",
    "payment_selected",
    "closing_pending_verify",
    "followup_5m",
    "polite_exit",
    "human_handoff",
)


def get_sales_fsm_spec(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None) -> dict[str, Any]:
    """Load Sales Closer FSM feature flags, states, keywords, and isolated template paths."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("sales_fsm") if isinstance(settings.get("sales_fsm"), dict) else {}
    states = [str(s).strip() for s in (raw.get("states") or FALLBACK_SALES_FSM_STATES) if str(s).strip()]
    return {
        "enabled": bool(raw.get("enabled", False)),
        "shadow_mode": bool(raw.get("shadow_mode", True)),
        "schema_version": str(raw.get("schema_version") or "1.0"),
        "ttl_hours": max(1, int(raw.get("ttl_hours", 48))),
        "max_soft_cta_per_reply": max(0, int(raw.get("max_soft_cta_per_reply", 1))),
        "states": states,
        "decline_keywords": [str(x).strip() for x in (raw.get("decline_keywords") or ["لا شكرا", "مش دلوقتي", "خلاص مش عايز"]) if str(x).strip()],
        "objection_keywords": [str(x).strip() for x in (raw.get("objection_keywords") or ["غالي", "بان", "حظر", "مش مضمون"]) if str(x).strip()],
        "payment_claim_keywords": [str(x).strip() for x in (raw.get("payment_claim_keywords") or ["حولت", "حوّلت", "تم التحويل"]) if str(x).strip()],
        "commerce_master_file": str(raw.get("commerce_master_file") or "config/commerce_cashier_master.json"),
        "domain_template_file": str(raw.get("domain_template_file") or "templates/domains/fc26_coins_saynora.json"),
    }


def get_negotiation_guardrail_spec(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None) -> dict[str, Any]:
    """Load negotiation guardrail thresholds, canary prefix, and credential/payment policies."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("negotiation_guardrail") if isinstance(settings.get("negotiation_guardrail"), dict) else {}
    return {
        "on_fail_default": str(raw.get("on_fail_default") or "reject"),
        "canary_prefix": str(raw.get("canary_prefix") or "CNRY"),
        "forbid_ea_credentials_in_live_chat": bool(raw.get("forbid_ea_credentials_in_live_chat", True)),
        "require_verified_payment_before_confirm": bool(raw.get("require_verified_payment_before_confirm", True)),
        "quote_ttl_minutes": max(1, int(raw.get("quote_ttl_minutes", 15))),
        "max_soft_cta_per_reply": max(0, int(raw.get("max_soft_cta_per_reply", 1))),
    }


def get_hybrid_rag_spec(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None) -> dict[str, Any]:
    """Load hybrid RAG path and scoring weights from config/settings.json."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("hybrid_rag") if isinstance(settings.get("hybrid_rag"), dict) else {}
    return {
        "db_path": str(raw.get("db_path") or "state/rag_index.db"),
        "default_top_k": max(1, int(raw.get("default_top_k", 5))),
        "bm25_weight": float(raw.get("bm25_weight", 0.65)),
        "bitemporal_weight": float(raw.get("bitemporal_weight", 0.35)),
    }


def get_self_play_spec(root_or_settings: str | pathlib.Path | dict[str, Any] | None = None) -> dict[str, Any]:
    """Load bounded offline self-play evaluation settings."""
    settings = _resolve_settings(root_or_settings)
    raw = settings.get("self_play") if isinstance(settings.get("self_play"), dict) else {}
    return {
        "golden_dialogues_file": str(raw.get("golden_dialogues_file") or "evals/golden_dialogues.json"),
        "probes_file": str(raw.get("probes_file") or "evals/probes.jsonl"),
        "max_turns_per_episode": max(1, int(raw.get("max_turns_per_episode", 6))),
        "max_episodes_per_run": max(1, int(raw.get("max_episodes_per_run", 12))),
        "max_mb_net_budget": float(raw.get("max_mb_net_budget", 1.0)),
        "min_persona_score": float(raw.get("min_persona_score", 1.0)),
    }
