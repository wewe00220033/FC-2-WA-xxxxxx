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
            lines.append(f"- **`{item['tool_id']}` — {item['name']}** (`{item['pricing_model']}` | المصدر: `{item['source_platform']}`)")
            if item.get("url"):
                lines.append(f"  - الرابط: {item['url']}")
            lines.append(f"  - الفائدة في مشروعنا: {item['role_in_project']}")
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
) -> dict[str, Any]:
    """Add or update an external tool/reference entry atomically and sync Markdown."""
    settings = load_settings(root)
    json_path = resolve_cfg_path(root, settings, "tools_json")
    md_path = resolve_cfg_path(root, settings, "tools_md")

    state = read_json(json_path, default={"schema_version": "1.0", "updated_at": "", "tools": []})
    tools: list[dict[str, Any]] = state.get("tools", [])
    ts = now_iso()

    record = {
        "tool_id": tool_id.strip(),
        "name": name.strip(),
        "category": category.strip(),
        "pricing_model": pricing_model.strip(),
        "source_platform": source_platform.strip(),
        "url": url.strip(),
        "role_in_project": role_in_project.strip(),
        "adopt_or_replicate": adopt_or_replicate.strip(),
        "risk_note": risk_note.strip(),
        "updated_at": ts,
    }

    replaced = False
    for idx, existing in enumerate(tools):
        if existing.get("tool_id") == record["tool_id"]:
            tools[idx] = {**existing, **record}
            replaced = True
            break
    if not replaced:
        tools.append(record)

    state["tools"] = tools
    state["updated_at"] = ts
    atomic_write_json(json_path, state)
    atomic_write_text(md_path, render_tools_markdown(state))
    return {"tool_id": record["tool_id"], "replaced": replaced, "total_tools": len(tools)}
