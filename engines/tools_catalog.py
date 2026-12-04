# -*- coding: utf-8 -*-
"""Dynamic external tools, OSS benchmarks, and paid-equivalent catalog engine."""

from __future__ import annotations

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


def render_tools_markdown(state: dict[str, Any]) -> str:
    """Render structured tools & benchmarks catalog into clean RTL Markdown."""
    tools = state.get("tools", [])
    lines = [
        "# كتالوج الأدوات والمشاريع المرجعية (`TOOLS_AND_REFERENCES`)",
        "",
        "> **القاعدة:** يتم تحديث هذا الدليل من نتائج البحث الفعلية في `GitHub` و`Reddit` و`Hacker News` والوثائق الرسمية — مجاني، مفتوح المصدر، ومدفوع (للمقارنة وبناء البديل).",
        f"> إجمالي الأدوات والمشاريع المسجلة: **{len(tools)}** | آخر تحديث: `{state.get('updated_at', '-')}`",
        "",
        "---",
        "",
    ]

    categories: dict[str, list[dict[str, Any]]] = {}
    for t in tools:
        categories.setdefault(t.get("category", "أخرى"), []).append(t)

    for cat_name, items in categories.items():
        lines.append(f"## 📂 {cat_name}")
        lines.append("")
        for item in items:
            tid = item.get("tool_id", "unknown")
            tname = item.get("name", tid)
            pmodel = item.get("pricing_model", "-")
            splat = item.get("source_platform", "-")
            lines.append(f"- **`{tid}` — {tname}** (`{pmodel}` | المصدر: `{splat}`)")
            if item.get("url"):
                lines.append(f"  - الرابط: {item['url']}")
            if item.get("role_in_project"):
                lines.append(f"  - الفائدة في مشروعنا: {item['role_in_project']}")
            if item.get("adopt_or_replicate"):
                lines.append(f"  - هل نقدر نسحبه / نقلده؟: {item['adopt_or_replicate']}")
            if item.get("risk_note"):
                lines.append(f"  - تحذير/قيد: {item['risk_note']}")
        lines.extend(["", "---", ""])
    return "\n".join(lines)


def upsert_tool_entry(
    root: str | pathlib.Path,
    *,
    tool_id: str,
    name: str,
    category: str,
    pricing_model: str,
    source_platform: str,
    url: str,
    role_in_project: str,
    adopt_or_replicate: str,
    risk_note: str = "",
    status: str | None = None,
    taken: list[str] | None = None,
    not_taken_yet: list[str] | None = None,
    similar_tools: list[str] | None = None,
    evidence_links: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Add or update an external tool/reference entry atomically with full v2.0 audit defaults."""
    settings = load_settings(root)
    json_path = resolve_cfg_path(root, settings, "tools_json")
    md_path = resolve_cfg_path(root, settings, "tools_md")

    state = read_json(json_path, default={"schema_version": "2.0", "updated_at": "", "tools": []})
    state["schema_version"] = state.get("schema_version") or "2.0"
    tools: list[dict[str, Any]] = state.get("tools", [])
    ts = now_iso()

    clean_url = url.strip()
    clean_source = source_platform.strip()
    clean_role = role_in_project.strip()

    record: dict[str, Any] = {
        "tool_id": tool_id.strip(),
        "name": name.strip(),
        "category": category.strip(),
        "pricing_model": pricing_model.strip(),
        "source_platform": clean_source,
        "url": clean_url,
        "role_in_project": clean_role,
        "adopt_or_replicate": adopt_or_replicate.strip(),
        "risk_note": risk_note.strip(),
        "updated_at": ts,
        "last_reviewed_at": ts,
    }
    if status is not None:
        record["status"] = status.strip()
    if taken is not None:
        record["taken"] = list(taken)
    if not_taken_yet is not None:
        record["not_taken_yet"] = list(not_taken_yet)
    if similar_tools is not None:
        record["similar_tools"] = list(similar_tools)
    if evidence_links is not None:
        record["evidence_links"] = list(evidence_links)

    replaced = False
    for idx, existing in enumerate(tools):
        if existing.get("tool_id") == record["tool_id"]:
            merged = {**existing, **record}
            merged.setdefault("status", "target")
            merged.setdefault("taken", [])
            merged.setdefault("not_taken_yet", [])
            merged.setdefault("similar_tools", [])
            if not merged.get("evidence_links") and clean_url:
                merged["evidence_links"] = [{"url": clean_url, "source": clean_source or "Reference", "note": clean_role[:120]}]
            else:
                merged.setdefault("evidence_links", [])
            tools[idx] = merged
            replaced = True
            break
    if not replaced:
        record.setdefault("status", "target")
        record.setdefault("taken", [])
        record.setdefault("not_taken_yet", [])
        record.setdefault("similar_tools", [])
        if "evidence_links" not in record:
            record["evidence_links"] = (
                [{"url": clean_url, "source": clean_source or "Reference", "note": clean_role[:120]}]
                if clean_url
                else []
            )
        tools.append(record)

    state["tools"] = tools
    state["updated_at"] = ts
    atomic_write_json(json_path, state)
    atomic_write_text(md_path, render_tools_markdown(state))
    return {"tool_id": record["tool_id"], "replaced": replaced, "total_tools": len(tools)}
