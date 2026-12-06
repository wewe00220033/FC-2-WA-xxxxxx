# -*- coding: utf-8 -*-
"""Master Architect & Dual Sequential Queue Orchestrator (01, 02, 03... oldest-first with 3 Gates)."""

from __future__ import annotations

import json
import logging
import pathlib
import re
import sqlite3
from typing import Any, Callable

from engines.chat_organizer import organize_chat_with_providers, render_organized_section_md
from engines.entity_memory import record_entity_fact
from engines.memory_compactor import compact_chat_messages, init_memory_fts, upsert_chat_memory
from engines.store import atomic_write_text, load_settings, now_iso, resolve_cfg_path
from guards.checkpoint_arbiter_guard import (
    init_checkpoint_table,
    load_cursor,
    pause_for_quota,
    save_cursor,
)
from guards.completeness_gate import (
    can_advance_cursor,
    evaluate_chat_completeness,
    write_chat_gate_report,
)

_LOGGER = logging.getLogger(__name__)


def _open_pipeline_db(db_path: pathlib.Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=15000;")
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
            priority_tier INTEGER NOT NULL DEFAULT 2,
            primary_topic TEXT NOT NULL DEFAULT '',
            report_path TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )
    cols = {r[1] for r in con.execute("PRAGMA table_info(queue_chats)").fetchall()}
    if "priority_tier" not in cols:
        con.execute("ALTER TABLE queue_chats ADD COLUMN priority_tier INTEGER NOT NULL DEFAULT 2;")
    con.execute("CREATE INDEX IF NOT EXISTS idx_qc_queue_seq ON queue_chats(queue_name, seq_num);")
    con.execute("CREATE INDEX IF NOT EXISTS idx_qc_queue_prio ON queue_chats(queue_name, priority_tier, seq_num);")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS media_items (
            msg_id INTEGER PRIMARY KEY,
            queue_seq_num INTEGER NOT NULL,
            chat_row_id INTEGER NOT NULL,
            media_type TEXT NOT NULL,
            rel_path TEXT NOT NULL,
            status TEXT NOT NULL,
            raw_text TEXT NOT NULL DEFAULT '',
            polished_text TEXT NOT NULL DEFAULT '',
            provider TEXT NOT NULL DEFAULT '',
            model TEXT NOT NULL DEFAULT '',
            error_note TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_mi_seq_status ON media_items(queue_seq_num, status);")
    init_checkpoint_table(con)
    init_memory_fts(con)
    return con


def _inspect_existing_queue_progress(con: sqlite3.Connection) -> tuple[int, int, int, int, int, int]:
    """Return (progressed_chats, progressed_media, total_q, text_cnt, media_cnt, biz_cnt) safely."""
    has_qc = int(
        con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='queue_chats'").fetchone()[0]
    )
    has_mi = int(
        con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='media_items'").fetchone()[0]
    )
    progressed_chats = (
        int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE status != 'pending'").fetchone()[0])
        if has_qc
        else 0
    )
    progressed_media = (
        int(
            con.execute(
                "SELECT COUNT(*) FROM media_items WHERE status IN ('done', 'untranscribable_empty')"
            ).fetchone()[0]
        )
        if has_mi
        else 0
    )
    total_q = int(con.execute("SELECT COUNT(*) FROM queue_chats").fetchone()[0]) if has_qc else 0
    text_cnt = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='text_queue'").fetchone()[0]) if has_qc else 0
    media_cnt = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='media_queue'").fetchone()[0]) if has_qc else 0
    biz_cnt = (
        int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='media_queue' AND priority_tier=1").fetchone()[0])
        if has_qc
        else 0
    )
    return progressed_chats, progressed_media, total_q, text_cnt, media_cnt, biz_cnt


def build_sequential_queues(
    root: str | pathlib.Path,
    *,
    db_path: pathlib.Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """
    Merge @lid chats via jid_map (25,340+ rows) and assign strict oldest-first sequential
    numbers (01, 02, 03...) across dual queues: text_queue and media_queue.
    Refuses to wipe an already-progressed queue or completed media cache unless `force=True`.
    """
    import json

    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    extracted_dir = resolve_cfg_path(root_path, settings, "extracted_dir")
    src_db = db_path or (extracted_dir / "w4b" / "decrypted" / "msgstore.db")
    if not src_db.is_file():
        raise FileNotFoundError(f"Decrypted msgstore.db not found: {src_db}")

    pipe_db_path = resolve_cfg_path(root_path, settings, "pipeline_db")
    if (not force) and pipe_db_path.is_file():
        chk_con = sqlite3.connect(f"file:{pipe_db_path.as_posix()}?mode=ro", uri=True)
        try:
            p_chats, p_media, total_q, text_cnt, media_cnt, biz_cnt = _inspect_existing_queue_progress(chk_con)
            if p_chats > 0 or p_media > 0:
                return {
                    "pipeline_db": str(pipe_db_path),
                    "skipped_existing_queues": True,
                    "progressed_chats": p_chats,
                    "progressed_media_items": p_media,
                    "total_canonical_chats": total_q,
                    "text_queue_count": text_cnt,
                    "media_queue_count": media_cnt,
                    "business_media_priority_count": biz_cnt,
                }
        finally:
            chk_con.close()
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

        # 2. Detect business chats dynamically from settings.pipeline.topic_detectors
        # Require incoming messages (from_me=0) or chat subject match so one-way auto-welcome greetings
        # sent by the store account to ads/spam never waste media quota as priority_tier=1.
        topic_map = settings.get("pipeline", {}).get("topic_detectors", {})
        all_kws = [kw for kws in topic_map.values() for kw in kws if kw]
        biz_re = re.compile("|".join(re.escape(k) for k in all_kws), re.I) if all_kws else None

        biz_cids: set[int] = set()
        if biz_re is not None:
            for cid_val, subj_val in src_con.execute("SELECT _id, COALESCE(subject, '') FROM chat"):
                if subj_val and biz_re.search(subj_val):
                    biz_cids.add(int(cid_val))
            for m_cid, m_from_me, m_txt in src_con.execute("SELECT chat_row_id, COALESCE(from_me, 0), text_data FROM message WHERE text_data IS NOT NULL"):
                if int(m_from_me or 0) == 0 and int(m_cid) not in biz_cids and biz_re.search(m_txt):
                    biz_cids.add(int(m_cid))

        # 3. Aggregate message counts/timestamps per chat row cleanly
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
                    "is_business": cid_i in biz_cids,
                }
                merged[canon_jid_id] = rec
            else:
                rec["chat_row_ids"].append(cid_i)
                if cid_i in biz_cids:
                    rec["is_business"] = True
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
    biz_media_cnt = 0
    empty_cnt = 0
    merged_lids_total = 0
    try:
        p_con.execute("BEGIN EXCLUSIVE;")
        p_chats, p_media, total_q, text_cnt_ex, media_cnt_ex, biz_cnt_ex = _inspect_existing_queue_progress(p_con)
        if (not force) and (p_chats > 0 or p_media > 0):
            p_con.rollback()
            return {
                "pipeline_db": str(pipe_db_path),
                "skipped_existing_queues": True,
                "progressed_chats": p_chats,
                "progressed_media_items": p_media,
                "total_canonical_chats": total_q,
                "text_queue_count": text_cnt_ex,
                "media_queue_count": media_cnt_ex,
                "business_media_priority_count": biz_cnt_ex,
            }
        p_con.execute("DELETE FROM queue_chats;")
        rows_to_insert: list[tuple[Any, ...]] = []
        for idx, rec in enumerate(ordered, 1):
            has_media = (rec["voices_count"] > 0) or (rec["images_count"] > 0)
            qname = "media_queue" if has_media else "text_queue"
            if has_media:
                media_cnt += 1
                prio_tier = 1 if rec.get("is_business") else 2
                if prio_tier == 1:
                    biz_media_cnt += 1
            else:
                text_cnt += 1
                prio_tier = 0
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
                prio_tier,
                "",
                "",
                ts,
            ))

        p_con.executemany(
            """
            INSERT INTO queue_chats (
                seq_num, queue_name, chat_row_id, canonical_jid_row_id, canonical_jid,
                merged_lids_json, first_ts, last_ts, messages_count, voices_count,
                images_count, status, priority_tier, primary_topic, report_path, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
        "business_media_priority_count": biz_media_cnt,
        "empty_chats_count": empty_cnt,
        "merged_lid_chats": merged_lids_total,
    }


def _get_cached_vision_router(root_path: pathlib.Path) -> Any:
    """Return a shared VisionRouter instance per workspace so pacing/cooldowns stay consistent."""
    from engines.vision_router import VisionRouter

    if not hasattr(_get_cached_vision_router, "_cache"):
        _get_cached_vision_router._cache = {}
    key = str(root_path)
    vr = _get_cached_vision_router._cache.get(key)
    if vr is None:
        vr = VisionRouter.from_project(root_path)
        _get_cached_vision_router._cache[key] = vr
    return vr


def _export_chat_transcript_md(
    root_path: pathlib.Path,
    settings: dict[str, Any],
    *,
    seq_num: int,
    chat_row_id: int,
    compacted: dict[str, Any],
    media_notes: list[dict[str, Any]],
    organized_res: dict[str, Any] | None = None,
) -> pathlib.Path | None:
    """Export anonymized readable transcript + AI organization + media extraction into archive/transcripts/."""
    if not (media_notes or compacted.get("compacted_messages_count", 0) > 0):
        return None
    t_dir = resolve_cfg_path(root_path, settings, "transcripts_dir") if "transcripts_dir" in settings.get("paths", {}) else (root_path / "archive" / "transcripts")
    t_dir.mkdir(parents=True, exist_ok=True)
    topic = re.sub(r"[^a-zA-Z0-9_-]", "_", (compacted.get("primary_topic") or "general"))
    out_path = t_dir / f"chat_{seq_num:05d}_id_{chat_row_id}_{topic}.md"
    lines = [
        f"# محادثة رقم `{seq_num:05d}` (`chat_{chat_row_id}`)",
        "",
        f"- **التصنيف الأساسي:** `{compacted.get('primary_topic') or 'general'}`",
        f"- **المواضيع المكتشفة:** `{', '.join(compacted.get('detected_topics') or []) or 'general'}`",
        f"- **إجمالي الرسائل النصية:** `{compacted.get('raw_messages_count', 0)}` (المضغوط: `{compacted.get('compacted_messages_count', 0)}`)",
        f"- **ملفات الميديا المستخرجة:** `{len(media_notes)}`",
        "",
    ]
    if organized_res and organized_res.get("organized"):
        lines.append(render_organized_section_md(organized_res))
    if compacted.get("polished_compacted"):
        lines.extend(["## 💬 ملخص النصوص المنظّم", "", compacted["polished_compacted"], ""])
    if media_notes:
        lines.extend(["## 🎧👁️ تفريغ الفويسات وقراءة الصور", ""])
        for item in media_notes:
            tag = "فويس" if item["media_type"] == "voice" else "صورة"
            lines.append(f"### [{tag}] رسالة `#{item['msg_id']}` (`{item['status']}` — `{item.get('provider') or item.get('model') or 'local'}`)")
            txt = item.get("polished_text") or item.get("raw_text") or item.get("error_note") or ""
            if txt:
                lines.append(txt)
            lines.append("")
    from guards.public_repo_sanitizer import active_public_rules, sanitize_public_text

    final_md, _ = sanitize_public_text("\n".join(lines).strip() + "\n", rules=active_public_rules(root_path))
    atomic_write_text(out_path, final_md)
    return out_path


def run_queue_batch(
    root: str | pathlib.Path,
    *,
    queue_name: str = "text_queue",
    batch_size: int = 10,
    dry_run: bool = True,
    allow_api_calls: bool = False,
    voice_fn: Callable[[pathlib.Path], dict[str, Any]] | None = None,
    vision_fn: Callable[[pathlib.Path], dict[str, Any]] | None = None,
    chat_organize_fn: Callable[[str], dict[str, Any]] | None = None,
    export_transcripts: bool = False,
    db_path: pathlib.Path | None = None,
    force_reorganize_below_version: int = 0,
    voices_only: bool = False,
) -> dict[str, Any]:
    """
    Execute a strict sequential batch (priority_tier ASC, seq_num ASC) through Architect Workers + 3 Gates.
    With dry_run=True or allow_api_calls=False, ZERO external voice/vision API calls are ever triggered.
    With voices_only=True, images are left untouched (zero vision calls) and the chat is parked as
    'voices_done_images_pending' so a later full pass finishes the images.
    """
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
    quota_paused = False
    try:
        has_mm = bool(
            src_con.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='message_media'"
            ).fetchone()[0]
        )

        # Pick pending items strictly by priority_tier ASC, seq_num ASC
        cursor = load_cursor(p_con, queue_name)
        pickable_statuses = ['pending', 'dry_run_audited', 'paused_quota', 'blocked_pending_media', 'paused_with_failures']
        if not voices_only:
            # Resume chats whose voices finished in a voices-only pass so their images get completed now
            pickable_statuses.append('voices_done_images_pending')
        status_placeholders = ",".join("?" for _ in pickable_statuses)
        rows = p_con.execute(
            f"""
            SELECT seq_num, chat_row_id, canonical_jid, merged_lids_json, messages_count
            FROM queue_chats
            WHERE queue_name = ? AND status IN ({status_placeholders})
            ORDER BY priority_tier ASC, seq_num ASC
            LIMIT ?
            """,
            (queue_name, *pickable_statuses, int(batch_size)),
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

            voices_status: list[dict[str, Any]] = []
            images_status: list[dict[str, Any]] = []
            images_deferred = 0
            media_notes: list[dict[str, Any]] = []
            extra_media_msgs: list[dict[str, Any]] = []

            if has_mm:
                existing_mi: dict[int, tuple[str, str, str, str, str]] = {}
                for mi_id, mi_st, mi_raw, mi_pol, mi_prov, mi_mod in p_con.execute(
                    "SELECT msg_id, status, raw_text, polished_text, provider, model FROM media_items "
                    "WHERE queue_seq_num = ? OR chat_row_id = ?",
                    (int(seq_num), int(cid)),
                ).fetchall():
                    existing_mi[int(mi_id)] = (str(mi_st), str(mi_raw), str(mi_pol), str(mi_prov), str(mi_mod))

                mm_rows = src_con.execute(
                    f"""
                    SELECT m._id, m.from_me, m.timestamp, m.message_type, mm.file_path
                    FROM message m
                    JOIN message_media mm ON mm.message_row_id = m._id
                    WHERE m.chat_row_id IN ({placeholders}) AND m.message_type IN (1, 2)
                    ORDER BY m.timestamp ASC, m._id ASC
                    """,
                    all_cids,
                ).fetchall()
                for mid, from_me, m_ts, mtype, fpath in mm_rows:
                    mid_i = int(mid)
                    m_kind = "voice" if int(mtype) == 2 else "image"
                    rel_norm = str(fpath or "").replace("\\", "/")
                    abs_path = (w4b_dir / rel_norm) if rel_norm else pathlib.Path("")
                    exists = bool(rel_norm and abs_path.is_file())

                    if voices_only and m_kind == "image":
                        pre_cached = existing_mi.get(mid_i)
                        if not (pre_cached and pre_cached[0] in {"done", "missing_on_disk", "untranscribable_empty"}):
                            images_deferred += 1
                            continue

                    cached = existing_mi.get(mid_i)
                    if cached and cached[0] in {"done", "missing_on_disk", "untranscribable_empty"}:
                        st_final, raw_t, pol_t, prov_t, mod_t = cached
                        item_state = {"msg_id": mid_i, "relative_path": rel_norm, "status": st_final}
                        if st_final == "done" and (pol_t or raw_t):
                            extra_media_msgs.append({"msg_id": mid_i, "from_me": bool(from_me), "timestamp": int(m_ts or 0), "message_type": int(mtype), "text_data": f"[{m_kind}] {pol_t or raw_t}"})
                            media_notes.append({"msg_id": mid_i, "media_type": m_kind, "status": st_final, "raw_text": raw_t, "polished_text": pol_t, "provider": prov_t, "model": mod_t, "error_note": ""})
                    elif dry_run or not allow_api_calls:
                        item_state = {
                            "msg_id": mid_i,
                            "relative_path": rel_norm,
                            "status": ("deferred_dry_run" if dry_run else "pending") if exists else "missing_on_disk",
                        }
                    else:
                        if not exists:
                            res_m = {"status": "missing_on_disk", "raw": "", "polished": "", "provider": "disk", "model": "", "error": "missing_on_disk"}
                        elif m_kind == "voice":
                            if voice_fn is not None:
                                res_m = voice_fn(abs_path)
                            else:
                                from voice_transcriber.bridge_worker import process_voice_item_guarded
                                res_m = process_voice_item_guarded(abs_path, allow_api_calls=True)
                        else:
                            if vision_fn is not None:
                                res_m = vision_fn(abs_path)
                            else:
                                vr = _get_cached_vision_router(root_path)
                                res_m = vr.analyze_image(abs_path)

                        st_now = str(res_m.get("status", "failed"))
                        raw_t = str(res_m.get("raw") or res_m.get("text") or "")
                        pol_t = str(res_m.get("polished") or res_m.get("text") or raw_t)
                        prov_t = str(res_m.get("provider") or ("gemini_voice" if m_kind == "voice" else ""))
                        mod_t = str(res_m.get("model") or "")
                        err_t = str(res_m.get("error") or "")

                        # Avoid stalling the sequential queue on silent/empty/safety-blocked media after retry or tiny audio clip
                        if st_now == "failed" and any(tok in err_t for tok in ("رد بدون نص", "رفض المحتوى", "empty", "BLOCKED")):
                            tiny_audio = m_kind == "voice" and exists and abs_path.stat().st_size <= 4096
                            already_failed = bool(cached and cached[0] == "failed")
                            if tiny_audio or already_failed:
                                st_now = "untranscribable_empty"
                                pol_t = "[فويس صامت / غير قابل للتفريغ]" if m_kind == "voice" else "[صورة غير مقروءة / مرفوضة]"

                        if st_now == "paused_quota":
                            quota_paused = True
                            p_con.execute("BEGIN IMMEDIATE;")
                            try:
                                pause_for_quota(
                                    p_con,
                                    queue_name=queue_name,
                                    last_seq_num=int(seq_num),
                                    last_chat_row_id=int(cid),
                                    last_media_msg_id=mid_i,
                                    reason=err_t or "gemini_quota_exhausted",
                                )
                                p_con.commit()
                            except Exception:
                                p_con.rollback()
                                raise
                            item_state = {"msg_id": mid_i, "relative_path": rel_norm, "status": "paused_quota"}
                        else:
                            p_con.execute("BEGIN IMMEDIATE;")
                            try:
                                p_con.execute(
                                    """
                                    INSERT INTO media_items (
                                        msg_id, queue_seq_num, chat_row_id, media_type, rel_path, status,
                                        raw_text, polished_text, provider, model, error_note, updated_at
                                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                    ON CONFLICT(msg_id) DO UPDATE SET
                                        queue_seq_num = excluded.queue_seq_num,
                                        chat_row_id = excluded.chat_row_id,
                                        status = excluded.status, raw_text = excluded.raw_text,
                                        polished_text = excluded.polished_text, provider = excluded.provider,
                                        model = excluded.model, error_note = excluded.error_note,
                                        updated_at = excluded.updated_at
                                    """,
                                    (mid_i, int(seq_num), int(cid), m_kind, rel_norm, st_now, raw_t, pol_t, prov_t, mod_t, err_t, now_iso()),
                                )
                                p_con.commit()
                            except Exception:
                                p_con.rollback()
                                raise
                            item_state = {"msg_id": mid_i, "relative_path": rel_norm, "status": st_now}
                            if st_now == "done" and (pol_t or raw_t):
                                extra_media_msgs.append({"msg_id": mid_i, "from_me": bool(from_me), "timestamp": int(m_ts or 0), "message_type": int(mtype), "text_data": f"[{m_kind}] {pol_t or raw_t}"})
                                media_notes.append({"msg_id": mid_i, "media_type": m_kind, "status": st_now, "raw_text": raw_t, "polished_text": pol_t, "provider": prov_t, "model": mod_t, "error_note": err_t})

                    if m_kind == "voice":
                        voices_status.append(item_state)
                    else:
                        images_status.append(item_state)
                    if quota_paused:
                        break

            combined_msgs = sorted(messages + extra_media_msgs, key=lambda x: (x.get("timestamp", 0), x.get("msg_id", 0)))
            compacted = compact_chat_messages(messages=combined_msgs, settings=settings, root_path=root_path)

            real_jid = str(canon_jid or f"chat_{cid}")
            report = evaluate_chat_completeness(
                seq_num=int(seq_num),
                chat_row_id=int(cid),
                canonical_jid=real_jid,
                queue_name=queue_name,
                merged_lids=merged_lids,
                messages_total=len(combined_msgs),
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

            organized_res: dict[str, Any] | None = None
            # In voices-only passes with deferred images, postpone the organizer to the full pass.
            if (not dry_run) and allow_api_calls and report["gate_1_passed"] and images_deferred == 0 and (media_notes or compacted.get("raw_messages_count", 0) > 0):
                if chat_organize_fn is None:
                    try:
                        mem_row = p_con.execute(
                            "SELECT ai_organized_json FROM chat_memories WHERE seq_num = ? AND chat_row_id = ?",
                            (int(seq_num), int(cid)),
                        ).fetchone()
                        if mem_row and mem_row[0]:
                            cached_org = json.loads(str(mem_row[0]))
                            if isinstance(cached_org, dict) and cached_org.get("status") == "done" and isinstance(cached_org.get("organized"), dict):
                                cached_ver = int(cached_org.get("organizer_version") or 1)
                                raw_msg_cnt = int(compacted.get("raw_messages_count", 0))
                                force_reorg = (
                                    force_reorganize_below_version > 0
                                    and raw_msg_cnt > 60
                                    and cached_ver < force_reorganize_below_version
                                )
                                if not force_reorg:
                                    organized_res = cached_org
                    except Exception:
                        organized_res = None

                if organized_res is None:
                    vr_org = None if chat_organize_fn is not None else _get_cached_vision_router(root_path)
                    organized_res = organize_chat_with_providers(
                        seq_num=int(seq_num),
                        chat_row_id=int(cid),
                        combined_messages=combined_msgs,
                        compacted=compacted,
                        media_notes=media_notes,
                        allow_api_calls=True,
                        ask_fn=chat_organize_fn,
                        vision_router=vr_org,
                        root_path=root_path,
                    )
                report["chat_organizer"] = {
                    "status": organized_res.get("status", "local_fallback"),
                    "provider": organized_res.get("provider", "local"),
                    "model": organized_res.get("model", ""),
                    "role_guess": (organized_res.get("organized") or {}).get("role_guess", ""),
                }
                if organized_res.get("status") == "done":
                    org_data = organized_res.get("organized") or {}
                    sum_q = str(org_data.get("summary_ar") or "").strip()
                    if sum_q:
                        try:
                            record_entity_fact(
                                root_path,
                                entity_key=f"chat_{cid}",
                                category="about",
                                fact_text=sum_q[:280],
                                source_seq=int(seq_num),
                                source_quote=sum_q[:380],
                                confidence="observed",
                            )
                        except Exception as exc:
                            _LOGGER.warning("record_entity_fact skipped for seq=%s: %s", seq_num, exc)

            rep_path = write_chat_gate_report(root_path, report)
            if export_transcripts and not dry_run and allow_api_calls:
                _export_chat_transcript_md(
                    root_path,
                    settings,
                    seq_num=int(seq_num),
                    chat_row_id=int(cid),
                    compacted=compacted,
                    media_notes=media_notes,
                    organized_res=organized_res,
                )

            p_con.execute("BEGIN IMMEDIATE;")
            try:
                if quota_paused:
                    new_status = "paused_quota"
                elif images_deferred > 0 and report["gate_1_passed"]:
                    new_status = "voices_done_images_pending"
                else:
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
                        canonical_jid=str(canon_jid or f"chat_{cid}"),
                        compacted=compacted,
                        ai_organized=organized_res,
                        root_path=root_path,
                    )
                if not (queue_name == "media_queue" and dry_run) and not quota_paused:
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
            except Exception:
                p_con.rollback()
                raise

            # For media_queue dry-run, audit items sequentially without halting on pending media
            if queue_name == "media_queue" and dry_run:
                prev_report = None
            else:
                prev_report = report

            processed.append({
                "seq_num": int(seq_num),
                "chat_row_id": int(cid),
                "status": new_status if (quota_paused or images_deferred > 0) else report["status"],
                "images_deferred": images_deferred,
                "primary_topic": compacted["primary_topic"],
                "raw_msgs": compacted["raw_messages_count"],
                "compacted_msgs": compacted["compacted_messages_count"],
                "noise_dropped": compacted["greeting_noise_dropped"],
                "voices_expected": report["voices_expected"],
                "images_expected": report["images_expected"],
                "chat_organizer_status": (organized_res or {}).get("status", "skipped"),
                "chat_organizer_provider": (organized_res or {}).get("provider", ""),
                "report": rep_path.name,
            })
            if quota_paused:
                break
    finally:
        src_con.close()
        p_con.close()

    return {
        "queue_name": queue_name,
        "dry_run": dry_run,
        "allow_api_calls": allow_api_calls,
        "quota_paused": quota_paused,
        "processed_count": len(processed),
        "items": processed,
    }


def search_memory_fts(
    root: str | pathlib.Path,
    query: str,
    limit: int = 10,
    *,
    include_snippets: bool = False,
) -> list[dict[str, Any]]:
    """Query compacted conversation memories instantaneously using SQLite FTS5."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db_path = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db_path.is_file():
        return []
    con = sqlite3.connect(f"file:{pipe_db_path}?mode=ro", uri=True)
    con.execute("PRAGMA busy_timeout=15000;")
    try:
        rows = con.execute(
            """
            SELECT m.seq_num, m.chat_row_id, m.primary_topic, m.raw_count, m.compacted_count, m.summary_text
            FROM chat_memories_fts f
            JOIN chat_memories m ON f.rowid = m.seq_num
            WHERE chat_memories_fts MATCH ?
            LIMIT ?
            """,
            (query, int(limit)),
        ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            item: dict[str, Any] = {
                "seq_num": int(r[0]),
                "chat_row_id": int(r[1]),
                "primary_topic": str(r[2]),
                "raw_count": int(r[3]),
                "compacted_count": int(r[4]),
            }
            if include_snippets:
                from guards.public_repo_sanitizer import active_public_rules, sanitize_public_text

                safe_snip, _ = sanitize_public_text(str(r[5] or "")[:240], rules=active_public_rules(root_path))
                item["snippet"] = safe_snip
            out.append(item)
        return out
    finally:
        con.close()
