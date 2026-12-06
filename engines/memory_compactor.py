# -*- coding: utf-8 -*-
"""Memory Compactor & Topic Discovery Engine (n8n-nod / Graphiti / Mem0 inspired, SQLite FTS5)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import sqlite3
import sys
import threading
from typing import Any

from engines.store import now_iso

_GLOSSARY_LOCK = threading.RLock()
_GLOSSARY_INST_CACHE: dict[str, tuple[float, Any]] = {}


def _normalize_ar(text: str) -> str:
    t = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", (text or "").strip().lower())
    t = t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}))
    return re.sub(r"\s+", " ", t).strip(" .,!؟?؛:")


def _try_apply_glossary(text: str, vt_dir: pathlib.Path) -> str:
    """Apply localized voice_transcriber Glossary safely (thread-safe & mtime-cached) without shadowing ROOT imports."""
    g_file = vt_dir / "glossary.json"
    cfg_file = vt_dir / "config.py"
    gl_file = vt_dir / "glossary.py"
    if not (vt_dir.is_dir() and g_file.is_file() and cfg_file.is_file() and gl_file.is_file()):
        return text
    try:
        with _GLOSSARY_LOCK:
            g_mtime = float(g_file.stat().st_mtime)
            g_key = str(g_file.resolve())
            cached = _GLOSSARY_INST_CACHE.get(g_key)
            if cached and cached[0] == g_mtime:
                gl = cached[1]
            else:
                root_str = str(pathlib.Path(__file__).resolve().parents[1])
                v_str = str(vt_dir.resolve())
                if root_str in sys.path:
                    sys.path.remove(root_str)
                sys.path.insert(0, root_str)
                if v_str not in sys.path:
                    sys.path.append(v_str)
                cfg_mod = sys.modules.get("config")
                mod_file = getattr(cfg_mod, "__file__", None) if cfg_mod is not None else None
                needs_reload = cfg_mod is None or not hasattr(cfg_mod, "Config") or not mod_file
                if not needs_reload and mod_file:
                    needs_reload = pathlib.Path(mod_file).resolve() != cfg_file.resolve()
                if needs_reload:
                    spec = importlib.util.spec_from_file_location("config", str(cfg_file))
                    if spec and spec.loader:
                        mod = importlib.util.module_from_spec(spec)
                        sys.modules["config"] = mod
                        spec.loader.exec_module(mod)
                from glossary import Glossary  # type: ignore

                gl = Glossary(str(g_file))
                _GLOSSARY_INST_CACHE[g_key] = (g_mtime, gl)
        out, _ = gl.apply(text, target="polished", count_hits=False)
        return out
    except Exception:
        return text


def compact_chat_messages(
    *,
    messages: list[dict[str, Any]],
    settings: dict[str, Any],
    root_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    """
    Produce raw + polished + compacted summaries while stripping repetitive greetings
    and dynamically tagging business topics (coins, accounts/sharing, snipe, bots, new topics).
    """
    pipe_cfg = settings.get("pipeline", {})
    greetings_norm = {_normalize_ar(g) for g in pipe_cfg.get("compaction_greeting_patterns", [])}
    topic_map: dict[str, list[str]] = pipe_cfg.get("topic_detectors", {})

    raw_texts: list[str] = []
    compacted_lines: list[str] = []
    seen_compacted: set[str] = set()
    noise_dropped = 0
    topic_hits: dict[str, int] = {k: 0 for k in topic_map}
    decisions_cues: list[str] = []

    decision_re = re.compile(r"(تم|اتفقنا|موافق|خلاص|حول|ابعت|انستاباي|فودافون|تيلدا|usdt|ضمان|سعر|مليون)", re.I)

    for m in messages:
        txt = (m.get("text_data") or "").strip()
        if not txt:
            continue
        raw_texts.append(txt)
        norm = _normalize_ar(txt)
        for topic_key, kws in topic_map.items():
            if any(kw.lower() in norm for kw in kws):
                topic_hits[topic_key] += 1

        # Drop pure repeated greetings / short noise during compaction (keep raw untouched!)
        if norm in greetings_norm or (len(norm) <= 3 and not norm.isdigit()):
            noise_dropped += 1
            continue
        if norm in seen_compacted:
            noise_dropped += 1
            continue
        seen_compacted.add(norm)

        sender_tag = "أنا" if m.get("from_me") else "الطرف"
        line = f"[{sender_tag}] {txt}"
        compacted_lines.append(line)
        if decision_re.search(txt) and len(decisions_cues) < 15:
            decisions_cues.append(line[:180])

    polished_body = "\n".join(compacted_lines[:100])
    if root_path is not None:
        vt_dir = root_path / settings.get("paths", {}).get("voice_transcriber_dir", "voice_transcriber")
        polished_body = _try_apply_glossary(polished_body, vt_dir)

    detected_topics = [k for k, cnt in sorted(topic_hits.items(), key=lambda x: -x[1]) if cnt > 0]
    primary_topic = detected_topics[0] if detected_topics else ("general_or_new_topic" if compacted_lines else "empty")

    return {
        "raw_messages_count": len(raw_texts),
        "compacted_messages_count": len(compacted_lines),
        "greeting_noise_dropped": noise_dropped,
        "topic_hits": {k: v for k, v in topic_hits.items() if v > 0},
        "primary_topic": primary_topic,
        "detected_topics": detected_topics,
        "decision_cues": decisions_cues,
        "raw_preview": "\n".join(raw_texts[:30]),
        "polished_compacted": polished_body,
    }


def init_memory_fts(con: sqlite3.Connection) -> None:
    """Initialize SQLite FTS5 full-text memory index for cross-agent search."""
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_memories (
            seq_num INTEGER PRIMARY KEY,
            chat_row_id INTEGER NOT NULL,
            canonical_jid TEXT NOT NULL,
            primary_topic TEXT NOT NULL,
            raw_count INTEGER NOT NULL,
            compacted_count INTEGER NOT NULL,
            noise_dropped INTEGER NOT NULL,
            summary_text TEXT NOT NULL,
            ai_organized_json TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )
    cols = {r[1] for r in con.execute("PRAGMA table_info(chat_memories)").fetchall()}
    if "ai_organized_json" not in cols:
        con.execute("ALTER TABLE chat_memories ADD COLUMN ai_organized_json TEXT NOT NULL DEFAULT '';")
    con.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS chat_memories_fts USING fts5(
            canonical_jid,
            primary_topic,
            summary_text
        )
        """
    )


