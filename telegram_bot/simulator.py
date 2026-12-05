# -*- coding: utf-8 -*-
"""Smart Sales Reply Engine (FTS5 + Playbook + Persona Style + Dual LLM Failover) for Telegram Bot & Simulator."""

from __future__ import annotations

import pathlib
import re
import sqlite3
import threading
from typing import Any

from engines.entity_memory import list_active_skills_index
from engines.menu_catalog import log_pending_owner_question, lookup_menu_answer
from engines.pipeline_orchestrator import search_memory_fts
from engines.profile_dual_store import get_smart_profile, record_customer_chat_profile
from engines.store import load_settings, now_iso, read_json, resolve_cfg_path
from guards.persona_guard import (
    evaluate_reply_persona,
    filter_compliant_providers,
    format_persona_prompt_block,
    persona_config,
    record_provider_persona_outcome,
)
from guards.untrusted_fence import wrap_untrusted

_LOCKS_GUARD = threading.RLock()
_USER_LOCKS: dict[int, threading.RLock] = {}


def _get_user_lock(user_id: int) -> threading.RLock:
    with _LOCKS_GUARD:
        lock = _USER_LOCKS.get(int(user_id))
        if lock is None:
            lock = threading.RLock()
            _USER_LOCKS[int(user_id)] = lock
        return lock


def _normalize_ar(text: str) -> str:
    t = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", (text or "").strip().lower())
    return t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}))


def extract_order_slots(text: str) -> dict[str, str]:
    """Detect already-provided FC business slots so bot never asks redundant questions."""
    norm = _normalize_ar(text)
    slots: dict[str, str] = {}

    if any(k in norm for k in ("ps5", "ps4", "بلايستيشن", "سوني", "بلاي ستيشن", "الفايف")):
        slots["platform"] = "PlayStation (PS4/PS5)"
    elif any(k in norm for k in ("xbox", "اكس بوكس")):
        slots["platform"] = "Xbox"
    elif any(k in norm for k in ("pc", "بي سي", "اوريجن", "ستيم", "origin", "steam")):
        slots["platform"] = "PC"

    if any(k in norm for k in ("فوري", "سريع", "مستعجل", "ساعه", "ساعة")):
        slots["transfer_type"] = "فوري (~ساعة واحدة)"
    elif any(k in norm for k in ("عادي", "24")):
        slots["transfer_type"] = "عادي (~24 ساعة)"

    for pm_kw, pm_name in (
        ("instapay", "InstaPay"),
        ("انستاباي", "InstaPay"),
        ("انستا باي", "InstaPay"),
        ("فودافون", "Vodafone Cash"),
        ("اتصالات", "Etisalat Cash"),
        ("اورنج", "Orange Cash"),
        ("telda", "Telda"),
        ("تيلدا", "Telda"),
        ("usdt", "USDT"),
        ("بنك", "تحويل بنكي"),
    ):
        if pm_kw in norm:
            slots["payment_method"] = pm_name
            break

    from engines.pricing_calculator import parse_coin_amount_millions

    parsed_amt = parse_coin_amount_millions(norm)
    if parsed_amt.get("ok"):
        slots["amount"] = str(parsed_amt["label"])

    for tier_kw, tier_name in (("primary", "Primary Share"), ("برايمري", "Primary Share"), ("secondary", "Secondary Share"), ("سكندري", "Secondary Share"), ("full", "Full Account"), ("فول", "Full Account")):
        if tier_kw in norm:
            slots["account_tier"] = tier_name
            break

    return slots


