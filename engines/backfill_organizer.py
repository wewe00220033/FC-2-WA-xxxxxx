# -*- coding: utf-8 -*-
"""Idempotent Organizer Backfill Reading Full Messages from `msgstore.db` (RO) + Cached `media_items` (Zero Voice/Vision Re-Calls)."""

from __future__ import annotations

import json
import pathlib
import sqlite3
from typing import Any, Callable

from engines.chat_organizer import build_chat_digest, organize_chat_with_providers
from engines.memory_compactor import compact_chat_messages, init_memory_fts, upsert_chat_memory
from engines.pipeline_orchestrator import _export_chat_transcript_md
from engines.store import load_settings, now_iso, resolve_cfg_path


def _fallback_from_summary(
    *,
    cached_media_by_msg_id: dict[int, dict[str, Any]],
    fallback_summary: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    media_notes = list(cached_media_by_msg_id.values())
    extra_msgs = [
        {
            "msg_id": int(item["msg_id"]),
            "from_me": False,
            "timestamp": 0,
            "message_type": 2 if item.get("media_type") == "voice" else 1,
            "text_data": f"[{item.get('media_type', 'media')}] {item.get('polished_text') or item.get('raw_text') or ''}",
        }
        for item in media_notes
        if item.get("polished_text") or item.get("raw_text")
    ]
    base_msgs = (
        [{"msg_id": 0, "from_me": False, "timestamp": 0, "message_type": 0, "text_data": fallback_summary}]
        if fallback_summary
        else []
    )
    combined = sorted(base_msgs + extra_msgs, key=lambda x: (x.get("timestamp", 0), x.get("msg_id", 0)))
    return combined, media_notes, "cached_memory_fallback"


def _load_full_chat_from_msgstore_ro(
    src_con: sqlite3.Connection | None,
    *,
    all_cids: list[int],
    cached_media_by_msg_id: dict[int, dict[str, Any]],
    fallback_summary: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    """
    Reconstruct `combined_messages` + `media_notes` identically to `pipeline_orchestrator.run_queue_batch`
    using Read-Only `msgstore.db` + cached `media_items`, with ZERO voice/vision API re-calls.
    Falls back cleanly to `summary_text` + `media_items` if `msgstore.db` is absent or raises `sqlite3.Error`.
    """
    if src_con is None or not all_cids:
        return _fallback_from_summary(
            cached_media_by_msg_id=cached_media_by_msg_id,
            fallback_summary=fallback_summary,
        )

    placeholders = ",".join("?" for _ in all_cids)
    try:
        msg_rows = src_con.execute(
            f"""
            SELECT _id, from_me, timestamp, message_type, text_data
            FROM message
            WHERE chat_row_id IN ({placeholders})
            ORDER BY timestamp ASC, _id ASC
            """,
            all_cids,
        ).fetchall()
    except sqlite3.Error:
        return _fallback_from_summary(
            cached_media_by_msg_id=cached_media_by_msg_id,
            fallback_summary=fallback_summary,
        )

    messages = [
        {
            "msg_id": int(r[0]),
            "from_me": bool(r[1]),
            "timestamp": int(r[2] or 0),
            "message_type": int(r[3] or 0),
            "text_data": str(r[4] or ""),
        }
        for r in msg_rows
    ]

    try:
        has_mm = bool(
            src_con.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='message_media'"
            ).fetchone()[0]
        )
    except sqlite3.Error:
        has_mm = False

    media_notes: list[dict[str, Any]] = []
    extra_media_msgs: list[dict[str, Any]] = []
    matched_media_ids: set[int] = set()

    if has_mm and cached_media_by_msg_id:
        try:
            mm_rows = src_con.execute(
                f"""
                SELECT m._id, m.from_me, m.timestamp, m.message_type
                FROM message m
                JOIN message_media mm ON mm.message_row_id = m._id
                WHERE m.chat_row_id IN ({placeholders}) AND m.message_type IN (1, 2)
                ORDER BY m.timestamp ASC, m._id ASC
                """,
                all_cids,
            ).fetchall()
        except sqlite3.Error:
            mm_rows = []
        for mid, from_me, m_ts, mtype in mm_rows:
            mid_i = int(mid)
            cached_item = cached_media_by_msg_id.get(mid_i)
            if not cached_item:
                continue
            matched_media_ids.add(mid_i)
            m_kind = "voice" if int(mtype) == 2 else "image"
            txt = str(cached_item.get("polished_text") or cached_item.get("raw_text") or "")
            if txt:
                extra_media_msgs.append(
                    {
                        "msg_id": mid_i,
                        "from_me": bool(from_me),
                        "timestamp": int(m_ts or 0),
                        "message_type": int(mtype),
                        "text_data": f"[{m_kind}] {txt}",
                    }
                )
                media_notes.append({**cached_item, "media_type": m_kind})

    msg_meta_by_id = {m["msg_id"]: (m["from_me"], m["timestamp"]) for m in messages}
    for mid_i, cached_item in sorted(cached_media_by_msg_id.items()):
        if mid_i in matched_media_ids:
            continue
        txt = str(cached_item.get("polished_text") or cached_item.get("raw_text") or "")
        if not txt:
            continue
        f_me, m_ts = msg_meta_by_id.get(mid_i, (False, 0))
        m_kind = str(cached_item.get("media_type") or "voice")
        extra_media_msgs.append(
            {
                "msg_id": mid_i,
                "from_me": bool(f_me),
                "timestamp": int(m_ts or 0),
                "message_type": 2 if m_kind == "voice" else 1,
                "text_data": f"[{m_kind}] {txt}",
            }
        )
        media_notes.append(cached_item)

    combined_msgs = sorted(messages + extra_media_msgs, key=lambda x: (x.get("timestamp", 0), x.get("msg_id", 0)))
    return combined_msgs, media_notes, "msgstore_readonly_full"


def backfill_completed_chats(
    root: str | pathlib.Path,
    *,
    limit: int = 20,
    apply: bool = False,
    allow_api_calls: bool = False,
    ask_fn: Callable[[str], dict[str, Any]] | None = None,
    db_path: str | pathlib.Path | None = None,
    export_transcripts: bool = True,
) -> dict[str, Any]:
    """
    Find completed chats in `pipeline.db` whose `ai_organized_json` is empty and backfill
    AI organization + FTS5 indexing + Markdown transcript export by reading full messages from
    `msgstore.db` (`mode=ro`) + cached `media_items` (ZERO voice or vision API calls).
    Dry-run (`apply=False`) is strictly read-only against `pipeline.db` and `msgstore.db`.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db.is_file():
        return {"ok": False, "reason": "pipeline_db_missing", "candidates": 0, "processed": []}

    extracted_dir = resolve_cfg_path(root_path, settings, "extracted_dir")
    src_db = pathlib.Path(db_path).resolve() if db_path else (extracted_dir / "w4b" / "decrypted" / "msgstore.db")

    if apply:
        con = sqlite3.connect(str(pipe_db))
    else:
        con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row

    src_con: sqlite3.Connection | None = None
    if src_db.is_file():
        src_con = sqlite3.connect(f"file:{src_db.as_posix()}?mode=ro", uri=True)

    try:
        if apply:
            init_memory_fts(con)
        cols = {r[1] for r in con.execute("PRAGMA table_info(chat_memories)").fetchall()}
        if "ai_organized_json" not in cols:
            return {"ok": False, "reason": "missing_ai_organized_json_column", "candidates": 0, "processed": []}

        rows = con.execute(
            """
            SELECT q.seq_num,
                   q.chat_row_id,
                   q.canonical_jid,
                   q.merged_lids_json,
                   COALESCE(m.primary_topic, q.primary_topic, '') AS primary_topic,
                   COALESCE(m.summary_text, '') AS summary_text
            FROM queue_chats q
            LEFT JOIN chat_memories m ON m.seq_num = q.seq_num
            WHERE q.queue_name = 'media_queue'
              AND q.status = 'complete'
              AND (m.ai_organized_json IS NULL OR m.ai_organized_json = '')
            ORDER BY q.priority_tier ASC, q.seq_num ASC
            LIMIT ?
            """,
            (max(1, int(limit)),),
        ).fetchall()

        vr = None
        if apply and allow_api_calls and ask_fn is None:
            from engines.vision_router import VisionRouter

            vr = VisionRouter.from_project(root_path)

        t_dir = (
            resolve_cfg_path(root_path, settings, "transcripts_dir")
            if "transcripts_dir" in settings.get("paths", {})
            else (root_path / "archive" / "transcripts")
        )

        results: list[dict[str, Any]] = []
        for r in rows:
            seq_num = int(r["seq_num"])
            cid = int(r["chat_row_id"])
            meta = json.loads(str(r["merged_lids_json"] or "{}"))
            all_cids = [int(x) for x in (meta.get("chat_row_ids") or [cid])]

            media_rows = con.execute(
                "SELECT msg_id, media_type, status, raw_text, polished_text, provider, model, error_note "
                "FROM media_items WHERE queue_seq_num = ? ORDER BY msg_id ASC",
                (seq_num,),
            ).fetchall()
            cached_done = {int(mr["msg_id"]): dict(mr) for mr in media_rows if mr["status"] == "done"}

            combined_msgs, media_notes, source_mode = _load_full_chat_from_msgstore_ro(
                src_con,
                all_cids=all_cids,
                cached_media_by_msg_id=cached_done,
                fallback_summary=str(r["summary_text"] or ""),
            )

            compacted = compact_chat_messages(messages=combined_msgs, settings=settings, root_path=root_path)
            if r["primary_topic"] and compacted.get("primary_topic") in {"", "general"}:
                compacted["primary_topic"] = str(r["primary_topic"])

            if not apply:
                digest_preview = build_chat_digest(
                    combined_messages=combined_msgs,
                    compacted=compacted,
                    media_notes=media_notes,
                )
                results.append(
                    {
                        "seq_num": seq_num,
                        "chat_row_id": cid,
                        "status": "dry_run_candidate",
                        "source_mode": source_mode,
                        "raw_messages_count": compacted["raw_messages_count"],
                        "compacted_messages_count": compacted["compacted_messages_count"],
                        "media_notes": len(media_notes),
                        "digest_chars": len(digest_preview),
                    }
                )
                continue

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
                canonical_jid=str(r["canonical_jid"] or f"chat_{cid}"),
                compacted=compacted,
                ai_organized=org_res,
            )
            con.commit()

            md_path: pathlib.Path | None = None
            if export_transcripts:
                prev_matches = list(t_dir.glob(f"chat_{seq_num:05d}_id_{cid}_*.md")) if t_dir.is_dir() else []
                md_path = _export_chat_transcript_md(
                    root_path,
                    settings,
                    seq_num=seq_num,
                    chat_row_id=cid,
                    compacted=compacted,
                    media_notes=media_notes,
                    organized_res=org_res,
                )
                if md_path is not None and md_path.is_file():
                    for old_fp in prev_matches:
                        if old_fp.resolve() != md_path.resolve():
                            old_fp.unlink()

            results.append(
                {
                    "seq_num": seq_num,
                    "chat_row_id": cid,
                    "status": org_res.get("status", "local_fallback"),
                    "provider": org_res.get("provider", "local"),
                    "source_mode": source_mode,
                    "raw_messages_count": compacted["raw_messages_count"],
                    "media_notes": len(media_notes),
                    "transcript_md": md_path.relative_to(root_path).as_posix() if md_path else "",
                    "updated_at": now_iso(),
                }
            )

        return {
            "ok": True,
            "dry_run": not apply,
            "msgstore_available": src_con is not None,
            "candidates": len(rows),
            "processed": results,
        }
    finally:
        if src_con is not None:
            src_con.close()
        con.close()