def upsert_chat_memory(
    con: sqlite3.Connection,
    *,
    seq_num: int,
    chat_row_id: int,
    canonical_jid: str,
    compacted: dict[str, Any],
    ai_organized: dict[str, Any] | None = None,
    root_path: pathlib.Path | None = None,
) -> None:
    """Save compacted + AI-organized memory (sanitized) and index it cleanly inside FTS5."""
    from guards.public_repo_sanitizer import active_public_rules, sanitize_public_text

    init_memory_fts(con)
    summary_parts: list[str] = []
    if isinstance(ai_organized, dict):
        org_inner = ai_organized.get("organized") if "organized" in ai_organized else ai_organized
        if isinstance(org_inner, dict):
            if org_inner.get("summary_ar"):
                summary_parts.append(f"[ملخص منظم] {org_inner['summary_ar']}")
            if org_inner.get("organized_sections"):
                summary_parts.extend(str(s) for s in org_inner["organized_sections"][:8])
    base_summary = compacted.get("polished_compacted", "")
    if base_summary:
        summary_parts.append(base_summary)
    raw_summary_text = "\n".join(summary_parts).strip()
    summary_text, _ = sanitize_public_text(raw_summary_text, rules=active_public_rules(root_path))
    ai_json = json.dumps(ai_organized, ensure_ascii=False) if ai_organized else ""
    ts = now_iso()
    con.execute("DELETE FROM chat_memories_fts WHERE rowid = ?", (seq_num,))
    con.execute(
        """
        INSERT INTO chat_memories (
            seq_num, chat_row_id, canonical_jid, primary_topic, raw_count,
            compacted_count, noise_dropped, summary_text, ai_organized_json, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(seq_num) DO UPDATE SET
            chat_row_id = excluded.chat_row_id,
            canonical_jid = excluded.canonical_jid,
            primary_topic = excluded.primary_topic,
            raw_count = excluded.raw_count,
            compacted_count = excluded.compacted_count,
            noise_dropped = excluded.noise_dropped,
            summary_text = excluded.summary_text,
            ai_organized_json = CASE
                WHEN excluded.ai_organized_json != '' THEN excluded.ai_organized_json
                WHEN chat_memories.chat_row_id = excluded.chat_row_id THEN chat_memories.ai_organized_json
                ELSE ''
            END,
            updated_at = excluded.updated_at
        """,
        (
            seq_num,
            chat_row_id,
            canonical_jid,
            compacted.get("primary_topic", "empty"),
            int(compacted.get("raw_messages_count", 0)),
            int(compacted.get("compacted_messages_count", 0)),
            int(compacted.get("greeting_noise_dropped", 0)),
            summary_text,
            ai_json,
            ts,
        ),
    )
    con.execute(
        "INSERT INTO chat_memories_fts(rowid, canonical_jid, primary_topic, summary_text) VALUES (?, ?, ?, ?)",
        (seq_num, canonical_jid, compacted.get("primary_topic", "empty"), summary_text),
    )
