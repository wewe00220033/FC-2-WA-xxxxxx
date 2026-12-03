# -*- coding: utf-8 -*-
"""Gate 3: Atomic SQLite checkpoint/resume cursor guard & dual-judge consensus connector."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from engines.decision_arbiter import JudgeVote, evaluate_consensus
from engines.store import now_iso


def init_checkpoint_table(con: sqlite3.Connection) -> None:
    """Create checkpoint table storing exact per-queue pause/resume cursors."""
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS pipeline_checkpoints (
            queue_name TEXT PRIMARY KEY,
            last_seq_num INTEGER NOT NULL DEFAULT 0,
            last_chat_row_id INTEGER NOT NULL DEFAULT 0,
            last_media_msg_id INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'ready',
            pause_reason TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )


def save_cursor(
    con: sqlite3.Connection,
    *,
    queue_name: str,
    last_seq_num: int,
    last_chat_row_id: int,
    last_media_msg_id: int = 0,
    status: str = "running",
    pause_reason: str = "",
) -> dict[str, Any]:
    """Persist atomic queue cursor so workers resume from exact stopped message/voice."""
    ts = now_iso()
    init_checkpoint_table(con)
    con.execute(
        """
        INSERT INTO pipeline_checkpoints (
            queue_name, last_seq_num, last_chat_row_id, last_media_msg_id, status, pause_reason, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(queue_name) DO UPDATE SET
            last_seq_num = excluded.last_seq_num,
            last_chat_row_id = excluded.last_chat_row_id,
            last_media_msg_id = excluded.last_media_msg_id,
            status = excluded.status,
            pause_reason = excluded.pause_reason,
            updated_at = excluded.updated_at
        """,
        (queue_name, last_seq_num, last_chat_row_id, last_media_msg_id, status, pause_reason, ts),
    )
    return {
        "queue_name": queue_name,
        "last_seq_num": last_seq_num,
        "last_chat_row_id": last_chat_row_id,
        "last_media_msg_id": last_media_msg_id,
        "status": status,
        "pause_reason": pause_reason,
        "updated_at": ts,
    }


def load_cursor(con: sqlite3.Connection, queue_name: str) -> dict[str, Any]:
    """Load exact resume point for a queue."""
    init_checkpoint_table(con)
    row = con.execute(
        "SELECT last_seq_num, last_chat_row_id, last_media_msg_id, status, pause_reason, updated_at "
        "FROM pipeline_checkpoints WHERE queue_name = ?",
        (queue_name,),
    ).fetchone()
    if not row:
        return {
            "queue_name": queue_name,
            "last_seq_num": 0,
            "last_chat_row_id": 0,
            "last_media_msg_id": 0,
            "status": "ready",
            "pause_reason": "",
            "updated_at": "",
        }
    return {
        "queue_name": queue_name,
        "last_seq_num": int(row[0]),
        "last_chat_row_id": int(row[1]),
        "last_media_msg_id": int(row[2]),
        "status": str(row[3]),
        "pause_reason": str(row[4]),
        "updated_at": str(row[5]),
    }


def pause_for_quota(
    con: sqlite3.Connection,
    *,
    queue_name: str,
    last_seq_num: int,
    last_chat_row_id: int,
    last_media_msg_id: int,
    reason: str = "gemini_quota_exhausted",
) -> dict[str, Any]:
    """Pause pipeline safely on rate/quota exhaustion with exact resume coordinates."""
    return save_cursor(
        con,
        queue_name=queue_name,
        last_seq_num=last_seq_num,
        last_chat_row_id=last_chat_row_id,
        last_media_msg_id=last_media_msg_id,
        status="paused_quota",
        pause_reason=reason,
    )


def verify_topic_consensus_gate(
    root: str,
    *,
    gemini_choice: str,
    gemini_prob: float,
    gemini_conf: float,
    jev_choice: str,
    jev_prob: float,
    jev_conf: float,
    gemini_probabilities: dict[str, float] | None = None,
    jev_probabilities: dict[str, float] | None = None,
    high_stakes: bool = False,
) -> dict[str, Any]:
    """Run Gate 3 dual-judge arbitration before committing high-stakes classifications."""
    res = evaluate_consensus(
        root,
        vote_a=JudgeVote("gemini_decision_1", gemini_choice, gemini_prob, gemini_conf, dict(gemini_probabilities or {})),
        vote_b=JudgeVote("jev_ai", jev_choice, jev_prob, jev_conf, dict(jev_probabilities or {})),
        require_distribution=high_stakes,
    )
    status = str(res.get("status") or "ESCALATE_ARBITER")
    return {
        "gate_3_decision": status,
        "needs_third_arbiter": status != "AUTO_APPROVED",
        "details": json.loads(json.dumps(res)),
    }
