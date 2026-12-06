# -*- coding: utf-8 -*-
"""Context + intent brain: deterministic intent classes, per-actor memory (SQLite) and role-isolated context cards."""

from __future__ import annotations

import datetime
import pathlib
import re
import sqlite3
from typing import Any

from engines.puzzle_kernel import hookimpl
from engines.store import load_settings, now_iso, read_json, resolve_cfg_path

OWNER_ROLES = ("owner", "delegate")
OWNER_INTENTS = ("har_reverse_engineer", "script_automation", "pricing_update", "tool_research", "status_or_audit", "followup_123", "owner_general")
CUSTOMER_INTENTS = ("sell_coins", "buy_coins", "price_inquiry", "objection", "payment_method", "greeting", "handoff_or_unknown")
CUSTOMER_FORBIDDEN_TERMS = ("scripts/", "tools_catalog", "har", "organizer_status", "owner_reply_audit", "session_context", ".ps1")

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS actor_state (
    actor_id TEXT PRIMARY KEY, role TEXT NOT NULL, last_intent TEXT NOT NULL,
    last_note TEXT NOT NULL DEFAULT '', interactions INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS actor_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT, actor_id TEXT NOT NULL, role TEXT NOT NULL,
    intent TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ah_actor ON actor_history(actor_id, id);
"""

_OWNER_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("followup_123", re.compile(r"^\s*(?:[123]|[١٢٣])(?:\s*(?:[-,/و]|\s)\s*(?:[123]|[١٢٣]))*\s*$")),
    ("har_reverse_engineer", re.compile(r"\bhar\b|\.har|reverse|هندسة عكسية|devtools|network tab", re.I)),
    ("script_automation", re.compile(r"سكريبت|script|\.ps1|powershell|اوتوميشن|أتمتة|automation|cron|scheduler", re.I)),
    ("pricing_update", re.compile(r"سعر|اسعار|أسعار|تسعير|pricing|price|set-pricing|publish|نشر السعر", re.I)),
    ("tool_research", re.compile(r"ادوات|أدوات|tool|github|reddit|hacker news|بدائل|مكتبة|library", re.I)),
    ("status_or_audit", re.compile(r"حالة|status|audit|تدقيق|مراجعة|verify|تقرير|progress|فين وصلنا|organizer", re.I)),
)
_CUSTOMER_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("payment_method", re.compile(r"فودافون|كاش|انستا|instapay|فوري|تحويل|محفظة|ادفع|أدفع|الدفع|payment|vodafone", re.I)),
    ("objection", re.compile(r"غالي|نصب|نصاب|مش مضمون|مش واثق|ضمان|خايف|مش هينفع|اغلى|أغلى|خوف", re.I)),
    ("sell_coins", re.compile(r"(عايز|عاوز|حابب|ممكن)\s+(ابيع|أبيع)|ابيع|أبيع|هبيع|بيع كوينز|تشتروا|بتشتروا|sell", re.I)),
    ("buy_coins", re.compile(r"(عايز|عاوز|حابب|ممكن)\s+(اشتري|أشتري)|اشتري|أشتري|هشتري|شراء كوينز|بتبيعوا|تبيعوا|buy", re.I)),
    ("price_inquiry", re.compile(r"بكام|بكم|كام|سعر|اسعار|أسعار|السعر|price|rate|المليون", re.I)),
    ("greeting", re.compile(r"^\s*(سلام|السلام|اهلا|أهلا|هاي|هلا|صباح|مساء|hi|hello|hey|ازيك|إزيك|عامل ايه)", re.I)),
)


def classify_intent_deterministic(text: str, *, role: str = "customer") -> str:
    """Rule-based intent class; owner/delegate and customer vocabularies never mix."""
    msg = str(text or "").strip()
    if role in OWNER_ROLES:
        for intent, rx in _OWNER_RULES:
            if rx.search(msg):
                return intent
        return "owner_general"
    for intent, rx in _CUSTOMER_RULES:
        if rx.search(msg):
            return intent
    return "handoff_or_unknown"


def _db_path(root: str | pathlib.Path) -> pathlib.Path:
    return pathlib.Path(root).resolve() / "state" / "context_brain.db"


def _connect(root: str | pathlib.Path) -> sqlite3.Connection:
    dbp = _db_path(root)
    dbp.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(dbp), timeout=15.0)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=15000;")
    con.executescript(_SCHEMA_SQL)
    return con


def record_context_interaction(root: str | pathlib.Path, *, actor_id: str, role: str, intent: str, note: str = "") -> dict[str, Any]:
    """Persist actor state + append history row in state/context_brain.db (gitignored via state/*.db)."""
    aid, ts = str(actor_id or "").strip(), now_iso()
    if not aid:
        raise ValueError("actor_id is required")
    con = _connect(root)
    try:
        con.execute("INSERT INTO actor_history(actor_id, role, intent, note, created_at) VALUES (?,?,?,?,?)", (aid, role, intent, note[:400], ts))
        con.execute(
            "INSERT INTO actor_state(actor_id, role, last_intent, last_note, interactions, updated_at) VALUES (?,?,?,?,1,?) "
            "ON CONFLICT(actor_id) DO UPDATE SET role=excluded.role, last_intent=excluded.last_intent, "
            "last_note=excluded.last_note, interactions=actor_state.interactions+1, updated_at=excluded.updated_at",
            (aid, role, intent, note[:400], ts),
        )
        con.commit()
        row = con.execute("SELECT interactions FROM actor_state WHERE actor_id=?", (aid,)).fetchone()
    finally:
        con.close()
    return {"actor_id": aid, "role": role, "intent": intent, "interactions": int(row["interactions"]), "updated_at": ts}


def _actor_memory(root: str | pathlib.Path, actor_id: str, limit: int = 5) -> dict[str, Any]:
    if not _db_path(root).is_file():
        return {"last_intent": "", "last_note": "", "interactions": 0, "recent": []}
    con = _connect(root)
    try:
        st = con.execute("SELECT last_intent, last_note, interactions FROM actor_state WHERE actor_id=?", (actor_id,)).fetchone()
        hist = con.execute("SELECT intent, note, created_at FROM actor_history WHERE actor_id=? ORDER BY id DESC LIMIT ?", (actor_id, limit)).fetchall()
    finally:
        con.close()
    return {
        "last_intent": st["last_intent"] if st else "",
        "last_note": st["last_note"] if st else "",
        "interactions": int(st["interactions"]) if st else 0,
        "recent": [dict(r) for r in hist],
    }


def _knowledge(root_path: pathlib.Path, settings: dict[str, Any], key: str, default_rel: str) -> dict[str, Any]:
    rel = settings.get("knowledge_mining", {}).get(key, default_rel)
    doc = read_json(root_path / rel, default={})
    return doc if isinstance(doc, dict) else {}


def _pricing_published(root_path: pathlib.Path) -> bool:
    try:
        from engines.pricing_calculator import load_pricing_config

        return bool(load_pricing_config(root_path).get("published"))
    except Exception:
        return False


def _owner_directive(intent: str) -> str:
    return {
        "followup_123": "المالك بيرد على اختيارات 1-2-3 السابقة: نفّذ الاختيار المحدد فوراً بدون إعادة السؤال.",
        "har_reverse_engineer": "المالك عايز هندسة عكسية لملف HAR: استخرج الـ endpoints والهيدرز مباشرة.",
        "script_automation": "المالك عايز سكريبت/أتمتة: اكتب أو عدّل السكريبت في scripts/ وشغّله من PowerShell خارجي.",
        "pricing_update": "المالك عايز تحديث تسعير: استخدم set-pricing ولا تنشر إلا بأمر صريح.",
        "tool_research": "المالك عايز بحث أدوات: بحث حي GitHub/Reddit/HN مع المجاني والمفتوح والمدفوع.",
        "status_or_audit": "المالك عايز حالة/تدقيق: اعرض organizer_status والأدوات والاختبارات بأرقام.",
    }.get(intent, "أمر عام من المالك: نفّذ مباشرة بلا أسئلة بديهية.")


def _owner_card(root_path: pathlib.Path, settings: dict[str, Any], actor_id: str, intent: str) -> dict[str, Any]:
    from engines.entity_memory import list_active_skills_index

    org = read_json(root_path / "state" / "organizer_status.json", default={}) or {}
    tools = read_json(resolve_cfg_path(root_path, settings, "tools_json") if "tools_json" in settings.get("paths", {}) else root_path / "state" / "tools_catalog.json", default={}) or {}
    sess = _knowledge(root_path, settings, "session_context_file", "archive/knowledge/session_context_schema.json")
    audit = _knowledge(root_path, settings, "owner_reply_audit_file", "archive/knowledge/owner_reply_audit.json")
    hist = _knowledge(root_path, settings, "pricing_history_file", "archive/knowledge/pricing_history.json")
    return {
        "directive": _owner_directive(intent),
        "organizer": {k: org.get(k) for k in ("state", "pid", "last_seq_num", "updated_at", "eta_minutes")},
        "tools_count": len(tools.get("tools") or []),
        "pricing_published": _pricing_published(root_path),
        "scripts": sorted(p.name for p in (root_path / "scripts").glob("*.ps1")),
        "active_skills": list_active_skills_index(root_path),
        "knowledge": {
            "active_sessions": len(sess.get("active_sessions") or []),
            "owner_audits": len(audit.get("audits") or []),
            "owner_messages": audit.get("total_owner_messages", 0),
            "pricing_records": len(hist.get("records") or []),
        },
        "memory": _actor_memory(root_path, actor_id),
    }


def _scrub_customer_forbidden_terms(value: Any) -> Any:
    """Scrub accidental ops terms from customer-owned profile/facts/memory payloads only."""
    if isinstance(value, str):
        cleaned = value
        for term in CUSTOMER_FORBIDDEN_TERMS:
            cleaned = re.sub(re.escape(str(term)), "[REDACTED_CUSTOMER_TERM]", cleaned, flags=re.I)
        return cleaned
    if isinstance(value, dict):
        return {k: _scrub_customer_forbidden_terms(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub_customer_forbidden_terms(v) for v in value]
    if isinstance(value, tuple):
        return tuple(_scrub_customer_forbidden_terms(v) for v in value)
    return value


def _customer_card(root_path: pathlib.Path, settings: dict[str, Any], actor_id: str, intent: str, message: str, as_of: str | None) -> dict[str, Any]:
    from engines.bitemporal_memory import get_fact_as_of
    from engines.menu_catalog import lookup_menu_answer

    profile: dict[str, Any] = {}
    try:
        from engines.profile_dual_store import get_smart_profile

        raw = get_smart_profile(root_path, actor_id) or {}
        _RICH_FIELDS = (
            "profile_key", "role_classification", "platforms", "payment_methods",
            "vip_tier", "interactions_count", "summary_ar",
            "whatsapp_nicknames", "game_accounts", "linked_friends",
            "linked_suppliers", "preferred_tone", "known_summary_ar",
            "likes", "dislikes", "preferences",
        )
        profile = {k: raw[k] for k in _RICH_FIELDS if k in raw}
    except Exception:
        profile = {}
    ent = (_knowledge(root_path, settings, "entity_memories_file", "archive/knowledge/entity_memories.json").get("entities") or {}).get(actor_id) or {}
    facts = [i.get("fact") for cat in ("about", "preferences") for i in (ent.get(cat) or []) if i.get("confidence") not in (None, "archived")]
    try:
        fact = get_fact_as_of(root_path, entity_id=actor_id, fact_domain="price_snapshot", fact_key="last_quote", as_of=as_of or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    except Exception:
        fact = None
    playbook = _knowledge(root_path, settings, "smart_playbook_file", "archive/knowledge/smart_qa_playbook.json")
    persona = _knowledge(root_path, settings, "persona_style_file", "archive/knowledge/zizo_persona_style.json")
    return {
        "speaker": persona.get("handle") or "#سنيورة_شهد",
        "profile": _scrub_customer_forbidden_terms(profile),
        "safe_facts": _scrub_customer_forbidden_terms(facts[:8]),
        "fact_as_of": fact,
        "menu_answer": lookup_menu_answer(root_path, message, intent=intent) if message else None,
        "pricing_published": _pricing_published(root_path),
        "persona_rules": {
            "core_principles": list(persona.get("core_principles") or [])[:6],
            "forbidden_phrases": list(persona.get("forbidden_reply_phrases") or [])[:10],
            "top_faq_patterns": list(playbook.get("faq_top_patterns") or [])[:5],
        },
        "memory": _scrub_customer_forbidden_terms(_actor_memory(root_path, actor_id, limit=3)),
    }


def build_context_card(root: str | pathlib.Path, *, actor_id: str, role: str = "customer", message: str = "", as_of: str | None = None) -> dict[str, Any]:
    """Role-isolated context card: owner/delegate see ops state; customers never see ops/owner memory."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    role = role if role in OWNER_ROLES else "customer"
    intent = classify_intent_deterministic(message, role=role)
    body = _owner_card(root_path, settings, actor_id, intent) if role in OWNER_ROLES else _customer_card(root_path, settings, actor_id, intent, message, as_of)
    card = {"actor_id": actor_id, "role": role, "intent": intent, "generated_at": now_iso(), **body}
    if role == "customer":
        blob = repr(card).lower()
        leaks = [t for t in CUSTOMER_FORBIDDEN_TERMS if (re.search(r"(?<![a-z])" + re.escape(t) + r"(?![a-z])", blob) if t.isalpha() else t in blob)]
        if leaks:
            raise RuntimeError(f"customer card leaked owner-only terms: {leaks}")
    return card


class ContextIntentPuzzlePlugin:
    """PuzzleKernel piece: fills state['context_card'] from state root/actor_id/role/message."""

    def __init__(self, root: str | pathlib.Path) -> None:
        self.root = pathlib.Path(root).resolve()

    @hookimpl
    def resolve_context(self, state: dict[str, Any]) -> dict[str, Any]:
        card = build_context_card(
            self.root,
            actor_id=str(state.get("actor_id") or "anonymous"),
            role=str(state.get("role") or "customer"),
            message=str(state.get("message") or ""),
            as_of=state.get("as_of"),
        )
        state["context_card"] = card
        state["intent"] = card["intent"]
        return card
