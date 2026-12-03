# -*- coding: utf-8 -*-
"""Gate 1: Strict sequential completeness & per-chat JSON audit gatekeeper."""

from __future__ import annotations

import pathlib
from typing import Any

from engines.store import atomic_write_json, load_settings, now_iso, resolve_cfg_path


def evaluate_chat_completeness(
    *,
    seq_num: int,
    chat_row_id: int,
    canonical_jid: str,
    queue_name: str,
    merged_lids: list[str],
    messages_total: int,
    voices_status: list[dict[str, Any]],
    images_status: list[dict[str, Any]],
    text_compacted: bool,
) -> dict[str, Any]:
    """Evaluate Gate 1 rules: no chat passes until text + all voices/images reach terminal status."""
    resolved_statuses = {"done", "missing_on_disk", "untranscribable_empty"}
    v_done = sum(1 for v in voices_status if v.get("status") == "done")
    v_missing = sum(1 for v in voices_status if v.get("status") == "missing_on_disk")
    v_untrans = sum(1 for v in voices_status if v.get("status") == "untranscribable_empty")
    v_failed = sum(1 for v in voices_status if v.get("status") == "failed")
    v_pending = sum(1 for v in voices_status if v.get("status") not in (resolved_statuses | {"failed"}))

    i_done = sum(1 for i in images_status if i.get("status") == "done")
    i_missing = sum(1 for i in images_status if i.get("status") == "missing_on_disk")
    i_untrans = sum(1 for i in images_status if i.get("status") == "untranscribable_empty")
    i_failed = sum(1 for i in images_status if i.get("status") == "failed")
    i_pending = sum(1 for i in images_status if i.get("status") not in (resolved_statuses | {"failed"}))

    if messages_total == 0:
        status = "empty_closed"
        passed = True
        block_reason = ""
    elif not text_compacted:
        status = "blocked_text_not_compacted"
        passed = False
        block_reason = "لم يكتمل تلخيص وتصنيف النصوص بعد"
    elif v_pending > 0 or i_pending > 0:
        status = "blocked_pending_media"
        passed = False
        block_reason = f"ما زال هناك ميديا معلّقة (voices={v_pending}, images={i_pending})"
    elif v_failed > 0 or i_failed > 0:
        status = "paused_with_failures"
        passed = False
        block_reason = f"توجد عناصر فاشلة تحتاج إعادة محاولة (voices_failed={v_failed}, images_failed={i_failed})"
    else:
        status = "complete"
        passed = True
        block_reason = ""

    return {
        "schema_version": "1.0",
        "checked_at": now_iso(),
        "seq_num": seq_num,
        "chat_row_id": chat_row_id,
        "canonical_jid": canonical_jid,
        "queue_name": queue_name,
        "merged_lids_count": len(merged_lids),
        "messages_total": messages_total,
        "voices_expected": len(voices_status),
        "voices_done": v_done,
        "voices_missing_on_disk": v_missing,
        "voices_untranscribable": v_untrans,
        "voices_failed": v_failed,
        "voices_pending": v_pending,
        "images_expected": len(images_status),
        "images_done": i_done,
        "images_missing_on_disk": i_missing,
        "images_untranscribable": i_untrans,
        "images_failed": i_failed,
        "images_pending": i_pending,
        "gate_1_passed": passed,
        "status": status,
        "next_stage_allowed": passed,
        "block_reason": block_reason,
    }


def can_advance_cursor(previous_chat_report: dict[str, Any] | None) -> bool:
    """Enforce strict 01 -> 02 -> 03 ordering: only advance if previous item passed Gate 1."""
    if previous_chat_report is None:
        return True
    return bool(previous_chat_report.get("gate_1_passed"))


def write_chat_gate_report(root: str | pathlib.Path, report: dict[str, Any]) -> pathlib.Path:
    """Persist per-chat Gate 1 JSON report inside configured queue_reports_dir."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    reports_dir = resolve_cfg_path(root_path, settings, "queue_reports_dir")
    reports_dir.mkdir(parents=True, exist_ok=True)
    out = reports_dir / f"chat_{int(report['seq_num']):05d}_id_{int(report['chat_row_id'])}.json"
    atomic_write_json(out, report)
    return out
