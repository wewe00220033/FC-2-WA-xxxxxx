# -*- coding: utf-8 -*-
"""Master Architect & Dual Sequential Queue Orchestrator (01, 02, 03... oldest-first with 3 Gates)."""

from __future__ import annotations

import pathlib
import sqlite3
from typing import Any

from engines.memory_compactor import compact_chat_messages, init_memory_fts, upsert_chat_memory
from engines.store import load_settings, now_iso, resolve_cfg_path
from guards.checkpoint_arbiter_guard import (
    init_checkpoint_table,
    load_cursor,
    save_cursor,
)
from guards.completeness_gate import (
    can_advance_cursor,
    evaluate_chat_completeness,
    write_chat_gate_report,
)


def _open_pipeline_db(db_path: pathlib.Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=5000;")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS queue_chats (
            seq_num INTEGER PRIMARY KEY,
            queue_name TEXT NOT NULL,
            chat_row_id INTEGER NOT NULL,
            canonical_jid_row_id INTEGER NOT NULL,
            canonical_jid TEXT NOT NULL,
            merged_lids_json TEXT NOT NULL,
            first_ts INTEGER NOT NULL,
            last_ts INTEGER NOT NULL,
            messages_count INTEGER NOT NULL,
            voices_count INTEGER NOT NULL,
            images_count INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            primary_topic TEXT NOT NULL DEFAULT '',
            report_path TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_qc_queue_seq ON queue_chats(queue_name, seq_num);")
    init_checkpoint_table(con)
    init_memory_fts(con)
    return con


def build_sequential_queues(
    root: str | pathlib.Path,
    *,
    db_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    """
    Merge @lid chats via jid_map (25,340+ rows) and assign strict oldest-first sequential
    numbers (01, 02, 03...) across dual queues: text_queue and media_queue.
    """
    import json

    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    extracted_dir = resolve_cfg_path(root_path, settings, "extracted_dir")
    src_db = db_path or (extracted_dir / "w4b" / "decrypted" / "msgstore.db")
    if not src_db.is_file():
        raise FileNotFoundError(f"Decrypted msgstore.db not found: {src_db}")

    pipe_db_path = resolve_cfg_path(root_path, settings, "pipeline_db")
    src_con = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True)
    try:
        # 1. Load jid_map (lid_row_id -> jid_row_id) dynamically if present
        lid_to_primary: dict[int, int] = {}
        has_jm = src_con.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='jid_map'"
        ).fetchone()[0]
        if has_jm:
            for lid_id, main_id in src_con.execute("SELECT lid_row_id, jid_row_id FROM jid_map"):
                if lid_id is not None and main_id is not None:
                    lid_to_primary[int(lid_id)] = int(main_id)

        # Load jid raw strings
        jid_raw_map: dict[int, str] = {}
        for jid_id, raw_str in src_con.execute("SELECT _id, raw_string FROM jid"):
            jid_raw_map[int(jid_id)] = str(raw_str or f"jid:{jid_id}")

        # 2. Aggregate message counts/timestamps per chat row cleanly
        chat_rows = src_con.execute(
            """
            SELECT c._id,
                   COALESCE(c.jid_row_id, c._id) AS jid_row_id,
                   COALESCE(MIN(CASE WHEN m.timestamp > 1000000000000 THEN m.timestamp END), 0) AS first_ts,
                   COALESCE(MAX(CASE WHEN m.timestamp > 1000000000000 THEN m.timestamp END), 0) AS last_ts,
                   COUNT(m._id) AS msg_cnt,
                   SUM(CASE WHEN m.message_type = 2 THEN 1 ELSE 0 END) AS voice_cnt,
                   SUM(CASE WHEN m.message_type = 1 THEN 1 ELSE 0 END) AS img_cnt
            FROM chat c
            LEFT JOIN message m ON m.chat_row_id = c._id
            GROUP BY c._id
            """
        ).fetchall()

        # Group merged chats under canonical_jid_row_id
        merged: dict[int, dict[str, Any]] = {}
        for cid, jid_rid, f_ts, l_ts, mcnt, vcnt, icnt in chat_rows:
            cid_i = int(cid)
            jid_i = int(jid_rid)
            canon_jid_id = lid_to_primary.get(jid_i, jid_i)
            rec = merged.get(canon_jid_id)
            if rec is None:
                rec = {
                    "canonical_jid_row_id": canon_jid_id,
                    "canonical_jid": jid_raw_map.get(canon_jid_id, f"jid:{canon_jid_id}"),
                    "chat_row_ids": [cid_i],
                    "merged_lids": [jid_raw_map.get(jid_i, f"jid:{jid_i}")] if jid_i in lid_to_primary else [],
                    "first_ts": int(f_ts or 0),
                    "last_ts": int(l_ts or 0),
                    "messages_count": int(mcnt or 0),
                    "voices_count": int(vcnt or 0),
                    "images_count": int(icnt or 0),
                }
                merged[canon_jid_id] = rec
            else:
                rec["chat_row_ids"].append(cid_i)
                if jid_i in lid_to_primary:
                    rec["merged_lids"].append(jid_raw_map.get(jid_i, f"jid:{jid_i}"))
                if f_ts and (rec["first_ts"] == 0 or int(f_ts) < rec["first_ts"]):
                    rec["first_ts"] = int(f_ts)
                if l_ts and int(l_ts) > rec["last_ts"]:
                    rec["last_ts"] = int(l_ts)
                rec["messages_count"] += int(mcnt or 0)
                rec["voices_count"] += int(vcnt or 0)
                rec["images_count"] += int(icnt or 0)
    finally:
        src_con.close()

    # Sort strictly oldest-first (first_ts > 0 sorted ascending first, then empty/ts=0 by chat._id)
    ordered = sorted(
        merged.values(),
        key=lambda r: (0 if r["first_ts"] > 0 else 1, r["first_ts"], r["chat_row_ids"][0]),
    )

    ts = now_iso()
    p_con = _open_pipeline_db(pipe_db_path)
    text_cnt = 0
    media_cnt = 0
    empty_cnt = 0
    merged_lids_total = 0
    try:
        p_con.execute("BEGIN EXCLUSIVE;")
        p_con.execute("DELETE FROM queue_chats;")
        rows_to_insert: list[tuple[Any, ...]] = []
        for idx, rec in enumerate(ordered, 1):
            has_media = (rec["voices_count"] > 0) or (rec["images_count"] > 0)
            qname = "media_queue" if has_media else "text_queue"
            if has_media:
                media_cnt += 1
            else:
                text_cnt += 1
            if rec["messages_count"] == 0:
                empty_cnt += 1
            merged_lids_total += len(rec["merged_lids"])

            # Store full merged chat_row_ids & lids safely in merged_lids_json
            meta_json = json.dumps(
                {"chat_row_ids": rec["chat_row_ids"], "merged_lids": rec["merged_lids"]},
                ensure_ascii=False,
            )
            rows_to_insert.append((
                idx,
                qname,
                rec["chat_row_ids"][0],
                rec["canonical_jid_row_id"],
                rec["canonical_jid"],
                meta_json,
                rec["first_ts"],
                rec["last_ts"],
                rec["messages_count"],
                rec["voices_count"],
                rec["images_count"],
                "pending",
                "",
                "",
                ts,
            ))

        p_con.executemany(
            """
            INSERT INTO queue_chats (
                seq_num, queue_name, chat_row_id, canonical_jid_row_id, canonical_jid,
                merged_lids_json, first_ts, last_ts, messages_count, voices_count,
                images_count, status, primary_topic, report_path, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows_to_insert,
        )
        save_cursor(p_con, queue_name="text_queue", last_seq_num=0, last_chat_row_id=0, status="ready")
        save_cursor(p_con, queue_name="media_queue", last_seq_num=0, last_chat_row_id=0, status="ready")
        p_con.commit()
    finally:
        p_con.close()

    return {
        "pipeline_db": str(pipe_db_path),
        "total_canonical_chats": len(ordered),
        "text_queue_count": text_cnt,
        "media_queue_count": media_cnt,
        "empty_chats_count": empty_cnt,
        "merged_lid_chats": merged_lids_total,
    }


def run_queue_batch(
    root: str | pathlib.Path,
    *,
    queue_name: str = "text_queue",
    batch_size: int = 10,
    dry_run: bool = True,
    db_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    """
    Execute a strict sequential batch (01, 02, 03...) through Architect Workers + 3 Gates.
    With dry_run=True (default), ZERO external voice/vision API calls are ever triggered.
    """
    import json

    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    extracted_dir = resolve_cfg_path(root_path, settings, "extracted_dir")
    w4b_dir = extracted_dir / "w4b"
    src_db = db_path or (w4b_dir / "decrypted" / "msgstore.db")
    pipe_db_path = resolve_cfg_path(root_path, settings, "pipeline_db")

    if not pipe_db_path.is_file():
        build_sequential_queues(root_path, db_path=src_db)

    p_con = _open_pipeline_db(pipe_db_path)
    src_con = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True)
    processed: list[dict[str, Any]] = []
    try:
        has_mm = bool(
            src_con.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='message_media'"
            ).fetchone()[0]
        )

        # Pick pending items strictly in seq_num order starting after last cursor
        cursor = load_cursor(p_con, queue_name)
        rows = p_con.execute(
            """
            SELECT seq_num, chat_row_id, canonical_jid, merged_lids_json, messages_count
            FROM queue_chats
            WHERE queue_name = ? AND status = 'pending' AND seq_num > ?
            ORDER BY seq_num ASC
            LIMIT ?
            """,
            (queue_name, cursor["last_seq_num"], int(batch_size)),
        ).fetchall()

        prev_report: dict[str, Any] | None = None
        for seq_num, cid, canon_jid, meta_raw, msg_cnt in rows:
            if not can_advance_cursor(prev_report):
                break
            meta = json.loads(meta_raw)
            all_cids = meta.get("chat_row_ids") or [cid]
            merged_lids = meta.get("merged_lids") or []
            placeholders = ",".join("?" for _ in all_cids)

            msg_rows = src_con.execute(
                f"""
                SELECT _id, from_me, timestamp, message_type, text_data
                FROM message
                WHERE chat_row_id IN ({placeholders})
                ORDER BY timestamp ASC, _id ASC
                """,
                all_cids,
            ).fetchall()
            messages = [
                {
                    "msg_id": int(r[0]),
                    "from_me": bool(r[1]),
                    "timestamp": int(r[2] or 0),
                    "message_type": int(r[3] or 0),
                    "text_data": r[4] or "",
                }
                for r in msg_rows
            ]

            compacted = compact_chat_messages(messages=messages, settings=settings, root_path=root_path)

            voices_status: list[dict[str, Any]] = []
            images_status: list[dict[str, Any]] = []
            if has_mm:
                mm_rows = src_con.execute(
                    f"""
                    SELECT m._id, m.message_type, mm.file_path
                    FROM message m
                    JOIN message_media mm ON mm.message_row_id = m._id
                    WHERE m.chat_row_id IN ({placeholders}) AND m.message_type IN (1, 2)
                    ORDER BY m.timestamp ASC, m._id ASC
                    """,
                    all_cids,
                ).fetchall()
                for mid, mtype, fpath in mm_rows:
                    rel_norm = str(fpath or "").replace("\\", "/")
                    exists = bool(rel_norm and (w4b_dir / rel_norm).is_file())
                    item_state = {
                        "msg_id": int(mid),
                        "relative_path": rel_norm,
                        "status": ("deferred_dry_run" if dry_run else "pending") if exists else "missing_on_disk",
                    }
                    if int(mtype) == 2:
                        voices_status.append(item_state)
                    else:
                        images_status.append(item_state)

            report = evaluate_chat_completeness(
                seq_num=int(seq_num),
                chat_row_id=int(cid),
                canonical_jid=f"chat_{cid}",
                queue_name=queue_name,
                merged_lids=merged_lids,
                messages_total=len(messages),
                voices_status=voices_status,
                images_status=images_status,
                text_compacted=True,
            )
            report["compaction_stats"] = {
                "raw_messages_count": compacted["raw_messages_count"],
                "compacted_messages_count": compacted["compacted_messages_count"],
                "greeting_noise_dropped": compacted["greeting_noise_dropped"],
                "primary_topic": compacted["primary_topic"],
                "detected_topics": compacted["detected_topics"],
                "decision_cues_count": len(compacted["decision_cues"]),
            }

            # Do not reveal raw PII phone in report filename/external summary; keep canonical hash/chat ID only
            rep_path = write_chat_gate_report(root_path, report)

            p_con.execute("BEGIN EXCLUSIVE;")
            new_status = report["status"] if (report["gate_1_passed"] or not dry_run) else "dry_run_audited"
            p_con.execute(
                """
                UPDATE queue_chats
                SET status = ?, primary_topic = ?, report_path = ?, updated_at = ?
                WHERE seq_num = ?
                """,
                (new_status, compacted["primary_topic"], rep_path.relative_to(root_path).as_posix(), now_iso(), int(seq_num)),
            )
            if compacted["raw_messages_count"] > 0:
                upsert_chat_memory(
                    p_con,
                    seq_num=int(seq_num),
                    chat_row_id=int(cid),
                    canonical_jid=f"chat_{cid}",
                    compacted=compacted,
                )
            if not (queue_name == "media_queue" and dry_run):
                if report["gate_1_passed"] or dry_run:
                    save_cursor(
                        p_con,
                        queue_name=queue_name,
                        last_seq_num=int(seq_num),
                        last_chat_row_id=int(cid),
                        status="ready" if dry_run else "running",
                        pause_reason="",
                    )
                else:
                    prev_seq = cursor["last_seq_num"] if not processed else processed[-1]["seq_num"]
                    prev_cid = cursor["last_chat_row_id"] if not processed else processed[-1]["chat_row_id"]
                    save_cursor(
                        p_con,
                        queue_name=queue_name,
                        last_seq_num=int(prev_seq),
                        last_chat_row_id=int(prev_cid),
                        status="paused",
                        pause_reason=report["block_reason"],
                    )
            p_con.commit()

            # For media_queue dry-run, audit items sequentially without halving or advancing real cursor
            if queue_name == "media_queue" and dry_run:
                prev_report = None
            else:
                prev_report = report

            processed.append({
                "seq_num": int(seq_num),
                "chat_row_id": int(cid),
                "status": report["status"],
                "primary_topic": compacted["primary_topic"],
                "raw_msgs": compacted["raw_messages_count"],
                "compacted_msgs": compacted["compacted_messages_count"],
                "noise_dropped": compacted["greeting_noise_dropped"],
                "voices_expected": report["voices_expected"],
                "images_expected": report["images_expected"],
                "report": rep_path.name,
            })
    finally:
        src_con.close()
        p_con.close()

    return {
        "queue_name": queue_name,
        "dry_run": dry_run,
        "processed_count": len(processed),
        "items": processed,
    }


def search_memory_fts(root: str | pathlib.Path, query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Query compacted conversation memories instantaneously using SQLite FTS5."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db_path = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db_path.is_file():
        return []
    con = sqlite3.connect(f"file:{pipe_db_path}?mode=ro", uri=True)
    try:
        rows = con.execute(
            """
            SELECT m.seq_num, m.chat_row_id, m.primary_topic, m.raw_count, m.compacted_count
            FROM chat_memories_fts f
            JOIN chat_memories m ON f.rowid = m.seq_num
            WHERE chat_memories_fts MATCH ?
            LIMIT ?
            """,
            (query, int(limit)),
        ).fetchall()
        return [
            {
                "seq_num": int(r[0]),
                "chat_row_id": int(r[1]),
                "primary_topic": str(r[2]),
                "raw_count": int(r[3]),
                "compacted_count": int(r[4]),
            }
            for r in rows
        ]
    finally:
        con.close()