def _open_bot_db(db_path: pathlib.Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=5000;")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS tg_conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS tg_turn_locks (
            user_id INTEGER PRIMARY KEY,
            fence_token INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        )
        """
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_tg_user ON tg_conversations(user_id, id);")
    return con


def _claim_fence_token(con: sqlite3.Connection, user_id: int) -> int:
    ts = now_iso()
    con.execute(
        """
        INSERT INTO tg_turn_locks(user_id, fence_token, updated_at) VALUES (?, 1, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            fence_token = tg_turn_locks.fence_token + 1,
            updated_at = excluded.updated_at
        """,
        (int(user_id), ts),
    )
    row = con.execute("SELECT fence_token FROM tg_turn_locks WHERE user_id = ?", (int(user_id),)).fetchone()
    return int(row[0]) if row else 1


def _is_fence_valid(con: sqlite3.Connection, user_id: int, token: int) -> bool:
    row = con.execute("SELECT fence_token FROM tg_turn_locks WHERE user_id = ?", (int(user_id),)).fetchone()
    return bool(row and int(row[0]) == int(token))


def _safe_fts_query(text: str) -> str:
    tokens = re.findall(r"[\w\u0621-\u064A]{3,}", text or "")
    cleaned = [t for t in tokens[:4] if t.lower() not in {"عايز", "محتاج", "السلام", "عليكم", "لو", "سمحت"}]
    return " OR ".join(cleaned) if cleaned else "كوينز"


_BUY_STRONG_KW = (
    "اشتري",
    "أشتري",
    "هشتري",
    "شراء",
    "بشتري",
    "اشحن",
    "هشحن",
    "شحن كوينز",
    "عايز اشتري",
    "عاوز اشتري",
    "عايز كوينز",
    "عاوز كوينز",
    "محتاج كوينز",
)
_SELL_STRONG_KW = (
    "ابيع",
    "أبيع",
    "ببيع",
    "هبيع",
    "هبيعلك",
    "ابيعهم",
    "هبيعهم",
    "بيع كوينز",
    "للبيع",
    "عايز ابيع",
    "عاوز ابيع",
    "عندي كوينز",
    "عندى كوينز",
    "معايا كوينز",
    "تشتري",
    "بتاخدوا",
    "تاخدهم",
    "تاخدوهم",
    "اصرفهم",
    "اخلص فيهم",
)
_PRICE_INQUIRY_KW = (
    "بكام",
    "بكم",
    "كام السعر",
    "كم السعر",
    "السعر كم",
    "سعر",
    "اسعار",
    "الاسعار",
    "عامل كام",
    "عامل كم",
    "عامله كام",
    "يعمل كام",
    "يعمل كم",
    "يعملوا كام",
    "تمن",
    "ثمن",
)
_ACCOUNT_STRONG_KW = (
    "اكونت",
    "اكونتات",
    "أكونت",
    "حسابات",
    "اشتراك",
    "اشتراكات",
    "مشترك",
    "برايمري",
    "سكندري",
    "فول",
    "primary",
    "secondary",
    "full account",
    "تضمين",
    "بلس",
    "ps plus",
)

_NEGATED_BUY_SELL_RE = re.compile(
    r"\b(?:مش|ما|لا|بلاش|بطلت)\s+(?:عايز\s+|عاوز\s+|محتاج\s+|بفكر\s+|ناوي\s+)?(?:اشتري|شراء|بشتري|اشحن|ابيع|هبيع|ببيع|ابيعهم|بيع)\b"
)
_SELL_COINS_CONTEXT_RE = re.compile(
    r"(?:\b(?:معايا|عندي|قدامي)\s+[\w\s]{0,28}?(?:كوين|مليون)|\bتخلص\s+في\s+[\w\s]{0,20}?(?:كوين|مليون))"
)
_NON_COIN_DOMAIN_CUES: dict[str, tuple[str, ...]] = {
    "digital_cards_store": ("razer", "ريزر", "psn", "ايتونز", "itunes", "جوجل بلاي", "google play", "كارت", "كروت", "بطاقه", "جيفت", "gift", "mtcgame"),
    "snipe_wholesale": ("سنايب", "snipe", "استوك", "ويب اب", "web app", "جمله"),
    "fut_boosting_challenges": ("فوت تشامبيونز", "رانك", "rank", "رايفلز", "رافلز", "rivals", "سكواد باتل", "squad battles", "ماتشات", "تلعبلي", "تصفيات", "sbc"),
    "account_security_recovery": ("اتسحب", "سحب الحساب", "مسحوب", "سرق", "ريكفر", "ريكفري", "recovery", "جيميل", "gmail", "اوتلوك", "outlook", "تامين", "تو ستيبس", "sign out"),
    "safety_assurance": ("بان", "تصفير", "حظر", "امان", "ضمان", "مضمون", "ضريبه", "خطر"),
    "transfer_speed": ("بياخد وقت", "قد ايه", "امتي", "مده", "الفرق بين"),
    "accounts_sharing": ("اكونت", "اكونتات", "حسابات", "برايمري", "سكندري", "فول", "primary", "secondary", "full account", "تضمين", "اشتراك", "بلس", "ps plus"),
}
_WITHDRAWAL_REASSURANCE_CUES = (
    "خلصتوا السحب",
    "سحبتوا كوين",
    "سحبتو كوين",
    "لسه ما سحبتوش",
    "السحب وصل فين",
    "الحساب اتفتح",
)
_CURRENCY_PRICE_MENTION_RE = re.compile(
    r"(?:\b\d+(?:[.,]\d+)?\s*(?:جنيه|ج\.م|egp|l\.?e\.?|دولار|\$)\b"
    r"|\bبـ?\s*\d+(?:[.,]\d+)?\s*(?:جنيه|ج)\b"
    r"|\b(?:المليون|السعر)\s+(?:بـ?\s*)?\d{2,5}\b)",
    re.IGNORECASE,
)


def _llm_reply_respects_pricing(
    reply: str,
    *,
    pricing_published: bool,
    pricing_quote: dict[str, Any] | None,
    intent: str,
) -> tuple[bool, str]:
    """Deterministic post-LLM guardrail rejecting hallucinated currency prices or contradicted grounded numbers."""
    txt = (reply or "").strip()
    if not txt:
        return False, "EMPTY_LLM_REPLY"
    if not pricing_published and _CURRENCY_PRICE_MENTION_RE.search(txt):
        return False, "UNPUBLISHED_PRICE_INVENTION"
    if (
        pricing_published
        and isinstance(pricing_quote, dict)
        and pricing_quote.get("ok")
        and pricing_quote.get("direction") in {"buy_from_merchant", "sell_to_merchant"}
        and intent in {"buy_coins", "sell_coins"}
        and _CURRENCY_PRICE_MENTION_RE.search(txt)
    ):
        allowed_vals: list[float] = []
        for fld in ("rate_per_1m", "gross_amount", "net_payout"):
            v = pricing_quote.get(fld)
            if v is not None:
                try:
                    allowed_vals.append(float(v))
                except (TypeError, ValueError):
                    pass
        if allowed_vals:
            clean_txt = re.sub(r"(?<=\d),(?=\d{3}\b)", "", txt.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")))
            quoted = [float(m.group(1)) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:جنيه|ج\.م|egp|دولار)", clean_txt, re.I)]
            if quoted and not any(any(abs(qv - av) <= 1.0 for av in allowed_vals) for qv in quoted):
                return False, "CONTRADICTED_GROUNDED_PRICE"
    return True, ""


def _match_playbook_scenario(norm_u: str, scenarios: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Disambiguate buy/sell/accounts/price_inquiry/cards/security/boosting/snipe accurately."""
    active_u = _NEGATED_BUY_SELL_RE.sub(" ", norm_u)
    has_coin_amount = bool(re.search(r"(?:\b\d+(?:\.\d+)?\s*[km]\b|\bمليون\b|\b\d+\s*الف\b)", norm_u))
    has_coin_mention = any(k in norm_u for k in ("كوين", "مليون")) or bool(re.search(r"\b\d+(?:\.\d+)?\s*[km]\b", norm_u))

    domain_hits = {
        dom: sum(1 for cue in cues if cue in norm_u)
        for dom, cues in _NON_COIN_DOMAIN_CUES.items()
    }
    has_buy_verb = any(_normalize_ar(k) in active_u for k in _BUY_STRONG_KW)
    has_sell_verb = any(_normalize_ar(k) in active_u for k in _SELL_STRONG_KW) or bool(_SELL_COINS_CONTEXT_RE.search(active_u))

    # Do not let incidental reassurance words like "مضمون / ضمان / امان" hijack an explicit buy/sell coin or account order
    incidental_safety_only = (
        domain_hits["safety_assurance"] > 0
        and (
            ((has_buy_verb or has_sell_verb) and has_coin_mention)
            or domain_hits["accounts_sharing"] > 0
        )
        and not any(k in norm_u for k in ("بان", "تصفير", "حظر", "ضريبه", "خطر", "هل الشغل", "الشغل مضمون"))
    )
    effective_safety_hits = 0 if incidental_safety_only else domain_hits["safety_assurance"]

    account_focus = (
        domain_hits["accounts_sharing"] > 0
        and not any(
            [
                domain_hits["fut_boosting_challenges"] > 0,
                domain_hits["account_security_recovery"] > 0,
                effective_safety_hits > 0,
                domain_hits["digital_cards_store"] > 0,
            ]
        )
        and not has_coin_amount
    )
    specialized_non_coin = (
        domain_hits["digital_cards_store"] > 0
        or domain_hits["snipe_wholesale"] >= 2
        or domain_hits["fut_boosting_challenges"] > 0
        or domain_hits["account_security_recovery"] > 0
        or effective_safety_hits > 0
        or domain_hits["transfer_speed"] > 0
        or account_focus
    )
    has_price_kw = any(_normalize_ar(k) in norm_u for k in _PRICE_INQUIRY_KW)
    dual_price_ask = has_price_kw and ("شراء" in norm_u and "بيع" in norm_u) and not has_coin_amount

    if any(_normalize_ar(w_kw) in norm_u for w_kw in _WITHDRAWAL_REASSURANCE_CUES) and domain_hits["account_security_recovery"] == 0:
        return {
            "intent": "order_reassurance",
            "title": "طمأنة العميل على حالة السحب والتنفيذ",
            "required_slots": [],
            "smart_reply_ar": "عينيا يا فندم حاضر هراجعلك فوراً وأشوفلك الدنيا وصلت لفين في التنفيذ وأطمنك حالاً — نورتني مكانك #سنيورة_شهد 👑",
        }

    # Explicit price question without conflicting directional order (includes 'سعر الشراء والبيع مع بعض' or generic 'السعر كام/كم النهارده؟')
    if dual_price_ask or (
        (not has_buy_verb) and (not has_sell_verb) and not specialized_non_coin and has_price_kw and not any(k in norm_u for k in ("سنايب", "snipe"))
    ):
        return {
            "intent": "price_inquiry",
            "title": "استفسار عن السعر الحالي",
            "required_slots": ["platform", "amount", "transfer_type"],
            "smart_reply_ar": (
                "نورتني مكانك #سنيورة_شهد 👑💰 عشان أأكدلك السعر المعتمد دلوقتي بالظبط بدون أي رقم تقريبي، حددلي بس:\n"
                "🔹 عايز **تشتري** ولا **تبيع** كوينز؟\n"
                "🔹 1. كونسول ولا كمبيوتر؟ 2. هل الماركت مفتوح؟ 3. كم الكمية لديك؟ (وهل التحويل عادي 24h ولا فوري 1h)"
            ),
        }

    if has_buy_verb and has_sell_verb and has_coin_mention and not specialized_non_coin:
        return {
            "intent": "needs_clarification",
            "title": "توضيح اتجاه الطلب (بيع أم شراء)",
            "required_slots": ["platform", "amount"],
            "smart_reply_ar": (
                "نورتني يا غالي في #سنيورة_شهد 👑 تحب نبدأ بطلب **شراء كوينز مننا** ولا **بيع كوينز لينا** الأول؟\n"
                "وضّحلي اتجاه الطلب عشان أحددلك السعر وخطوات التنفيذ صح بدون لخبطة."
            ),
        }

    best_sc: dict[str, Any] | None = None
    best_score = 0
    for sc in scenarios:
        intent = str(sc.get("intent") or "")
        kws = [k for k in sc.get("keywords", []) if k]
        strong = [k for k in sc.get("strong_keywords", []) if k]
        if intent == "sell_coins":
            kws = [k for k in kws if k not in {"بكام", "المليون"}]
            strong = list(dict.fromkeys([*strong, *_SELL_STRONG_KW]))
        elif intent == "buy_coins":
            strong = list(dict.fromkeys([*strong, *_BUY_STRONG_KW]))
        elif intent == "accounts_sharing":
            strong = list(dict.fromkeys([*strong, *_ACCOUNT_STRONG_KW]))

        target_text = active_u if intent in {"buy_coins", "sell_coins"} else norm_u
        score = sum(1 for kw in kws if _normalize_ar(kw) in target_text)
        score += sum(3 for kw in strong if _normalize_ar(kw) in target_text)

        # Boost specialized intents when their domain-specific Egyptian cues appear
        dom_score = effective_safety_hits if intent == "safety_assurance" else domain_hits.get(intent, 0)
        if dom_score > 0:
            score += dom_score * 4

        if intent == "buy_coins":
            if has_buy_verb and has_coin_mention and not specialized_non_coin:
                score += 5
            elif not has_coin_mention or specialized_non_coin:
                score = max(0, score - 8)
        elif intent == "sell_coins":
            if has_sell_verb and has_coin_mention and not account_focus and domain_hits["snipe_wholesale"] < 2 and not domain_hits["digital_cards_store"]:
                score += 5
            elif not has_coin_mention or account_focus or domain_hits["snipe_wholesale"] >= 2 or domain_hits["digital_cards_store"] > 0:
                score = max(0, score - 8)
        elif intent == "accounts_sharing":
            if account_focus:
                score += 6
            # Prevent bare 'اكونت / حساب' from stealing boosting, account recovery, safety, or gift card queries
            if (
                domain_hits["fut_boosting_challenges"] > 0
                or domain_hits["account_security_recovery"] > 0
                or effective_safety_hits > 0
                or domain_hits["digital_cards_store"] > 0
            ) and not any(t in norm_u for t in ("برايمري", "سكندري", "فول", "primary", "secondary", "full", "تضمين", "اشتراك", "اكونت")):
                score = max(0, score - 4)

        if score > best_score:
            best_score = score
            best_sc = sc
    return best_sc


def _extract_likes_dislikes(text: str) -> tuple[list[str], list[str]]:
    from engines.profile_dual_store import _strip_hard_secrets

    raw = " ".join((text or "").split())
    likes: list[str] = []
    dislikes: list[str] = []
    stop_pat = r"(?=\s*(?:[،.\n!?؟]|و?(?:بكره|أكره|اكره|ما\s*بحبش|مش\s*بحب|لا\s*أحب|لا\s*احب|اتضايق|بتضايق|بحب|أحب|احب|يفضل)|$))"
    for m in re.finditer(rf"(?<!مش\s)(?<!ما\s)(?<!لا\s)(?:بحب|احب|أحب|يفضل|بفضل)\s+(.{{2,40}}?){stop_pat}", raw):
        val = _strip_hard_secrets(m.group(1).strip())
        if val and val not in likes:
            likes.append(val)
    for m in re.finditer(rf"(?:بكره|أكره|اكره|ما\s*بحبش|مش\s*بحب|لا\s*أحب|لا\s*احب|اتضايق\s*من|بتضايق\s*من)\s+(.{{2,40}}?){stop_pat}", raw):
        val = _strip_hard_secrets(m.group(1).strip())
        if val and val not in dislikes:
            dislikes.append(val)
    return likes[:5], dislikes[:5]


def generate_smart_reply(
    root: str | pathlib.Path,
    *,
    user_id: int,
    user_text: str,
    use_llm: bool = True,
    persist_profile: bool = True,
) -> dict[str, Any]:
    """Produce context-aware smart Egyptian Arabic reply grounded in FTS5 + playbook + persona."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    bot_db = resolve_cfg_path(root_path, settings, "telegram_bot_db") if "telegram_bot_db" in settings.get("paths", {}) else (root_path / "state" / "telegram_bot.db")
    k_cfg = settings.get("knowledge_mining", {})
    playbook = read_json(root_path / k_cfg.get("smart_playbook_file", "archive/knowledge/smart_qa_playbook.json"), default={})
    persona = read_json(root_path / k_cfg.get("persona_style_file", "archive/knowledge/zizo_persona_style.json"), default={})

    with _get_user_lock(int(user_id)):
        con = _open_bot_db(bot_db)
        try:
            fence_tok = _claim_fence_token(con, int(user_id))
            con.execute("INSERT INTO tg_conversations(user_id, role, text, created_at) VALUES (?, 'user', ?, ?)", (int(user_id), user_text, now_iso()))
            con.commit()
            hist_rows = con.execute(
                "SELECT role, text FROM tg_conversations WHERE user_id = ? ORDER BY id DESC LIMIT 8",
                (int(user_id),),
            ).fetchall()
        finally:
            con.close()

    hist = list(reversed(hist_rows))
    combined_ctx = " ".join(r[1] for r in hist if r[0] == "user")
    slots = extract_order_slots(combined_ctx)
    uid_norm = f"tg_{int(user_id)}"
    cust_profile = get_smart_profile(root_path, uid_norm)
    if not slots.get("platform") and (cust_profile.get("platforms") or []):
        slots["platform"] = str(cust_profile["platforms"][0])
    if not slots.get("payment_method") and (cust_profile.get("payment_methods") or []):
        slots["payment_method"] = str(cust_profile["payment_methods"][0])

    # Match best playbook scenario without list-order sell_coins bias (fallback to BASE_SCENARIOS when playbook absent)
    norm_u = _normalize_ar(user_text)
    scenarios = playbook.get("scenarios", [])
    if not scenarios:
        from engines.bot_brain_builder import BASE_SCENARIOS
        scenarios = BASE_SCENARIOS
    matched_sc = _match_playbook_scenario(norm_u, scenarios)

    # Search live FTS5 memories for grounding
    fts_hits: list[dict[str, Any]] = []
    try:
        fts_hits = search_memory_fts(root_path, _safe_fts_query(user_text), limit=3, include_snippets=True)
    except Exception:
        fts_hits = []

    missing_slots = []
    if matched_sc:
        for req in matched_sc.get("required_slots", []):
            if req not in slots:
                missing_slots.append(req)

    resolved_intent = (matched_sc or {}).get("intent", "general_support")
    menu_hit = lookup_menu_answer(root_path, user_text, intent=resolved_intent)

    # Record genuinely uncovered questions for owner confirmation in both live-LLM and offline modes
    if matched_sc is None and menu_hit is None:
        log_pending_owner_question(
            root_path,
            user_id=int(user_id),
            question_text=user_text,
            detected_intent=resolved_intent,
        )

    # Pre-compute grounded pricing quote BEFORE LLM call so both live LLM & offline replies use exact owner rates
    pricing_quote: dict[str, Any] | None = None
    pricing_hint: str = "التسعير اليدوي غير منشور بعد — ممنوع ذكر أو تخمين أي سعر نقدي حالياً."
    p_live: dict[str, Any] = {"published": False}
    if resolved_intent in {"price_inquiry", "sell_coins", "buy_coins"}:
        from engines.pricing_calculator import calculate_payout, load_pricing_config

        p_live = load_pricing_config(root_path)
        if p_live.get("published"):
            pm_map = {
                "Vodafone Cash": "vodafone_cash",
                "Etisalat Cash": "other_wallets",
                "Orange Cash": "other_wallets",
                "Telda": "other_wallets",
                "تحويل بنكي": "other_wallets",
                "InstaPay": "instapay",
                "USDT": "binance_usdt",
                "Binance / USDT": "binance_usdt",
            }
            t_key = pm_map.get(slots.get("payment_method", ""), "vodafone_cash")
            if resolved_intent == "price_inquiry" and (slots.get("amount") or slots.get("platform")):
                amt_q = slots.get("amount") or "1M"
                q_buy = calculate_payout(
                    root_path,
                    amount_input=amt_q,
                    transfer_method=t_key,
                    customer_id=user_id,
                    direction="buy_from_merchant",
                )
                q_sell = calculate_payout(
                    root_path,
                    amount_input=amt_q,
                    transfer_method=t_key,
                    customer_id=user_id,
                    direction="sell_to_merchant",
                )
                if q_buy.get("ok") or q_sell.get("ok"):
                    pricing_quote = {
                        "ok": True,
                        "direction": "both",
                        "label": (q_sell.get("label") or q_buy.get("label") or amt_q),
                        "transfer_method": t_key,
                        "rate_per_1m": q_buy.get("rate_per_1m") if q_buy.get("ok") else q_sell.get("rate_per_1m"),
                        "buy_from_merchant": q_buy if q_buy.get("ok") else None,
                        "sell_to_merchant": q_sell if q_sell.get("ok") else None,
                    }
                    pricing_hint = (
                        f"الاتجاه=استفسار عام (بيع وشراء لـ {pricing_quote['label']}) | "
                        f"سعر الشراء من التاجر (بيع لك)={q_buy.get('rate_per_1m')} ({q_buy.get('gross_amount')}) | "
                        f"سعر البيع للتاجر (شراء منك)={q_sell.get('rate_per_1m')} (صافي={q_sell.get('net_payout')}) | "
                        f"الوسيلة={t_key}"
                    )
            elif slots.get("amount"):
                dir_mode = "buy_from_merchant" if resolved_intent == "buy_coins" else "sell_to_merchant"
                q_out = calculate_payout(
                    root_path,
                    amount_input=slots["amount"],
                    transfer_method=t_key,
                    customer_id=user_id,
                    direction=dir_mode,
                )
                if q_out.get("ok"):
                    pricing_quote = q_out
                    pricing_hint = (
                        f"الاتجاه={dir_mode} | الكمية={q_out['label']} | الشريحة={q_out['tier_used']} | "
                        f"سعر المليون={q_out['rate_per_1m']} | الإجمالي={q_out['gross_amount']} | "
                        f"الوسيلة={q_out['transfer_method']} | نسبة_الخصم={q_out['fee_pct']} | الصافي={q_out['net_payout']}"
                    )
            else:
                pricing_hint = "أسعار المالك المعلنة منشورة؛ اسأل العميل أولاً عن الكمية المحددة (`50K..50M`) والاتجاه (بيع/شراء) بدون تأليف."

    # Smart LLM generation via ChatGPT_Doko <-> ChatGPT_Shelby with 100% Owner Persona Guard
    reply_text = ""
    mode_used = "menu_faq" if menu_hit else "playbook_fts"
    persona_eval: dict[str, Any] = {"compliant": True, "score": 1.0, "violations": []}
    p_cfg = persona_config(settings)

    if use_llm:
        try:
            from engines.vision_router import VisionRouter

            vr = VisionRouter.from_project(root_path)
            allowed_provs = filter_compliant_providers(root_path, ["doko", "shelby"], settings=settings)
            if allowed_provs:
                slot_names_ar = {
                    "platform": "المنصة (PS4/PS5 أو Xbox أو PC)",
                    "amount": "الكمية المطلوبة",
                    "transfer_type": "نوع التحويل (فوري ~ساعة أو عادي ~24 ساعة)",
                    "payment_method": "وسيلة الدفع/الاستلام (InstaPay / Vodafone Cash / Telda / USDT)",
                    "account_tier": "نوع الحساب (Primary / Secondary / Full Account)",
                }
                missing_readable = [slot_names_ar.get(m, m) for m in missing_slots]
                fts_context = [
                    {"topic": h.get("primary_topic"), "snippet": str(h.get("snippet", ""))[:180]}
                    for h in fts_hits[:2]
                ]
                skills_idx = list_active_skills_index(root_path)[:6]
                wrapped_user = wrap_untrusted(user_text, tag_name="untrusted_customer_message")
                persona_header = format_persona_prompt_block(settings, persona_doc=persona)
                menu_hint = menu_hit.get("answer_ar", "") if menu_hit else "غير متاح مباشرة — التزم بالسيناريو والأسئلة الـ 3 الأساسية فقط"
                cust_prof_hint = (
                    {
                        "interactions": int(cust_profile.get("interactions_count", 0)),
                        "platforms": cust_profile.get("platforms") or [],
                        "payment_methods": cust_profile.get("payment_methods") or [],
                        "preferences": cust_profile.get("preferences") or [],
                        "likes": cust_profile.get("likes") or [],
                        "dislikes": cust_profile.get("dislikes") or [],
                        "vip_tier": cust_profile.get("vip_tier", "standard"),
                    }
                    if cust_profile
                    else "عميل جديد بدون بروفايل سابق"
                )
                prompt = (
                    f"{persona_header}\n"
                    f"- الأسئلة الأساسية للتأهيل عند الحاجة: {' / '.join(p_cfg['onboarding_questions'])}\n"
                    f"- التسعير الرسمي المعتمد (`pricing_live.json` — التزم بأرقامه حرفياً بدون زيادة أو نقص): {pricing_hint}\n"
                    f"- بروفايل العميل الدائم (File 2 Smart Profile): {cust_prof_hint}\n"
                    f"- التفاصيل اللي العميل حددها لحد دلوقتي: {slots or 'لسه ما حددش'}\n"
                    f"- النواقص اللي محتاج تسألي عليها فقط: {missing_readable or 'كل الأساسيات واضحة — لخّصيله الطلب وأكدي معاه التنفيذ'}\n"
                    f"- السيناريو الأقرب: {(matched_sc or {}).get('title', 'استفسار عام')}\n"
                    f"- مرجع قائمة الخدمات/FAQ المعتمد: {menu_hint}\n"
                    f"- فهرس المهارات النشطة: {skills_idx or 'قياسي'}\n"
                    f"- سياق مشابه من أرشيف الشاتات (FTS5): {fts_context or 'لا يوجد'}\n"
                    f"آخر رسائل المحادثة: {hist[-6:]}\n"
                    f"{wrapped_user}\n"
                    "اكتبي الرد مباشرة للعميل فقط بدون أي مقدمات."
                )
                tried: list[str] = []
                for prov_candidate in allowed_provs:
                    if prov_candidate in tried:
                        continue
                    llm_res = vr.ask_text_with_failover(
                        prompt,
                        preferred_provider=prov_candidate,
                        allowed_providers=[p for p in allowed_provs if p not in tried],
                    )
                    used_prov = str(llm_res.get("provider") or prov_candidate)
                    tried.append(used_prov)
                    if llm_res.get("ok") and llm_res.get("text"):
                        cand_text = str(llm_res["text"]).strip()
                        cand_eval = evaluate_reply_persona(cand_text, settings=settings, intent=resolved_intent)
                        price_ok, price_err = _llm_reply_respects_pricing(
                            cand_text,
                            pricing_published=bool(p_live.get("published")),
                            pricing_quote=pricing_quote,
                            intent=resolved_intent,
                        )
                        all_violations = list(cand_eval.get("violations") or [])
                        if not price_ok:
                            all_violations.append({"code": price_err, "detail": "LLM violated grounded pricing rule"})
                        combined_ok = bool(cand_eval["compliant"]) and price_ok
                        record_provider_persona_outcome(
                            root_path,
                            used_prov,
                            passed=combined_ok,
                            violations=all_violations,
                            settings=settings,
                        )
                        if combined_ok:
                            reply_text = cand_text
                            persona_eval = cand_eval
                            mode_used = f"llm_{used_prov}"
                            break
        except Exception:
            reply_text = ""

    if not reply_text:
        safe_default_reply = (
            f"نورتني مكانك {p_cfg['handle']} 👑\n"
            "ممكن توضحلي طلبك أكتر أو لو حابب خدمة معينة من دول:\n"
            "🔹 بيع أو شراء كوينز `EA FC` (`PS4/PS5`, `Xbox`, `PC`)\n"
            "🔹 حسابات وتضمين (`Full / Primary / Secondary / PS Plus`)\n"
            "🔹 ماتشات `FUT Champions` / كروت ستور / شغل `Snipe` والجملة\n"
            "وللبدء بسرعة ابعتلي: 1. كونسول ولا كمبيوتر؟ 2. هل الماركت مفتوح؟ 3. كم الكمية لديك؟"
        )
        if matched_sc:
            same_intent_faq = menu_hit if (menu_hit and menu_hit.get("intent") == resolved_intent) else None
            header = (same_intent_faq or {}).get("answer_ar") or matched_sc.get("smart_reply_ar", "")
            if slots:
                slot_summary = " | ".join(f"{k}: `{v}`" for k, v in slots.items())
                missing_map = {
                    "platform": "المنصة (`PS` / `Xbox` / `PC`)",
                    "amount": "الكمية (`50K..10M`)",
                    "transfer_type": "عادي `24h` ولا فوري `1h`",
                    "payment_method": "وسيلة الدفع (`InstaPay` / محافظ / `Telda` / `USDT`)",
                    "account_tier": "`Primary` / `Secondary` / `Full`",
                }
                if missing_slots:
                    need_txt = "، ".join(missing_map.get(s, s) for s in missing_slots)
                    reply_text = f"﮼تمام ✅ استلمت منك ({slot_summary})\nكمّلي بس: {need_txt} وهظبطلك الدنيا حالاً — #سنيورة_شهد 👑"
                else:
                    reply_text = f"﮼تمام ✅ كل بيانات طلبك جاهزة ({slot_summary})\nهتأكدلك من التسعير والتنفيذ المعتمد حالاً ونبدأ فوراً — نورتني مكانك #سنيورة_شهد 👑"
            else:
                reply_text = header
        elif menu_hit:
            reply_text = str(menu_hit.get("answer_ar") or "")
        else:
            reply_text = safe_default_reply

        if pricing_quote and pricing_quote.get("ok"):
            if pricing_quote.get("direction") == "both":
                qb = pricing_quote.get("buy_from_merchant") or {}
                qs = pricing_quote.get("sell_to_merchant") or {}
                buy_part = f"• لو عايز **تشتري مننا** `{pricing_quote['label']}`: سعر المليون `{qb.get('rate_per_1m')}` (الإجمالي `{qb.get('gross_amount')}`)" if qb else ""
                sell_part = (
                    f"• لو عايز **تبيع لينا** `{pricing_quote['label']}` ({qs.get('tier_used')}): سعر المليون `{qs.get('rate_per_1m')}` (الإجمالي `{qs.get('gross_amount')}`"
                    + (f"، والصافي `{qs.get('net_payout')}` بعد خصم `{qs.get('fee_pct')}%`" if qs.get("net_payout") is not None else "")
                    + ")"
                    if qs
                    else ""
                )
                details = "\n".join(x for x in (buy_part, sell_part) if x)
                reply_text = f"﮼تمام ✅ التسعير الرسمي المعتمد دلوقتي لـ `{pricing_quote['label']}`:\n{details}\nقُلي تحب ننفذ بيع ولا شراء — نورتني مكانك #سنيورة_شهد 👑"
            elif pricing_quote.get("direction") == "buy_from_merchant":
                reply_text = (
                    f"﮼تمام ✅ حسبة شراء `{pricing_quote['label']}` ({pricing_quote['tier_used']}): "
                    f"سعر المليون `{pricing_quote['rate_per_1m']}` والإجمالي المعتمد `{pricing_quote['gross_amount']}` "
                    f"عبر `{pricing_quote['transfer_method']}` — نورتني مكانك #سنيورة_شهد 👑"
                )
            elif pricing_quote.get("net_payout") is not None:
                reply_text = (
                    f"﮼تمام ✅ الحسبة المعتمدة لـ `{pricing_quote['label']}` ({pricing_quote['tier_used']}): "
                    f"الإجمالي `{pricing_quote['gross_amount']}` قبل خصم `{pricing_quote['fee_pct']}%` "
                    f"والصافي `{pricing_quote['net_payout']}` عبر `{pricing_quote['transfer_method']}` — نورتني مكانك #سنيورة_شهد 👑"
                )
            else:
                reply_text = (
                    f"﮼تمام ✅ الحسبة المبدئية لـ `{pricing_quote['label']}` ({pricing_quote['tier_used']}): "
                    f"الإجمالي `{pricing_quote['gross_amount']}` (قبل خصم وسيلة `{pricing_quote['transfer_method']}` "
                    "اللي لسه نسبة خصمها قيد المراجعة النهائية) — نورتني مكانك #سنيورة_شهد 👑"
                )
        elif resolved_intent == "price_inquiry" and not slots.get("platform") and not slots.get("amount"):
            reply_text = (
                "نورتني مكانك #سنيورة_شهد 👑\n"
                "عشان أقولك السعر المظبوط النهارده، قولي الأول: منصتك إيه (`PS4/PS5` أو `Xbox` أو `PC`) "
                "وعايز تبيع ولا تشتري وكم الكمية (`50K..50M`)؟"
            )

        if "السلام عليكم" in (user_text or "") and "وعليكم" not in reply_text and "عليكم السلام" not in reply_text:
            reply_text = f"وعليكم السلام ورحمة الله وبركاته! {reply_text}"

        persona_eval = evaluate_reply_persona(reply_text, settings=settings, intent=resolved_intent)
        if not persona_eval["compliant"]:
            reply_text = safe_default_reply
            mode_used = "safe_persona_fallback"
            persona_eval = evaluate_reply_persona(reply_text, settings=settings, intent=resolved_intent)

    with _get_user_lock(int(user_id)):
        con = _open_bot_db(bot_db)
        try:
            stale_turn = not _is_fence_valid(con, int(user_id), fence_tok)
            if not stale_turn:
                con.execute("INSERT INTO tg_conversations(user_id, role, text, created_at) VALUES (?, 'assistant', ?, ?)", (int(user_id), reply_text, now_iso()))
                con.commit()
        finally:
            con.close()

    profile_summary: dict[str, Any] = {
        "profile_key": uid_norm,
        "interactions_count": int(cust_profile.get("interactions_count", 0)),
        "platforms": list(cust_profile.get("platforms") or []),
        "payment_methods": list(cust_profile.get("payment_methods") or []),
        "preferences": list(cust_profile.get("preferences") or []),
        "likes": list(cust_profile.get("likes") or []),
        "dislikes": list(cust_profile.get("dislikes") or []),
    }
    if persist_profile:
        likes_found, dislikes_found = _extract_likes_dislikes(user_text)
        updated_prof = record_customer_chat_profile(
            root_path,
            user_id=user_id,
            user_text=user_text,
            slots=slots,
            intent=resolved_intent,
            likes=likes_found or None,
            dislikes=dislikes_found or None,
        )
        profile_summary = {
            "profile_key": updated_prof.get("profile_key", uid_norm),
            "interactions_count": int(updated_prof.get("interactions_count", 1)),
            "platforms": list(updated_prof.get("platforms") or []),
            "payment_methods": list(updated_prof.get("payment_methods") or []),
            "preferences": list(updated_prof.get("preferences") or []),
            "likes": list(updated_prof.get("likes") or []),
            "dislikes": list(updated_prof.get("dislikes") or []),
        }

    return {
        "reply": reply_text,
        "intent": resolved_intent,
        "slots": slots,
        "missing_slots": missing_slots,
        "fts_hits_count": len(fts_hits),
        "mode": mode_used,
        "pricing_quote": pricing_quote,
        "profile_summary": profile_summary,
        "persona_score": persona_eval.get("score", 1.0),
        "persona_compliant": persona_eval.get("compliant", True),
        "fence_token": fence_tok,
        "stale_turn": stale_turn,
    }
