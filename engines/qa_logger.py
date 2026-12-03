# -*- coding: utf-8 -*-
"""Live Q&A ('Rayeh Gay') verbatim turn-by-turn conversation logger engine."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from typing import Any

from engines.store import (
    atomic_write_json,
    atomic_write_text,
    load_settings,
    now_iso,
    read_json,
    resolve_cfg_path,
)

_USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)


def _turn_digest(user_text: str, assistant_text: str) -> str:
    raw = f"{user_text.strip()}\n---\n{assistant_text.strip()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def extract_clean_user_prompt(raw_content: str) -> str:
    """Extract full verbatim user request content without dropping any words."""
    m = _USER_REQ_RE.search(raw_content)
    if m:
        return m.group(1).strip()
    return raw_content.strip()


def render_qa_markdown(state: dict[str, Any]) -> str:
    """Render full verbatim chronological Q&A Markdown view with zero truncation."""
    turns = state.get("turns", [])
    lines = [
        "# سجل رايح جاي الحي — النسخة الحرفية الكاملة (`CONVERSATION_QA`)",
        "",
        "> **قاعدة إلزامية:** كل رسالة أو تفريغ فويس من **زيزو** وكل رد كامل من الوكيل يُحفظ هنا **حرفياً بالكامل بدون أي اختصار أو حذف**.",
        f"> إجمالي الجولات المسجلة: **{len(turns)}** | آخر تحديث: `{state.get('updated_at', '-')}`",
        "",
        "---",
        "",
    ]
    for turn in turns:
        tid = turn.get("turn_id")
        ts = turn.get("timestamp", "")
        src = turn.get("source", "chat")
        user_q = (turn.get("user_text") or "").strip()
        bot_a = (turn.get("assistant_text") or "").strip()
        u_chars = len(user_q)
        a_chars = len(bot_a)
        lines.extend([
            f"## جولة #{tid} — `{ts}` ({src}) | طول السؤال: `{u_chars}` حرف | طول الرد: `{a_chars}` حرف",
            "",
            "### 🎙️ كلام / سؤال زيزو (كامل حرفياً):",
            user_q or "_(فارغ)_",
            "",
            "### 🤖 رد الوكيل (كامل حرفياً):",
            bot_a or "_(بانتظار الرد)_",
            "",
            "---",
            "",
        ])
    return "\n".join(lines)


def _save_state(json_path: pathlib.Path, md_path: pathlib.Path, state: dict[str, Any]) -> None:
    atomic_write_json(json_path, state)
    atomic_write_text(md_path, render_qa_markdown(state))


def append_qa_turn(
    root: str | pathlib.Path,
    *,
    user_text: str,
    assistant_text: str,
    source: str = "voice+chat",
    timestamp: str | None = None,
    deduplicate: bool = True,
) -> dict[str, Any]:
    """Append a verbatim Q&A turn atomically to JSON and sync CONVERSATION_QA.md."""
    settings = load_settings(root)
    json_path = resolve_cfg_path(root, settings, "qa_log_json")
    md_path = resolve_cfg_path(root, settings, "qa_log_md")

    state = read_json(json_path, default={"schema_version": "1.1", "updated_at": "", "turns": []})
    turns: list[dict[str, Any]] = state.get("turns", [])
    digest = _turn_digest(user_text, assistant_text)

    if deduplicate and any(t.get("digest") == digest for t in turns):
        return {
            "updated": False,
            "reason": "duplicate_turn",
            "turn_count": len(turns),
            "md_path": str(md_path),
        }

    ts = timestamp or now_iso()
    next_id = (turns[-1]["turn_id"] + 1) if turns else 1
    turns.append({
        "turn_id": next_id,
        "timestamp": ts,
        "source": source,
        "digest": digest,
        "user_text": user_text.strip(),
        "assistant_text": assistant_text.strip(),
    })
    state["schema_version"] = "1.1"
    state["turns"] = turns
    state["updated_at"] = ts

    _save_state(json_path, md_path, state)
    return {
        "updated": True,
        "turn_id": next_id,
        "turn_count": len(turns),
        "md_path": str(md_path),
        "json_path": str(json_path),
    }


def rebuild_qa_from_turns(
    root: str | pathlib.Path,
    *,
    turns_payload: list[dict[str, str]],
) -> dict[str, Any]:
    """Rebuild QA history strictly verbatim from authoritative turn records."""
    settings = load_settings(root)
    json_path = resolve_cfg_path(root, settings, "qa_log_json")
    md_path = resolve_cfg_path(root, settings, "qa_log_md")

    rebuilt: list[dict[str, Any]] = []
    for idx, item in enumerate(turns_payload, 1):
        u_txt = item.get("user_text", "").strip()
        a_txt = item.get("assistant_text", "").strip()
        rebuilt.append({
            "turn_id": idx,
            "timestamp": item.get("timestamp") or now_iso(),
            "source": item.get("source") or "transcript",
            "digest": _turn_digest(u_txt, a_txt),
            "user_text": u_txt,
            "assistant_text": a_txt,
        })

    ts = rebuilt[-1]["timestamp"] if rebuilt else now_iso()
    state = {
        "schema_version": "1.1",
        "updated_at": ts,
        "turns": rebuilt,
    }
    _save_state(json_path, md_path, state)
    return {
        "rebuilt": True,
        "turn_count": len(rebuilt),
        "md_path": str(md_path),
        "json_path": str(json_path),
    }


def parse_antigravity_transcript_turns(transcript_path: str | pathlib.Path) -> list[dict[str, str]]:
    """Parse complete verbatim user/assistant turns from an Antigravity transcript_full.jsonl file."""
    tpath = pathlib.Path(transcript_path)
    if not tpath.is_file():
        raise FileNotFoundError(f"Transcript file not found: {tpath}")

    events: list[dict[str, Any]] = []
    with tpath.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))

    turns: list[dict[str, str]] = []
    cur_user: dict[str, str] | None = None
    cur_assistant_parts: list[str] = []

    def _flush() -> None:
        nonlocal cur_user, cur_assistant_parts
        if cur_user is None:
            return
        turns.append({
            "timestamp": cur_user["timestamp"],
            "source": "antigravity-verbatim",
            "user_text": cur_user["text"],
            "assistant_text": "\n\n".join(p for p in cur_assistant_parts if p).strip(),
        })
        cur_user = None
        cur_assistant_parts = []

    for ev in events:
        etype = ev.get("type")
        if etype == "USER_INPUT":
            _flush()
            cur_user = {
                "timestamp": ev.get("created_at", ""),
                "text": extract_clean_user_prompt(ev.get("content", "")),
            }
        elif etype == "PLANNER_RESPONSE" and not ev.get("tool_calls"):
            txt = (ev.get("content") or "").strip()
            if txt:
                cur_assistant_parts.append(txt)
    _flush()
    return turns
