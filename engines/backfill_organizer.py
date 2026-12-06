# -*- coding: utf-8 -*-
"""Idempotent Dual-Provider Organizer Backfill (Doko <-> Shelby) over `msgstore.db` (RO) + cached `media_items`."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import logging
import os
import pathlib
import queue
import random
import sqlite3
import threading
import time
from typing import Any, Callable

from engines.chat_organizer import build_chat_digest, organize_chat_with_providers
from engines.memory_compactor import compact_chat_messages, init_memory_fts, upsert_chat_memory
from engines.net_meter import get_network_usage_summary
from engines.pipeline_orchestrator import _export_chat_transcript_md
from engines.store import atomic_write_json, load_settings, now_iso, read_json, resolve_cfg_path

_LOGGER = logging.getLogger(__name__)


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


def _organizable_queues_where_sql(*, include_pending_media_text: bool = False) -> str:
    if include_pending_media_text:
        media_clause = "(q.queue_name = 'media_queue' AND q.status IN ('complete', 'pending', 'paused_quota', 'blocked_pending_media') AND (m.seq_num IS NULL OR m.raw_count > 0))"
    else:
        media_clause = "(q.queue_name = 'media_queue' AND q.status = 'complete')"
    text_clause = "(q.queue_name = 'text_queue' AND q.status = 'complete' AND m.seq_num IS NOT NULL AND m.raw_count > 0)"
    return f"({media_clause} OR {text_clause})"


def _query_pending_organizer_rows(
    con: sqlite3.Connection,
    *,
    limit: int,
    queues: tuple[str, ...],
    include_pending_media_text: bool = False,
    exclude_seqs: set[int] | None = None,
) -> list[sqlite3.Row]:
    allowed_queues = [q for q in queues if q in {"media_queue", "text_queue"}]
    if not allowed_queues:
        allowed_queues = ["media_queue", "text_queue"]

    clauses: list[str] = []
    params: list[Any] = []
    if "media_queue" in allowed_queues:
        if include_pending_media_text:
            clauses.append("(q.queue_name = 'media_queue' AND q.status IN ('complete', 'pending', 'paused_quota', 'blocked_pending_media') AND (m.seq_num IS NULL OR m.raw_count > 0))")
        else:
            clauses.append("(q.queue_name = 'media_queue' AND q.status = 'complete')")
    if "text_queue" in allowed_queues:
        # Target non-empty completed text_queue chats with stored memory (skips empty/call-only shells).
        clauses.append("(q.queue_name = 'text_queue' AND q.status = 'complete' AND m.seq_num IS NOT NULL AND m.raw_count > 0)")

    where_queues = " OR ".join(clauses)
    fetch_cap = max(1, int(limit)) + (len(exclude_seqs) if exclude_seqs else 0)
    rows = con.execute(
        f"""
        SELECT q.seq_num,
               q.queue_name,
               q.chat_row_id,
               q.canonical_jid,
               q.merged_lids_json,
               COALESCE(m.primary_topic, q.primary_topic, '') AS primary_topic,
               COALESCE(m.summary_text, '') AS summary_text
        FROM queue_chats q
        LEFT JOIN chat_memories m ON m.seq_num = q.seq_num
        WHERE ({where_queues})
          AND (
              m.ai_organized_json IS NULL
              OR m.ai_organized_json = ''
              OR NOT json_valid(m.ai_organized_json)
              OR COALESCE(json_extract(m.ai_organized_json, '$.status'), '') != 'done'
          )
        ORDER BY CASE WHEN q.queue_name = 'media_queue' THEN 0 ELSE 1 END ASC,
                 q.priority_tier ASC,
                 q.seq_num ASC
        LIMIT ?
        """,
        (*params, fetch_cap),
    ).fetchall()
    if exclude_seqs:
        rows = [r for r in rows if int(r["seq_num"]) not in exclude_seqs]
    return rows[: max(1, int(limit))]


def count_remaining_organizable_chats(
    root: str | pathlib.Path,
    *,
    queues: tuple[str, ...] = ("media_queue", "text_queue"),
    include_pending_media_text: bool = False,
) -> dict[str, int]:
    """Return read-only breakdown of organized vs pending non-empty completed chats."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db.is_file():
        return {"total_organizable": 0, "done": 0, "remaining": 0}
    con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
    con.execute("PRAGMA busy_timeout=15000;")
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(chat_memories)").fetchall()}
        if "ai_organized_json" not in cols:
            return {"total_organizable": 0, "done": 0, "remaining": 0}
        where_org = _organizable_queues_where_sql(include_pending_media_text=include_pending_media_text)
        rows = con.execute(
            f"""
            SELECT q.queue_name, q.status,
                   COUNT(*) AS tot,
                   SUM(
                       CASE
                           WHEN json_valid(m.ai_organized_json)
                            AND COALESCE(json_extract(m.ai_organized_json, '$.status'), '') = 'done'
                           THEN 1 ELSE 0
                       END
                   ) AS done_cnt
            FROM queue_chats q
            LEFT JOIN chat_memories m ON m.seq_num = q.seq_num
            WHERE {where_org}
            GROUP BY q.queue_name, q.status
            """
        ).fetchall()
        total = 0
        done = 0
        for qn, _st, cnt, d_cnt in rows:
            if qn in queues:
                total += int(cnt or 0)
                done += int(d_cnt or 0)
        return {"total_organizable": total, "done": done, "remaining": max(0, total - done)}
    finally:
        con.close()


