# -*- coding: utf-8 -*-
"""Append-only decision ledger with oldest-first revision history, snapshots, and rollback."""

from __future__ import annotations

import copy
import pathlib
from typing import Any

from engines.store import (
    atomic_write_json,
    atomic_write_text,
    load_settings,
    now_iso,
    read_json,
    resolve_cfg_path,
)


def _save_snapshot(root: pathlib.Path, settings: dict[str, Any], state: dict[str, Any], tag: str) -> str:
    snap_dir = resolve_cfg_path(root, settings, "snapshots_dir")
    snap_dir.mkdir(parents=True, exist_ok=True)
    safe_ts = now_iso().replace(":", "-").replace("+", "_")
    snap_path = snap_dir / f"decisions_{safe_ts}_{tag}.json"
    atomic_write_json(snap_path, state)
    return str(snap_path)


def _load_state(root: str | pathlib.Path) -> tuple[dict[str, Any], pathlib.Path, pathlib.Path, dict[str, Any]]:
    settings = load_settings(root)
    json_path = resolve_cfg_path(root, settings, "decisions_json")
    md_path = resolve_cfg_path(root, settings, "decisions_md")
    state = read_json(
        json_path,
        default={"schema_version": "1.0", "updated_at": "", "decisions": []},
    )
    return settings, json_path, md_path, state


def _find_decision(state: dict[str, Any], decision_id: str) -> dict[str, Any]:
    for dec in state.get("decisions", []):
        if dec.get("decision_id") == decision_id:
            return dec
    raise KeyError(f"Unknown decision_id: {decision_id}")


def render_decisions_markdown(state: dict[str, Any]) -> str:
    """Render active decisions and oldest-first revision chains cleanly for RTL reading."""
    decisions = state.get("decisions", [])
    lines = [
        "# سجل القرارات والتعديلات التاريخي (`DECISIONS_HISTORY`)",
        "",
        "> **القانون الصارم:** كل قرار جديد أو معدل بيتسجل كإصدار جديد؛ **الأقدم فوق والأجدد تحته**، ومفيش أي قرار قديم بيتمسح نهائياً — عشان تقدر ترجع لأي نسخة في أي لحظة.",
        f"> عدد القرارات: **{len(decisions)}** | آخر تحديث: `{state.get('updated_at', '-')}`",
        "",
        "---",
        "",
        "## 🎯 القرارات الفعّالة حالياً (الخلاصة الحية للوكلاء)",
        "",
    ]

    for dec in decisions:
        did = dec["decision_id"]
        title = dec["title"]
        ver = dec["current_version"]
        status = dec["status"]
        lines.append(f"- **`{did}` — {title}** (الحالة: `{status}` | الإصدار الحالي: `v{ver}`)")
        for item in dec.get("active_items", []):
            lines.append(f"  - {item}")

    lines.extend(["", "---", "", "## 📜 التسلسل التاريخي الكامل لكل قرار (الأقدم فوق ← الأحدث تحت)", ""])

    for dec in decisions:
        did = dec["decision_id"]
        title = dec["title"]
        lines.append(f"### `{did}` — {title}")
        lines.append("")
        for rev in dec.get("history", []):
            v = rev["version"]
            ts = rev["timestamp"]
            act = rev["action"]
            note = rev.get("reason", "")
            badge = "✅ فعّال حالياً" if v == dec["current_version"] else "📦 نسخة تاريخية (باك أب)"
            lines.append(f"- **الإصدار `v{v}`** [{badge}] — `{ts}` (`{act}`)")
            if note:
                lines.append(f"  - السبب/التوضيح: {note}")
            if rev.get("added"):
                lines.append(f"  - ➕ تمت إضافة: {', '.join(str(x) for x in rev['added'])}")
            if rev.get("removed"):
                lines.append(f"  - ➖ تم استبعاد: {', '.join(str(x) for x in rev['removed'])}")
            if rev.get("restored_from"):
                lines.append(f"  - ⏪ استرجاع من الإصدار: `v{rev['restored_from']}`")
            lines.append(f"  - البنود المعتمدة في `v{v}`:")
            for item in rev.get("items", []):
                lines.append(f"    - {item}")
        lines.extend(["", "---", ""])

    return "\n".join(lines)


