# -*- coding: utf-8 -*-
"""Dynamic External Tools Audit Engine: validates evidence, status, staleness, and syncs TOOLS_AUDIT_AND_TARGETS.md."""

from __future__ import annotations

import datetime as dt
import pathlib
import re
from typing import Any

from engines.store import atomic_write_json, atomic_write_text, load_settings, now_iso, read_json

AUTO_START = "<!-- TOOLS_AUDIT_AUTO_START -->"
AUTO_END = "<!-- TOOLS_AUDIT_AUTO_END -->"


def _parse_iso_dt(raw: str) -> dt.datetime | None:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def _render_audit_auto_block(
    *,
    catalog: dict[str, Any],
    counts: dict[str, int],
    stale: list[str],
    key_tools: list[str],
) -> str:
    tools_by_id = {str(t.get("tool_id") or ""): t for t in (catalog.get("tools") or []) if isinstance(t, dict)}
    updated_at = str(catalog.get("updated_at") or "-")
    lines = [
        AUTO_START,
        "## 🤖 الملخص الآلي لتدقيق الأدوات (`tools-audit --sync`)",
        "",
        f"- **إجمالي الأدوات المسجلة:** `{counts.get('total', 0)}` | **آخر تحديث للكتالوج:** `{updated_at}`",
        (
            f"- **التوزيع حسب الحالة:** `adopted={counts.get('adopted', 0)}` | "
            f"`partial={counts.get('partial', 0)}` | "
            f"`target={counts.get('target', 0)}` | "
            f"`deferred={counts.get('deferred', 0)}` | "
            f"`benchmark={counts.get('benchmark', 0)}`"
        ),
        f"- **أدوات تحتاج مراجعة دورية (`stale`):** `{len(stale)}` (`{', '.join(stale) if stale else 'لا يوجد'}`)",
        "- **ملخص أدلة الأدوات الرئيسية (`key_tools`):**",
    ]
    for tid in key_tools:
        t = tools_by_id.get(tid, {})
        links = [str(e.get("url") or "").strip() for e in (t.get("evidence_links") or []) if isinstance(e, dict) and str(e.get("url") or "").strip()]
        status = str(t.get("status") or "missing")
        lines.append(f"  - `{tid}` (`{status}` | `{len(links)}` روابط موثقة): {', '.join(links) if links else 'لا يوجد'}")
    lines.append(AUTO_END)
    return "\n".join(lines)