def _prepare_chat_bundle(
    con: sqlite3.Connection,
    src_con: sqlite3.Connection | None,
    row: sqlite3.Row,
    *,
    settings: dict[str, Any],
    root_path: pathlib.Path,
) -> dict[str, Any]:
    seq_num = int(row["seq_num"])
    cid = int(row["chat_row_id"])
    try:
        meta = json.loads(str(row["merged_lids_json"] or "{}"))
    except Exception:
        meta = {}
    if not isinstance(meta, dict):
        meta = {}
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
        fallback_summary=str(row["summary_text"] or ""),
    )
    compacted = compact_chat_messages(messages=combined_msgs, settings=settings, root_path=root_path)
    if row["primary_topic"] and compacted.get("primary_topic") in {"", "general"}:
        compacted["primary_topic"] = str(row["primary_topic"])

    return {
        "seq_num": seq_num,
        "queue_name": str(row["queue_name"]),
        "chat_row_id": cid,
        "canonical_jid": str(row["canonical_jid"] or f"chat_{cid}"),
        "combined_msgs": combined_msgs,
        "media_notes": media_notes,
        "source_mode": source_mode,
        "compacted": compacted,
    }


def _persist_organized_bundle(
    con: sqlite3.Connection,
    bundle: dict[str, Any],
    org_res: dict[str, Any],
    *,
    root_path: pathlib.Path,
    settings: dict[str, Any],
    t_dir: pathlib.Path,
    export_transcripts: bool,
) -> dict[str, Any]:
    seq_num = int(bundle["seq_num"])
    cid = int(bundle["chat_row_id"])
    compacted = bundle["compacted"]
    media_notes = bundle["media_notes"]
    source_mode = str(bundle["source_mode"])

    upsert_chat_memory(
        con,
        seq_num=seq_num,
        chat_row_id=cid,
        canonical_jid=str(bundle["canonical_jid"]),
        compacted=compacted,
        ai_organized=org_res,
        root_path=root_path,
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

    return {
        "seq_num": seq_num,
        "queue_name": bundle["queue_name"],
        "chat_row_id": cid,
        "status": org_res.get("status", "local_fallback"),
        "provider": org_res.get("provider", "local"),
        "model": org_res.get("model", ""),
        "source_mode": source_mode,
        "raw_messages_count": compacted["raw_messages_count"],
        "media_notes": len(media_notes),
        "net_bytes": dict(org_res.get("net_bytes") or {}),
        "error": str(org_res.get("error") or ""),
        "transcript_md": md_path.relative_to(root_path).as_posix() if md_path else "",
        "updated_at": now_iso(),
    }


def _execute_bundles_parallel(
    bundles: list[dict[str, Any]],
    *,
    con: sqlite3.Connection,
    root_path: pathlib.Path,
    settings: dict[str, Any],
    t_dir: pathlib.Path,
    vr: Any,
    providers: tuple[str, ...],
    export_transcripts: bool,
    skip_write_on_local_fallback: bool,
    on_item_done: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Distribute prepared chats deterministically Round-Robin across Doko || Shelby with safe cross-lane failover."""
    lane_list = [p for p in providers if p in {"doko", "shelby"}] or ["doko", "shelby"]
    lane_queues: dict[str, queue.Queue[dict[str, Any]]] = {p: queue.Queue() for p in lane_list}
    for idx, b in enumerate(bundles):
        lane_queues[lane_list[idx % len(lane_list)]].put(b)

    db_lock = threading.Lock()
    state_lock = threading.Lock()
    state_cond = threading.Condition(state_lock)
    in_flight = [0]
    in_flight_by_lane: dict[str, int] = {p: 0 for p in lane_list}
    done_by_lane: dict[str, int] = {p: 0 for p in lane_list}
    started_lanes: set[str] = set()
    idle_since: dict[str, float] = {}
    results_by_seq: dict[int, dict[str, Any]] = {}
    requeued: set[int] = set()
    failed_by: dict[int, set[str]] = {}
    stop_event = threading.Event()

    def _acquire_bundle(lane_prov: str) -> dict[str, Any] | None:
        while not stop_event.is_set():
            with state_cond:
                started_lanes.add(lane_prov)
                try:
                    picked = lane_queues[lane_prov].get_nowait()
                    idle_since.pop(lane_prov, None)
                    in_flight[0] += 1
                    in_flight_by_lane[lane_prov] = in_flight_by_lane.get(lane_prov, 0) + 1
                    return picked
                except queue.Empty:
                    pass

                # Safe work-stealing once peer lane has started or entered cooldown (never starve peer startup on small batches)
                health_snap = vr.get_health_snapshot() if hasattr(vr, "get_health_snapshot") else {}
                cool_self = int((health_snap.get(lane_prov) or {}).get("cooldown_remaining_sec", 0) or 0)
                now_m = time.monotonic()
                if lane_prov not in idle_since:
                    idle_since[lane_prov] = now_m
                idle_elapsed = now_m - idle_since[lane_prov]

                if cool_self == 0:
                    for op in lane_list:
                        if op == lane_prov:
                            continue
                        cool_op = int((health_snap.get(op) or {}).get("cooldown_remaining_sec", 0) or 0)
                        peer_ready_for_steal = (
                            cool_op > 0
                            or (op in started_lanes and (lane_queues[op].qsize() > 1 or done_by_lane.get(op, 0) > 0))
                            or idle_elapsed >= 0.25
                        )
                        if not peer_ready_for_steal:
                            continue
                        stolen_items: list[dict[str, Any]] = []
                        chosen: dict[str, Any] | None = None
                        while not lane_queues[op].empty():
                            try:
                                cand = lane_queues[op].get_nowait()
                            except queue.Empty:
                                break
                            c_seq = int(cand["seq_num"])
                            if chosen is None and lane_prov not in failed_by.get(c_seq, set()):
                                chosen = cand
                                break
                            stolen_items.append(cand)
                        for ret_item in stolen_items:
                            lane_queues[op].put(ret_item)
                        if chosen is not None:
                            idle_since.pop(lane_prov, None)
                            in_flight[0] += 1
                            in_flight_by_lane[lane_prov] = in_flight_by_lane.get(lane_prov, 0) + 1
                            return chosen

                any_other_pending = any(not lane_queues[op].empty() for op in lane_list if op != lane_prov)
                if in_flight[0] == 0 and not any_other_pending:
                    return None
                wait_slice = 0.05 if any_other_pending else 0.15
                state_cond.wait(timeout=wait_slice)
        return None

    def _finish_bundle(lane_prov: str, reput_lane: str | None = None, reput_bundle: dict[str, Any] | None = None) -> None:
        with state_cond:
            if reput_lane is not None and reput_bundle is not None:
                lane_queues[reput_lane].put(reput_bundle)
            else:
                done_by_lane[lane_prov] = done_by_lane.get(lane_prov, 0) + 1
            in_flight_by_lane[lane_prov] = max(0, in_flight_by_lane.get(lane_prov, 0) - 1)
            in_flight[0] = max(0, in_flight[0] - 1)
            state_cond.notify_all()

    def _lane_worker(lane_prov: str) -> None:
        while not stop_event.is_set():
            bundle = _acquire_bundle(lane_prov)
            if bundle is None:
                return
            finished = False
            try:
                seq_num = int(bundle["seq_num"])
                # Respect provider circuit cooldown before firing HTTP calls
                health = vr.get_health_snapshot() if hasattr(vr, "get_health_snapshot") else {}
                cool_rem = int((health.get(lane_prov) or {}).get("cooldown_remaining_sec", 0) or 0)
                if cool_rem > 0:
                    with state_cond:
                        failed_seq_set = set(failed_by.get(seq_num, set()))
                    other_ready = [
                        op for op in lane_list
                        if op != lane_prov
                        and int((health.get(op) or {}).get("cooldown_remaining_sec", 0) or 0) == 0
                        and op not in failed_seq_set
                    ]
                    if other_ready:
                        _finish_bundle(lane_prov, reput_lane=other_ready[0], reput_bundle=bundle)
                        finished = True
                        stop_event.wait(min(float(cool_rem), 8.0))
                        continue
                    stop_event.wait(min(float(cool_rem), 6.0))

                org_res = organize_chat_with_providers(
                    seq_num=seq_num,
                    chat_row_id=int(bundle["chat_row_id"]),
                    combined_messages=bundle["combined_msgs"],
                    compacted=bundle["compacted"],
                    media_notes=bundle["media_notes"],
                    allow_api_calls=True,
                    ask_fn=None,
                    vision_router=vr,
                    preferred_provider=lane_prov,
                    allowed_providers=[lane_prov],
                    root_path=root_path,
                )

                status = str(org_res.get("status") or "local_fallback")
                if status not in {"done", "empty"}:
                    with state_cond:
                        failed_by.setdefault(seq_num, set()).add(lane_prov)
                        already_retried = seq_num in requeued
                        if not already_retried:
                            requeued.add(seq_num)
                        alt_lanes = [op for op in lane_list if op not in failed_by.get(seq_num, set())]
                    if not already_retried and alt_lanes:
                        _finish_bundle(lane_prov, reput_lane=alt_lanes[0], reput_bundle=bundle)
                        finished = True
                        continue

                    if skip_write_on_local_fallback:
                        item_res = {
                            "seq_num": seq_num,
                            "queue_name": bundle["queue_name"],
                            "chat_row_id": bundle["chat_row_id"],
                            "status": status,
                            "provider": lane_prov,
                            "model": "",
                            "source_mode": bundle["source_mode"],
                            "raw_messages_count": bundle["compacted"]["raw_messages_count"],
                            "media_notes": len(bundle["media_notes"]),
                            "net_bytes": dict(org_res.get("net_bytes") or {}),
                            "error": str(org_res.get("error") or ""),
                            "transcript_md": "",
                            "updated_at": now_iso(),
                        }
                        with db_lock:
                            results_by_seq[seq_num] = item_res
                        if on_item_done:
                            on_item_done(item_res)
                        _finish_bundle(lane_prov)
                        finished = True
                        continue

                with db_lock:
                    item_res = _persist_organized_bundle(
                        con,
                        bundle,
                        org_res,
                        root_path=root_path,
                        settings=settings,
                        t_dir=t_dir,
                        export_transcripts=export_transcripts,
                    )
                    results_by_seq[seq_num] = item_res
                if on_item_done:
                    on_item_done(item_res)
                _finish_bundle(lane_prov)
                finished = True
            except Exception:
                stop_event.set()
                raise
            finally:
                if not finished:
                    _finish_bundle(lane_prov)

    with ThreadPoolExecutor(max_workers=len(lane_list)) as pool:
        futs = [pool.submit(_lane_worker, p) for p in lane_list]
        for f in futs:
            f.result()

    return [results_by_seq[b["seq_num"]] for b in bundles if b["seq_num"] in results_by_seq]


def backfill_completed_chats(
    root: str | pathlib.Path,
    *,
    limit: int = 20,
    apply: bool = False,
    allow_api_calls: bool = False,
    ask_fn: Callable[[str], dict[str, Any]] | None = None,
    db_path: str | pathlib.Path | None = None,
    export_transcripts: bool = True,
    queues: tuple[str, ...] = ("media_queue", "text_queue"),
    include_pending_media_text: bool = False,
    parallel_providers: bool = False,
    providers: tuple[str, ...] = ("doko", "shelby"),
    skip_write_on_local_fallback: bool = False,
    exclude_seqs: set[int] | None = None,
    vision_router: Any | None = None,
    on_item_done: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """
    Find completed non-empty chats missing AI organization (`status == 'done'`) and backfill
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
        con = sqlite3.connect(str(pipe_db), timeout=30.0, check_same_thread=False)
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA busy_timeout=15000;")
    else:
        con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row

    src_con: sqlite3.Connection | None = None
    if src_db.is_file():
        src_con = sqlite3.connect(f"file:{src_db.as_posix()}?mode=ro", uri=True)
        try:
            src_con.execute("PRAGMA temp_store=MEMORY;")
            src_con.execute("PRAGMA mmap_size=268435456;")
        except sqlite3.Error:
            pass

    try:
        if apply:
            init_memory_fts(con)
        cols = {r[1] for r in con.execute("PRAGMA table_info(chat_memories)").fetchall()}
        if "ai_organized_json" not in cols:
            return {"ok": False, "reason": "missing_ai_organized_json_column", "candidates": 0, "processed": []}

        rows = _query_pending_organizer_rows(
            con,
            limit=limit,
            queues=queues,
            include_pending_media_text=include_pending_media_text,
            exclude_seqs=exclude_seqs,
        )

        vr = vision_router
        if apply and allow_api_calls and ask_fn is None and vr is None:
            from engines.vision_router import VisionRouter

            vr = VisionRouter.from_project(root_path)

        t_dir = (
            resolve_cfg_path(root_path, settings, "transcripts_dir")
            if "transcripts_dir" in settings.get("paths", {})
            else (root_path / "archive" / "transcripts")
        )

        bundles = [
            _prepare_chat_bundle(con, src_con, r, settings=settings, root_path=root_path)
            for r in rows
        ]

        if not apply:
            dry_results = []
            for b in bundles:
                digest_preview = build_chat_digest(
                    combined_messages=b["combined_msgs"],
                    compacted=b["compacted"],
                    media_notes=b["media_notes"],
                    root_path=root_path,
                )
                dry_results.append(
                    {
                        "seq_num": b["seq_num"],
                        "queue_name": b["queue_name"],
                        "chat_row_id": b["chat_row_id"],
                        "status": "dry_run_candidate",
                        "source_mode": b["source_mode"],
                        "raw_messages_count": b["compacted"]["raw_messages_count"],
                        "compacted_messages_count": b["compacted"]["compacted_messages_count"],
                        "media_notes": len(b["media_notes"]),
                        "digest_chars": len(digest_preview),
                    }
                )
            return {
                "ok": True,
                "dry_run": True,
                "msgstore_available": src_con is not None,
                "candidates": len(rows),
                "processed": dry_results,
            }

        if parallel_providers and allow_api_calls and ask_fn is None and vr is not None and len(bundles) > 1:
            results = _execute_bundles_parallel(
                bundles,
                con=con,
                root_path=root_path,
                settings=settings,
                t_dir=t_dir,
                vr=vr,
                providers=providers,
                export_transcripts=export_transcripts,
                skip_write_on_local_fallback=skip_write_on_local_fallback,
                on_item_done=on_item_done,
            )
        else:
            results = []
            for idx, b in enumerate(bundles):
                pref = providers[idx % len(providers)] if (allow_api_calls and ask_fn is None and providers) else None
                org_res = organize_chat_with_providers(
                    seq_num=b["seq_num"],
                    chat_row_id=b["chat_row_id"],
                    combined_messages=b["combined_msgs"],
                    compacted=b["compacted"],
                    media_notes=b["media_notes"],
                    allow_api_calls=allow_api_calls,
                    ask_fn=ask_fn,
                    vision_router=vr,
                    preferred_provider=pref,
                    root_path=root_path,
                )
                if allow_api_calls and skip_write_on_local_fallback and org_res.get("status") not in {"done", "empty"}:
                    item_res = {
                        "seq_num": b["seq_num"],
                        "queue_name": b["queue_name"],
                        "chat_row_id": b["chat_row_id"],
                        "status": org_res.get("status", "local_fallback"),
                        "provider": pref or org_res.get("provider", "local_fallback"),
                        "model": "",
                        "source_mode": b["source_mode"],
                        "raw_messages_count": b["compacted"]["raw_messages_count"],
                        "media_notes": len(b["media_notes"]),
                        "net_bytes": dict(org_res.get("net_bytes") or {}),
                        "error": str(org_res.get("error") or ""),
                        "transcript_md": "",
                        "updated_at": now_iso(),
                    }
                else:
                    item_res = _persist_organized_bundle(
                        con,
                        b,
                        org_res,
                        root_path=root_path,
                        settings=settings,
                        t_dir=t_dir,
                        export_transcripts=export_transcripts,
                    )
                results.append(item_res)
                if on_item_done:
                    on_item_done(item_res)

        return {
            "ok": True,
            "dry_run": False,
            "msgstore_available": src_con is not None,
            "candidates": len(rows),
            "processed": results,
        }
    finally:
        if src_con is not None:
            src_con.close()
        con.close()


def _write_organizer_status(
    root_path: pathlib.Path,
    *,
    state: str,
    stats: dict[str, Any],
    last_error: str = "",
    include_pending_media_text: bool = False,
) -> None:
    rem = count_remaining_organizable_chats(root_path, include_pending_media_text=include_pending_media_text)
    net = get_network_usage_summary(root_path)
    elapsed = max(1.0, time.time() - float(stats.get("started_ts", time.time())))
    done_run = int(stats.get("done_this_run", 0))
    rate_pm = round((done_run * 60.0) / elapsed, 2) if done_run > 0 else 0.0
    eta_min = round(rem["remaining"] / rate_pm, 1) if rate_pm > 0 else None
    payload = {
        "pid": os.getpid(),
        "state": state,
        "started_at": stats.get("started_at", now_iso()),
        "updated_at": now_iso(),
        "done_this_run": done_run,
        "doko_done_run": int(stats.get("doko_done", 0)),
        "shelby_done_run": int(stats.get("shelby_done", 0)),
        "skipped_retries_run": int(stats.get("failed_skipped", 0)),
        "last_seq_num": int(stats.get("last_seq", 0)),
        "last_provider": str(stats.get("last_provider", "")),
        "rate_chats_per_min": rate_pm,
        "eta_minutes": eta_min,
        "db_total_organizable": rem["total_organizable"],
        "db_ai_done": rem["done"],
        "db_remaining": rem["remaining"],
        "net_usage": {
            "total_mb": net.get("total_mb", 0.0),
            "total_bytes": net.get("total_bytes", 0),
            "doko_mb": (net.get("by_provider", {}).get("doko") or {}).get("total_mb", 0.0),
            "shelby_mb": (net.get("by_provider", {}).get("shelby") or {}).get("total_mb", 0.0),
        },
        "last_error": last_error[:180],
    }
    atomic_write_json(root_path / "state" / "organizer_status.json", payload)


def _notify_owner_long_stall(root_path: pathlib.Path, message: str) -> bool:
    """Send a single filtered Telegram warning only on prolonged worker stalls (>= stall_alert_sec)."""
    try:
        import urllib.request

        settings = load_settings(root_path)
        wd_cfg = settings.get("organizer_watchdog", {})
        if not bool(wd_cfg.get("telegram_alert_on_long_stall", True)):
            return False
        lp_path = resolve_cfg_path(root_path, settings, "local_paths_json")
        lp = read_json(lp_path, default={}) if lp_path.is_file() else {}
        tg_cfg = lp.get("telegram_bot", {}) if isinstance(lp, dict) else {}
        token = str(tg_cfg.get("token") or "").strip()
        chat_id = int(tg_cfg.get("allowed_chat_id", 0) or 0)
        if not token or chat_id <= 0 or token.startswith("000000000"):
            return False
        payload = json.dumps({"chat_id": chat_id, "text": message[:3900]}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= getattr(resp, "status", 200) < 300
    except Exception:
        return False


def run_organizer_daemon(
    root: str | pathlib.Path,
    *,
    batch_size: int = 30,
    max_batches: int = 0,
    include_pending_media_text: bool = False,
    export_transcripts: bool = True,
    watch_seconds: int = 0,
) -> dict[str, Any]:
    """
    Standalone unattended dual-provider worker (Doko || Shelby in parallel) running in an external
    terminal with zero Antigravity IDE quota usage, live byte metering, and safe SQLite WAL checkpoints.
    """
    from engines.bot_brain_builder import rebuild_bot_brain
    from engines.loop_reviewer import _is_pid_running
    from engines.vision_router import VisionRouter

    root_path = pathlib.Path(root).resolve()
    pid_path = root_path / "state" / "organizer_worker.pid"
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    if pid_path.is_file():
        old_raw = pid_path.read_text(encoding="utf-8", errors="ignore").strip()
        if old_raw.isdigit() and int(old_raw) != os.getpid() and _is_pid_running(int(old_raw)):
            msg = f"Organizer worker already running under PID {old_raw}; skipping duplicate launch."
            print(f"[ORGANIZER] {msg}", flush=True)
            return {"ok": True, "already_running": True, "pid": int(old_raw)}
    pid_path.write_text(str(os.getpid()), encoding="utf-8")

    vr = VisionRouter.from_project(root_path)
    settings_wd = load_settings(root_path)
    stall_alert_sec = max(60, int((settings_wd.get("organizer_watchdog") or {}).get("stall_alert_sec", 1800) or 1800))
    last_progress_ts = [time.time()]
    stall_alert_sent = [False]
    stop_watchdog = threading.Event()
    stats: dict[str, Any] = {
        "started_ts": time.time(),
        "started_at": now_iso(),
        "done_this_run": 0,
        "doko_done": 0,
        "shelby_done": 0,
        "failed_skipped": 0,
        "last_seq": 0,
        "last_provider": "",
    }
    item_lock = threading.Lock()
    fail_counts: dict[int, int] = {}
    excluded_seqs: set[int] = set()
    last_status_flush = [0.0]
    rem0 = count_remaining_organizable_chats(root_path, include_pending_media_text=include_pending_media_text)
    print(
        f"[ORGANIZER] Started PID={os.getpid()} | Parallel Lanes: ChatGPT_Doko + ChatGPT_Shelby | "
        f"Remaining={rem0['remaining']}/{rem0['total_organizable']} (already_done={rem0['done']})",
        flush=True,
    )
    _write_organizer_status(
        root_path,
        state="running_doko_and_shelby",
        stats=stats,
        include_pending_media_text=include_pending_media_text,
    )
    last_status_flush[0] = time.time()

    def _watchdog_loop() -> None:
        while not stop_watchdog.wait(min(15.0, float(stall_alert_sec) / 4.0)):
            with item_lock:
                idle_sec = time.time() - last_progress_ts[0]
                already_alerted = stall_alert_sent[0]
                snap_stats = dict(stats)
            if idle_sec >= stall_alert_sec and not already_alerted:
                stall_mins = round(idle_sec / 60.0, 1)
                msg = (
                    f"⚠️ تنبيه توقف طويل للمنظّم (PID {os.getpid()}): "
                    f"مفيش تقدم جديد بقاله {stall_mins} دقيقة (آخر شات #{snap_stats.get('last_seq', 0)}). "
                    "افتح تيرمنال start_organizer.ps1 واتأكد إن السوكيت/التيرمنال مش متجمد."
                )
                with item_lock:
                    stall_alert_sent[0] = True
                try:
                    _write_organizer_status(
                        root_path,
                        state="stalled_watchdog",
                        stats=snap_stats,
                        last_error=msg[:180],
                        include_pending_media_text=include_pending_media_text,
                    )
                except Exception as exc:
                    _LOGGER.debug("Watchdog status snapshot write failed: %s", exc)
                _notify_owner_long_stall(root_path, msg)

    wd_thread = threading.Thread(target=_watchdog_loop, name="organizer-watchdog", daemon=True)
    wd_thread.start()

    def _handle_progress(item: dict[str, Any]) -> None:
        with item_lock:
            seq = int(item.get("seq_num", 0))
            st = str(item.get("status", ""))
            prov = str(item.get("provider", ""))
            nb = item.get("net_bytes") or {}
            kb = round(int(nb.get("total_bytes", 0) or 0) / 1024.0, 1)
            stats["last_seq"] = seq
            stats["last_provider"] = prov
            if st == "done":
                stats["done_this_run"] += 1
                if prov == "doko":
                    stats["doko_done"] += 1
                elif prov == "shelby":
                    stats["shelby_done"] += 1
                fail_counts.pop(seq, None)
                last_progress_ts[0] = time.time()
                stall_alert_sent[0] = False
                print(
                    f"[ORG #{stats['done_this_run']}] seq={seq} prov={prov} model={item.get('model','')} "
                    f"net={kb}KB msgs={item.get('raw_messages_count',0)}",
                    flush=True,
                )
            elif st == "empty":
                stats["done_this_run"] += 1
                last_progress_ts[0] = time.time()
                stall_alert_sent[0] = False
            else:
                cnt = fail_counts.get(seq, 0) + 1
                fail_counts[seq] = cnt
                if cnt >= 2:
                    excluded_seqs.add(seq)
                    stats["failed_skipped"] += 1
                print(
                    f"[ORG RETRY {cnt}] seq={seq} prov={prov} err={str(item.get('error',''))[:100]}",
                    flush=True,
                )
            now_t = time.time()
            if (now_t - last_status_flush[0]) >= 5.0:
                _write_organizer_status(
                    root_path,
                    state="running_doko_and_shelby",
                    stats=stats,
                    include_pending_media_text=include_pending_media_text,
                )
                last_status_flush[0] = now_t

    batches = 0
    try:
        while True:
            batches += 1
            if max_batches > 0 and batches > max_batches:
                break

            res = backfill_completed_chats(
                root_path,
                limit=max(2, int(batch_size)),
                apply=True,
                allow_api_calls=True,
                export_transcripts=export_transcripts,
                include_pending_media_text=include_pending_media_text,
                parallel_providers=True,
                providers=("doko", "shelby"),
                skip_write_on_local_fallback=True,
                exclude_seqs=excluded_seqs,
                vision_router=vr,
                on_item_done=_handle_progress,
            )

            proc_items = res.get("processed") or []
            if not proc_items:
                if watch_seconds > 0:
                    _write_organizer_status(
                        root_path,
                        state="watching_for_new",
                        stats=stats,
                        include_pending_media_text=include_pending_media_text,
                    )
                    time.sleep(watch_seconds)
                    continue
                _write_organizer_status(
                    root_path,
                    state="all_organized_done",
                    stats=stats,
                    include_pending_media_text=include_pending_media_text,
                )
                break

            done_in_batch = sum(1 for x in proc_items if x.get("status") in {"done", "empty"})
            if done_in_batch == 0:
                consec_zero = int(stats.get("_consecutive_zero_batches", 0)) + 1
                stats["_consecutive_zero_batches"] = consec_zero
                base_wait = min(120, 15 * (2 ** min(3, consec_zero - 1)))
                wait_sec = base_wait + random.randint(1, 5)
                _write_organizer_status(
                    root_path,
                    state="cooldown_backoff",
                    stats=stats,
                    last_error=f"Both Doko & Shelby failed this batch; sleeping {wait_sec}s before resume",
                    include_pending_media_text=include_pending_media_text,
                )
                print(f"[ORGANIZER] Batch yielded 0 successes; backing off {wait_sec}s (checkpoint safe)...", flush=True)
                time.sleep(wait_sec)
            else:
                stats["_consecutive_zero_batches"] = 0
                prev_done = int(stats.get("_last_brain_rebuild_done", 0))
                if (stats["done_this_run"] // 100) > (prev_done // 100):
                    stats["_last_brain_rebuild_done"] = stats["done_this_run"]
                    try:
                        rebuild_bot_brain(root_path)
                    except Exception as exc:
                        _LOGGER.debug("Periodic bot-brain rebuild failed: %s", exc)
    except KeyboardInterrupt:
        _write_organizer_status(
            root_path,
            state="paused_by_user",
            stats=stats,
            include_pending_media_text=include_pending_media_text,
        )
        print("\n[ORGANIZER] Paused cleanly by Ctrl+C. Checkpoint preserved.", flush=True)
    finally:
        stop_watchdog.set()
        try:
            wd_thread.join(timeout=2.0)
        except Exception:
            pass
        try:
            rebuild_bot_brain(root_path)
        except Exception as exc:
            _LOGGER.debug("Final bot-brain rebuild in organizer cleanup failed: %s", exc)
        try:
            if pid_path.is_file() and pid_path.read_text(encoding="utf-8", errors="ignore").strip() == str(os.getpid()):
                pid_path.unlink(missing_ok=True)
        except Exception:
            pass

    final_rem = count_remaining_organizable_chats(root_path, include_pending_media_text=include_pending_media_text)
    final_net = get_network_usage_summary(root_path)
    print(
        f"[ORGANIZER] Finished run: organized={stats['done_this_run']} (doko={stats['doko_done']}, shelby={stats['shelby_done']}) | "
        f"remaining={final_rem['remaining']} | total_net={final_net.get('total_mb', 0.0)} MB",
        flush=True,
    )
    return {
        "ok": True,
        "done_this_run": stats["done_this_run"],
        "doko_done": stats["doko_done"],
        "shelby_done": stats["shelby_done"],
        "remaining": final_rem["remaining"],
        "net_usage": final_net,
    }