def _persist(
    root: str | pathlib.Path,
    settings: dict[str, Any],
    json_path: pathlib.Path,
    md_path: pathlib.Path,
    state: dict[str, Any],
    snap_tag: str,
) -> str | None:
    snap = None
    if settings.get("decision_rules", {}).get("auto_snapshot_on_change", True) and json_path.is_file():
        prev_state = read_json(json_path)
        if prev_state:
            snap = _save_snapshot(pathlib.Path(root), settings, prev_state, snap_tag)
    state["updated_at"] = now_iso()
    atomic_write_json(json_path, state)
    atomic_write_text(md_path, render_decisions_markdown(state))
    return snap


def add_decision(
    root: str | pathlib.Path,
    *,
    decision_id: str,
    title: str,
    items: list[str],
    reason: str = "",
    dossier_slug: str = "",
) -> dict[str, Any]:
    """Create a new decision entry starting at version 1."""
    settings, json_path, md_path, state = _load_state(root)
    if any(d.get("decision_id") == decision_id for d in state["decisions"]):
        raise ValueError(f"Decision {decision_id} already exists; use revise_decision instead.")

    ts = now_iso()
    cleaned_items = [str(i).strip() for i in items if str(i).strip()]
    entry = {
        "decision_id": decision_id,
        "title": title.strip(),
        "dossier_slug": dossier_slug,
        "status": "ACTIVE",
        "current_version": 1,
        "active_items": list(cleaned_items),
        "history": [
            {
                "version": 1,
                "timestamp": ts,
                "action": "created",
                "reason": reason.strip(),
                "added": list(cleaned_items),
                "removed": [],
                "items": list(cleaned_items),
            }
        ],
    }
    state["decisions"].append(entry)
    snap = _persist(root, settings, json_path, md_path, state, f"{decision_id}_v1")
    return {"decision_id": decision_id, "version": 1, "snapshot": snap}


def revise_decision(
    root: str | pathlib.Path,
    *,
    decision_id: str,
    new_items: list[str],
    reason: str,
) -> dict[str, Any]:
    """Append a new revision (oldest-first) without ever deleting prior versions."""
    settings, json_path, md_path, state = _load_state(root)
    dec = _find_decision(state, decision_id)
    prev_items = dec.get("active_items", [])
    cleaned_new = [str(i).strip() for i in new_items if str(i).strip()]

    added = [i for i in cleaned_new if i not in prev_items]
    removed = [i for i in prev_items if i not in cleaned_new]
    next_ver = int(dec["current_version"]) + 1

    dec["current_version"] = next_ver
    dec["status"] = "ACTIVE"
    dec["active_items"] = list(cleaned_new)
    dec["history"].append({
        "version": next_ver,
        "timestamp": now_iso(),
        "action": "revised",
        "reason": reason.strip(),
        "added": added,
        "removed": removed,
        "items": list(cleaned_new),
    })

    snap = _persist(root, settings, json_path, md_path, state, f"{decision_id}_v{next_ver}")
    return {
        "decision_id": decision_id,
        "version": next_ver,
        "added": added,
        "removed": removed,
        "snapshot": snap,
    }


def rollback_decision(
    root: str | pathlib.Path,
    *,
    decision_id: str,
    target_version: int,
    reason: str = "",
) -> dict[str, Any]:
    """Restore an older version by appending a rollback revision (preserving full history)."""
    settings, json_path, md_path, state = _load_state(root)
    dec = _find_decision(state, decision_id)
    target_rev = next((r for r in dec["history"] if r["version"] == target_version), None)
    if target_rev is None:
        raise ValueError(f"Version v{target_version} not found for {decision_id}")

    prev_items = dec.get("active_items", [])
    restored_items = copy.deepcopy(target_rev["items"])
    next_ver = int(dec["current_version"]) + 1

    dec["current_version"] = next_ver
    dec["status"] = "ACTIVE"
    dec["active_items"] = list(restored_items)
    dec["history"].append({
        "version": next_ver,
        "timestamp": now_iso(),
        "action": "rollback",
        "restored_from": target_version,
        "reason": reason.strip() or f"استرجاع النسخة القديمة v{target_version}",
        "added": [i for i in restored_items if i not in prev_items],
        "removed": [i for i in prev_items if i not in restored_items],
        "items": list(restored_items),
    })

    snap = _persist(root, settings, json_path, md_path, state, f"{decision_id}_rb_v{next_ver}")
    return {
        "decision_id": decision_id,
        "version": next_ver,
        "restored_from": target_version,
        "active_items": restored_items,
        "snapshot": snap,
    }
