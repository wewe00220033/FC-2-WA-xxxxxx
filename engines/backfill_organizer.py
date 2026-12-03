# -*- coding: utf-8 -*-
"""Idempotent Organizer Backfill for Completed Chats Missing `ai_organized_json` + FTS5 Refresh."""

from __future__ import annotations

import json
import pathlib
import sqlite3
from typing import Any, Callable

from engines.chat_organizer import build_chat_digest, organize_chat_with_providers
from engines.memory_compactor import compact_chat_messages, init_memory_fts, upsert_chat_memory
from engines.store import load_settings, now_iso, resolve_cfg_path


def backfill_completed_chats(
    root: str | pathlib.Path,
    *,
    limit: int = 20,
    apply: bool = False,
    allow_api_calls: bool = False,
    ask_fn: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Find completed chats in `pipeline.db` whose `ai_organized_json` is empty and backfill
    AI organization + FTS5 indexing safely without re-sending any messages or re-calling voice/vision.
    Default is `apply=False` (DRY RUN).
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db.is_file():
        return {"ok": False, "reason": "pipeline_db_missing", "candidates": 0, "processed": []}

    con = sqlite3.connect(str(pipe_db))
    con.row_factory = sqlite3.Row
    try:
        init_memory_fts(con)
        cols = {r[1] for r in con.execute("PRAGMA table_info(chat_memories)").fetchall()}
        if "ai_organized_json" not in cols:
            return {"ok": False, "reason": "missing_ai_organized_json_column", "candidates": 0, "processed": []}

        rows = con.execute(
            """
            SELECT m.seq_num, m.chat_row_id, m.canonical_jid, m.primary_topic, m.summary_text
            FROM chat_memories m
            JOIN queue_chats q ON q.seq_num = m.seq_num
            WHERE q.queue_name = 'media_queue' AND q.status = 'complete'
              AND (m.ai_organized_json IS NULL OR m.ai_organized_json = '')
            ORDER BY m.seq_num ASC
            LIMIT ?
            """,
            (max(1, int(limit)),),
        ).fetchall()

        results: list[dict[str, Any]] = []
        for r in rows:
            seq_num = int(r["seq_num"])
            cid = int(r["chat_row_id"])
            media_rows = con.execute(
                "SELECT msg_id, media_type, status, raw_text, polished_text, provider, model, error_note "
                "FROM media_items WHERE queue_seq_num = ? ORDER BY msg_id ASC",
                (seq_num,),
            ).fetchall()
            media_notes = [dict(mr) for mr in media_rows if mr["status"] == "done"]
            combined_msgs = [{"msg_id": 0, "from_me": False, "timestamp": 0, "text_data": str(r["summary_text"] or "")}]
            compacted = compact_chat_messages(messages=combined_msgs, settings=settings, root_path=root_path)
            compacted["primary_topic"] = str(r["primary_topic"] or compacted["primary_topic"])

            if not apply:
                digest_preview = build_chat_digest(combined_messages=combined_msgs, compacted=compacted, media_notes=media_notes)
                results.append({"seq_num": seq_num, "chat_row_id": cid, "status": "dry_run_candidate", "media_notes": len(media_notes), "digest_chars": len(digest_preview)})
                continue

            vr = None
            if allow_api_calls and ask_fn is None:
                from engines.vision_router import VisionRouter

                vr = VisionRouter.from_project(root_path)

            org_res = organize_chat_with_providers(
                seq_num=seq_num,
                chat_row_id=cid,
                combined_messages=combined_msgs,
                compacted=compacted,
                media_notes=media_notes,
                allow_api_calls=allow_api_calls,
                ask_fn=ask_fn,
                vision_router=vr,
                root_path=root_path,
            )
            upsert_chat_memory(
                con,
                seq_num=seq_num,
                chat_row_id=cid,
                canonical_jid=str(r["canonical_jid"]),
                compacted=compacted,
                ai_organized=org_res,
            )
            con.commit()
            results.append({"seq_num": seq_num, "chat_row_id": cid, "status": org_res.get("status", "local_fallback"), "provider": org_res.get("provider", "local"), "updated_at": now_iso()})

        return {
            "ok": True,
            "dry_run": not apply,
            "candidates": len(rows),
            "processed": results,
        }
    finally:
        con.close()
