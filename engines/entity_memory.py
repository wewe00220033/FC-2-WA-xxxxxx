# -*- coding: utf-8 -*-
"""n8n-io/nod inspired Memory (5 categories + citation + lifecycle) & Learned Skills (auto-demotion) engine."""

from __future__ import annotations

import hashlib
import pathlib
import re
from typing import Any

from engines.store import atomic_write_json, atomic_write_text, load_settings, now_iso, read_json

DEFAULT_CATEGORIES = ("about", "preferences", "people", "routines", "lessons")
DEFAULT_CONFIDENCE = ("tentative", "observed", "stated", "archived")


def _redact_text(text: str) -> str:
    cleaned = re.sub(r"\b[23]\d{13}\b", "[REDACTED_NATIONAL_ID]", text or "")
    cleaned = re.sub(r"\b\d{8,11}:AA[A-Za-z0-9_-]{25,}\b", "[REDACTED_TOKEN]", cleaned)
    cleaned = re.sub(r"\b(?:gh[pousr]_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9_-]{8,})\b", "[REDACTED_SECRET]", cleaned)
    return cleaned.strip()


def _fact_digest(entity_key: str, category: str, fact_text: str) -> str:
    norm = re.sub(r"\s+", " ", fact_text.strip().lower())
    return hashlib.sha256(f"{entity_key}|{category}|{norm}".encode("utf-8")).hexdigest()[:16]


def _nod_cfg(settings: dict[str, Any]) -> dict[str, Any]:
    return settings.get("nod_architecture", {}) if isinstance(settings, dict) else {}


def _mem_path(root_path: pathlib.Path, settings: dict[str, Any]) -> pathlib.Path:
    rel = settings.get("knowledge_mining", {}).get("entity_memories_file", "archive/knowledge/entity_memories.json")
    return root_path / rel


def _skills_paths(root_path: pathlib.Path, settings: dict[str, Any]) -> tuple[pathlib.Path, pathlib.Path]:
    km = settings.get("knowledge_mining", {})
    j_rel = km.get("learned_skills_file", "archive/knowledge/learned_skills.json")
    m_rel = km.get("learned_skills_md", "archive/knowledge/LEARNED_SKILLS.md")
    return root_path / j_rel, root_path / m_rel


def record_entity_fact(
    root: str | pathlib.Path,
    *,
    entity_key: str,
    category: str,
    fact_text: str,
    source_seq: int,
    source_quote: str,
    source_msg_id: int = 0,
    confidence: str = "tentative",
) -> dict[str, Any]:
    """
    Record an entity memory fact enforcing Nod provenance rules:
    - Must belong to one of the 5 structured categories (about/preferences/people/routines/lessons).
    - Must cite source_seq (or source_msg_id) and a bounded verbatim quote (<= max_quote_chars).
    - Corroborated facts promote tentative -> observed; contradictions archive rather than delete.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    ncfg = _nod_cfg(settings)
    allowed_cats = tuple(ncfg.get("memory_categories", DEFAULT_CATEGORIES))
    allowed_conf = tuple(ncfg.get("confidence_levels", DEFAULT_CONFIDENCE))
    max_q = int(ncfg.get("max_quote_chars", 400))

    if category not in allowed_cats:
        raise ValueError(f"Invalid memory category '{category}'. Allowed: {allowed_cats}")
    if confidence not in allowed_conf:
        raise ValueError(f"Invalid confidence '{confidence}'. Allowed: {allowed_conf}")

    quote_clean = _redact_text(source_quote)[:max_q]
    fact_clean = _redact_text(fact_text)
    if not fact_clean or not quote_clean or (int(source_seq) <= 0 and int(source_msg_id) <= 0):
        raise ValueError("Nod provenance rule: non-empty fact_text, source_quote, and source_seq/source_msg_id required.")

    path = _mem_path(root_path, settings)
    state = read_json(path, default={"schema_version": "1.0", "updated_at": "", "entities": {}})
    entities = state.setdefault("entities", {})
    ent = entities.setdefault(
        entity_key,
        {c: [] for c in allowed_cats},
    )
    for c in allowed_cats:
        ent.setdefault(c, [])

    digest = _fact_digest(entity_key, category, fact_clean)
    ts = now_iso()
    bucket: list[dict[str, Any]] = ent[category]

    for item in bucket:
        if item.get("digest") == digest and item.get("confidence") != "archived":
            item["observations"] = int(item.get("observations", 1)) + 1
            item["last_seen_at"] = ts
            if item["observations"] >= 2 and item.get("confidence") == "tentative":
                item["confidence"] = "observed"
            if confidence == "stated":
                item["confidence"] = "stated"
            state["updated_at"] = ts
            atomic_write_json(path, state)
            return {"action": "corroborated", "digest": digest, "confidence": item["confidence"], "observations": item["observations"]}

    entry = {
        "digest": digest,
        "fact": fact_clean,
        "confidence": confidence,
        "observations": 1,
        "source_seq": int(source_seq),
        "source_msg_id": int(source_msg_id),
        "source_quote": quote_clean,
        "created_at": ts,
        "last_seen_at": ts,
    }
    bucket.append(entry)
    state["updated_at"] = ts
    atomic_write_json(path, state)
    return {"action": "created", "digest": digest, "confidence": confidence, "observations": 1}


def archive_entity_fact(root: str | pathlib.Path, *, entity_key: str, digest: str, reason: str = "superseded") -> dict[str, Any]:
    """Soft-archive a superseded or contradicted fact ('Let go') without silent deletion."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    path = _mem_path(root_path, settings)
    state = read_json(path, default={"schema_version": "1.0", "updated_at": "", "entities": {}})
    ent = (state.get("entities") or {}).get(entity_key)
    if not ent:
        return {"archived": False, "reason": "entity_not_found"}

    ts = now_iso()
    for cat_items in ent.values():
        if not isinstance(cat_items, list):
            continue
        for item in cat_items:
            if item.get("digest") == digest:
                item["confidence"] = "archived"
                item["archive_reason"] = _redact_text(reason)
                item["archived_at"] = ts
                state["updated_at"] = ts
                atomic_write_json(path, state)
                return {"archived": True, "digest": digest}
    return {"archived": False, "reason": "digest_not_found"}