def run_tools_audit(
    root: str | pathlib.Path,
    *,
    mark_reviewed: bool = False,
    sync: bool = False,
) -> dict[str, Any]:
    """Validate tools catalog against `config/settings.json -> tools_audit` and optionally mark reviewed / sync Markdown."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    cfg = settings.get("tools_audit")
    if not isinstance(cfg, dict) or not cfg.get("enabled", True):
        return {"ok": True, "skipped": True, "errors": [], "warnings": [], "counts": {}, "stale": []}

    cat_rel = str(cfg.get("catalog_file") or "state/tools_catalog.json")
    md_rel = str(cfg.get("audit_md") or "TOOLS_AUDIT_AND_TARGETS.md")
    cat_path = (root_path / cat_rel).resolve()
    md_path = (root_path / md_rel).resolve()

    if not cat_path.is_file():
        return {
            "ok": False,
            "errors": [f"Missing tools catalog file: {cat_rel}"],
            "warnings": [],
            "counts": {},
            "stale": [],
        }

    catalog = read_json(cat_path, default={})
    if not isinstance(catalog, dict) or not isinstance(catalog.get("tools"), list):
        return {
            "ok": False,
            "errors": [f"Invalid tools catalog structure in {cat_rel}"],
            "warnings": [],
            "counts": {},
            "stale": [],
        }

    tools: list[dict[str, Any]] = catalog["tools"]
    if mark_reviewed:
        ts_now = now_iso()
        for t in tools:
            if isinstance(t, dict):
                t["last_reviewed_at"] = ts_now
        catalog["updated_at"] = ts_now
        atomic_write_json(cat_path, catalog)

    required_fields = [str(f) for f in (cfg.get("required_fields") or [])]
    allowed_status = {str(s) for s in (cfg.get("allowed_status") or [])}
    key_tools = [str(k) for k in (cfg.get("key_tools") or [])]
    deferred_tools = {str(d) for d in (cfg.get("deferred_tools") or [])}
    max_age_days = int(cfg.get("max_review_age_days", 30))

    errors: list[str] = []
    warnings: list[str] = []
    stale: list[str] = []
    counts: dict[str, int] = {st: 0 for st in allowed_status}
    counts["total"] = len(tools)

    seen_ids: set[str] = set()
    by_id: dict[str, dict[str, Any]] = {}
    now_utc = dt.datetime.now(dt.timezone.utc)

    for idx, t in enumerate(tools):
        if not isinstance(t, dict):
            errors.append(f"Tool entry at index {idx} is not an object")
            continue
        tid = str(t.get("tool_id") or "").strip()
        if not tid:
            errors.append(f"Tool entry at index {idx} missing non-empty tool_id")
            continue
        if tid in seen_ids:
            errors.append(f"Duplicate tool_id in tools catalog: '{tid}'")
        seen_ids.add(tid)
        by_id[tid] = t

        for fld in required_fields:
            if fld not in t or t[fld] is None:
                errors.append(f"Tool '{tid}' missing required field '{fld}'")
            elif isinstance(t[fld], str) and not t[fld].strip():
                errors.append(f"Tool '{tid}' has empty required string field '{fld}'")
            elif fld == "evidence_links" and (not isinstance(t[fld], list) or len(t[fld]) == 0):
                errors.append(f"Tool '{tid}' must have non-empty evidence_links list")

        st = str(t.get("status") or "").strip()
        if st not in allowed_status:
            errors.append(f"Tool '{tid}' has invalid status '{st}' (allowed: {sorted(allowed_status)})")
        else:
            counts[st] = counts.get(st, 0) + 1

        rev_dt = _parse_iso_dt(str(t.get("last_reviewed_at") or ""))
        if rev_dt is None:
            stale.append(tid)
            warnings.append(f"Tool '{tid}' has missing or unparseable last_reviewed_at")
        elif (now_utc - rev_dt).total_seconds() > max_age_days * 86400:
            stale.append(tid)
            warnings.append(f"Tool '{tid}' last_reviewed_at exceeded {max_age_days} days")

    for kt in key_tools:
        tool = by_id.get(kt)
        if tool is None:
            errors.append(f"Key tool '{kt}' missing from catalog")
            continue
        valid_links = [
            e
            for e in (tool.get("evidence_links") or [])
            if isinstance(e, dict) and str(e.get("url") or "").strip().startswith(("http://", "https://"))
        ]
        if len(valid_links) < 2:
            errors.append(f"Key tool '{kt}' requires >= 2 valid evidence_links (found {len(valid_links)})")

    for dt_id in sorted(deferred_tools):
        tool = by_id.get(dt_id)
        if tool is None:
            errors.append(f"Deferred tool '{dt_id}' missing from catalog")
        elif str(tool.get("status") or "") != "deferred":
            errors.append(f"Deferred tool '{dt_id}' must have status='deferred' (got '{tool.get('status')}')")

    if sync:
        auto_block = _render_audit_auto_block(
            catalog=catalog,
            counts=counts,
            stale=stale,
            key_tools=key_tools,
        )
        prev_md = md_path.read_text(encoding="utf-8") if md_path.is_file() else "# TOOLS_AUDIT_AND_TARGETS\n\n"
        pattern = re.compile(
            rf"(?m)^{re.escape(AUTO_START)}[ \t]*$.*?^{re.escape(AUTO_END)}[ \t]*$",
            re.DOTALL,
        )
        matches = list(pattern.finditer(prev_md))
        if len(matches) > 1:
            errors.append(f"Multiple {AUTO_START}..{AUTO_END} standalone blocks in {md_rel}")
        elif matches:
            next_md = pattern.sub(lambda _: auto_block, prev_md, count=1)
            prev_prefix = prev_md[: matches[0].start()].strip()
            if prev_prefix and prev_prefix not in next_md:
                errors.append(f"Refused destructive shrink of manual documentation in {md_rel}")
            elif next_md != prev_md:
                atomic_write_text(md_path, next_md)
        else:
            sep = "" if prev_md.endswith("\n\n") else ("\n" if prev_md.endswith("\n") else "\n\n")
            next_md = f"{prev_md}{sep}{auto_block}\n"
            if len(next_md) >= len(prev_md):
                atomic_write_text(md_path, next_md)

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "counts": counts,
        "stale": stale,
    }