def consolidate_entity_memories(root: str | pathlib.Path) -> dict[str, Any]:
    """Zero-LLM background Repair & Consolidate pass: deduplicate and promote corroborated facts."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    path = _mem_path(root_path, settings)
    state = read_json(path, default={"schema_version": "1.0", "updated_at": "", "entities": {}})
    entities = state.get("entities") or {}

    promoted = 0
    deduped = 0
    total_active = 0
    for ent in entities.values():
        if not isinstance(ent, dict):
            continue
        for cat, items in ent.items():
            if not isinstance(items, list):
                continue
            seen: dict[str, dict[str, Any]] = {}
            cleaned_list: list[dict[str, Any]] = []
            for item in items:
                d = str(item.get("digest") or "")
                if not d or item.get("confidence") == "archived":
                    cleaned_list.append(item)
                    continue
                if d in seen:
                    seen[d]["observations"] = int(seen[d].get("observations", 1)) + int(item.get("observations", 1))
                    if seen[d]["observations"] >= 2 and seen[d].get("confidence") == "tentative":
                        seen[d]["confidence"] = "observed"
                        promoted += 1
                    deduped += 1
                else:
                    seen[d] = item
                    cleaned_list.append(item)
                    if item.get("observations", 1) >= 2 and item.get("confidence") == "tentative":
                        item["confidence"] = "observed"
                        promoted += 1
                    total_active += 1
            ent[cat] = cleaned_list

    state["updated_at"] = now_iso()
    atomic_write_json(path, state)
    return {"entities_count": len(entities), "active_facts": total_active, "promoted": promoted, "deduped": deduped}


def _render_learned_skills_md(state: dict[str, Any]) -> str:
    skills = state.get("skills", [])
    active = [s for s in skills if not s.get("stale")]
    stale = [s for s in skills if s.get("stale")]
    lines = [
        "# 🧠 سجل المهارات المكتسبة تلقائياً (`LEARNED_SKILLS` — نمط `n8n-io/nod`)",
        "",
        f"> إجمالي المهارات: **{len(skills)}** (فعّالة: `{len(active)}` | معطّلة تلقائياً للفشل: `{len(stale)}`) | آخر تحديث: `{state.get('updated_at', '-')}`",
        "",
        "---",
        "",
    ]
    for s in skills:
        badge = "⛔ STALE (معطلة لفشل متكرر)" if s.get("stale") else "✅ ACTIVE"
        lines.append(f"## `{s['skill_id']}` — {s['name']} [{badge}]")
        lines.append(f"- **متى تُستخدم:** {s['description']}")
        lines.append(f"- **الإحصائيات:** نجاح `{s.get('successes', 0)}` | فشل `{s.get('failures', 0)}` | إصدارات محفوظة `{len(s.get('history', []))}`")
        if s.get("steps"):
            lines.append("- **الخطوات المعتمدة:**")
            for st in s["steps"]:
                lines.append(f"  - {st}")
        if s.get("gotchas"):
            lines.append("- **مطبات تم حلها (Gotchas):**")
            for g in s["gotchas"]:
                lines.append(f"  - {g}")
        lines.extend(["", "---", ""])
    return "\n".join(lines)


def upsert_learned_skill(
    root: str | pathlib.Path,
    *,
    skill_id: str,
    name: str,
    description: str,
    steps: list[str],
    gotchas: list[str] | None = None,
) -> dict[str, Any]:
    """Save or update a procedural learned skill with secret redaction and bounded version history."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    ncfg = _nod_cfg(settings)
    max_hist = int(ncfg.get("max_skill_history", 5))
    j_path, m_path = _skills_paths(root_path, settings)

    state = read_json(j_path, default={"schema_version": "1.0", "updated_at": "", "skills": []})
    skills: list[dict[str, Any]] = state.setdefault("skills", [])
    ts = now_iso()

    clean_steps = [_redact_text(s) for s in steps if str(s).strip()]
    clean_gotchas = [_redact_text(g) for g in (gotchas or []) if str(g).strip()]
    clean_desc = _redact_text(description)
    clean_name = _redact_text(name)

    existing = next((s for s in skills if s.get("skill_id") == skill_id), None)
    if existing is not None:
        hist = existing.setdefault("history", [])
        hist.append({
            "updated_at": existing.get("updated_at", ts),
            "description": existing.get("description", ""),
            "steps": existing.get("steps", []),
        })
        existing["history"] = hist[-max_hist:]
        existing["name"] = clean_name
        existing["description"] = clean_desc
        existing["steps"] = clean_steps
        existing["gotchas"] = clean_gotchas
        existing["stale"] = False
        existing["failures"] = 0
        existing["updated_at"] = ts
        action = "updated"
    else:
        skills.append({
            "skill_id": skill_id.strip(),
            "name": clean_name,
            "description": clean_desc,
            "steps": clean_steps,
            "gotchas": clean_gotchas,
            "successes": 0,
            "failures": 0,
            "stale": False,
            "history": [],
            "created_at": ts,
            "updated_at": ts,
        })
        action = "created"

    state["updated_at"] = ts
    atomic_write_json(j_path, state)
    atomic_write_text(m_path, _render_learned_skills_md(state))
    return {"action": action, "skill_id": skill_id, "total_skills": len(skills)}


def report_skill_outcome(root: str | pathlib.Path, *, skill_id: str, success: bool) -> dict[str, Any]:
    """Track skill outcome; auto-demote to stale=True when failures >= stale_failure_threshold (2)."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    threshold = int(_nod_cfg(settings).get("stale_failure_threshold", 2))
    j_path, m_path = _skills_paths(root_path, settings)

    state = read_json(j_path, default={"schema_version": "1.0", "updated_at": "", "skills": []})
    target = next((s for s in state.get("skills", []) if s.get("skill_id") == skill_id), None)
    if target is None:
        return {"found": False, "skill_id": skill_id}

    if success:
        target["successes"] = int(target.get("successes", 0)) + 1
    else:
        target["failures"] = int(target.get("failures", 0)) + 1
        if target["failures"] >= threshold:
            target["stale"] = True

    ts = now_iso()
    target["updated_at"] = ts
    state["updated_at"] = ts
    atomic_write_json(j_path, state)
    atomic_write_text(m_path, _render_learned_skills_md(state))
    return {
        "found": True,
        "skill_id": skill_id,
        "successes": target["successes"],
        "failures": target["failures"],
        "stale": bool(target["stale"]),
    }


def list_active_skills_index(root: str | pathlib.Path) -> list[str]:
    """Progressive disclosure: return compact 1-line index of non-stale skills for prompt injection."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    j_path, _ = _skills_paths(root_path, settings)
    if not j_path.is_file():
        return []
    state = read_json(j_path, default={"skills": []})
    out: list[str] = []
    for s in state.get("skills", []):
        if not s.get("stale"):
            out.append(f"[{s.get('skill_id')}] {s.get('name')}: {s.get('description')}")
    return out
