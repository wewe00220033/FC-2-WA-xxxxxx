# -*- coding: utf-8 -*-
"""Bi-Temporal SQLite Fact Ledger (Graphiti Pattern) & Zero-Delete `memory-lint` (n8n-io/nod inspired)."""

from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import re
import sqlite3
from typing import Any

from engines.store import load_settings, resolve_cfg_path

MAX_QUOTE_CHARS = 400
VALID_TIERS = ("tentative", "observed", "stated", "superseded", "archived")
PRESERVED_DOMAINS = {"completed_transaction", "price_snapshot", "payment_event"}

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS temporal_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id TEXT NOT NULL,
    fact_domain TEXT NOT NULL,
    fact_key TEXT NOT NULL,
    fact_value_json TEXT NOT NULL,
    norm_value_hash TEXT NOT NULL,
    confidence_tier TEXT NOT NULL CHECK(confidence_tier IN ('tentative','observed','stated','superseded','archived')),
    confirmation_count INTEGER NOT NULL DEFAULT 1,
    source_chat_seq INTEGER DEFAULT 0,
    source_msg_id INTEGER DEFAULT 0,
    source_quote TEXT NOT NULL CHECK(length(source_quote) > 0 AND length(source_quote) <= 400),
    valid_at TEXT NOT NULL,
    invalid_at TEXT,
    recorded_at TEXT NOT NULL,
    superseded_by INTEGER REFERENCES temporal_facts(id)
);
CREATE INDEX IF NOT EXISTS idx_tf_lookup ON temporal_facts(entity_id, fact_domain, fact_key, invalid_at);
CREATE INDEX IF NOT EXISTS idx_tf_valid ON temporal_facts(entity_id, fact_domain, fact_key, valid_at, recorded_at);

CREATE TABLE IF NOT EXISTS temporal_fact_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    fact_id INTEGER NOT NULL REFERENCES temporal_facts(id),
    event_type TEXT NOT NULL,
    event_at TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT ''
);
"""


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(ts: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))


def _resolve_db_path(root: str | pathlib.Path) -> pathlib.Path:
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    if "pipeline_db" in settings.get("paths", {}):
        return resolve_cfg_path(root_path, settings, "pipeline_db")
    return root_path / "state" / "pipeline.db"


def _connect(db_path: pathlib.Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA foreign_keys=ON;")
    con.executescript(_SCHEMA_SQL)
    return con


def _norm_hash(val: Any) -> str:
    if isinstance(val, (dict, list)):
        raw = json.dumps(val, ensure_ascii=False, sort_keys=True)
    else:
        raw = re.sub(r"\s+", " ", str(val or "").strip().lower())
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def record_temporal_fact(
    root: str | pathlib.Path,
    *,
    entity_id: str,
    fact_domain: str,
    fact_key: str,
    fact_value: Any,
    source_quote: str,
    valid_at: str | None = None,
    recorded_at: str | None = None,
    confidence_tier: str = "tentative",
    source_chat_seq: int = 0,
    source_msg_id: int = 0,
    db_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    """
    Record a bi-temporal fact preserving full historical timeline:
      - Requires bounded verbatim citation (`<= 400` chars) and blocks secret tokens.
      - Identical active value increments `confirmation_count` and promotes `tentative -> observed` at >= 2.
      - Changed active value inserts the new row FIRST and sets old `invalid_at = new.valid_at` + `superseded_by = new_id`.
    """
    q_clean = re.sub(r"\b(?:sk-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{20,}|\d{8,11}:AA[A-Za-z0-9_-]{25,}|gh[pousr]_[A-Za-z0-9]{16,})\b", "[REDACTED_TOKEN]", (source_quote or "").strip())[:MAX_QUOTE_CHARS]
    if not q_clean:
        raise ValueError("Quote-backed provenance required: source_quote cannot be empty")
    if confidence_tier not in ("tentative", "observed", "stated"):
        raise ValueError(f"Invalid initial confidence_tier: {confidence_tier}")

    v_at = valid_at or _utc_now()
    r_at = recorded_at or _utc_now()
    val_json = json.dumps(fact_value, ensure_ascii=False, sort_keys=True)
    n_hash = _norm_hash(fact_value)

    con = _connect(db_path or _resolve_db_path(root))
    try:
        con.execute("BEGIN IMMEDIATE;")
        active = con.execute(
            """
            SELECT id, norm_value_hash, confidence_tier, confirmation_count
            FROM temporal_facts
            WHERE entity_id = ? AND fact_domain = ? AND fact_key = ? AND invalid_at IS NULL
            ORDER BY valid_at DESC, id DESC LIMIT 1
            """,
            (entity_id, fact_domain, fact_key),
        ).fetchone()

        if active and active["norm_value_hash"] == n_hash:
            new_cnt = int(active["confirmation_count"]) + 1
            cur_tier = str(active["confidence_tier"])
            new_tier = "observed" if (cur_tier == "tentative" and new_cnt >= 2) else cur_tier
            if confidence_tier == "stated":
                new_tier = "stated"
            con.execute(
                "UPDATE temporal_facts SET confirmation_count = ?, confidence_tier = ?, recorded_at = ? WHERE id = ?",
                (new_cnt, new_tier, r_at, int(active["id"])),
            )
            con.execute(
                "INSERT INTO temporal_fact_events(fact_id, event_type, event_at, details) VALUES (?, 'confirmed', ?, ?)",
                (int(active["id"]), r_at, f"count={new_cnt},tier={new_tier}"),
            )
            con.commit()
            return {"action": "confirmed", "fact_id": int(active["id"]), "confidence_tier": new_tier, "confirmation_count": new_cnt}

        cur = con.execute(
            """
            INSERT INTO temporal_facts (
                entity_id, fact_domain, fact_key, fact_value_json, norm_value_hash,
                confidence_tier, confirmation_count, source_chat_seq, source_msg_id,
                source_quote, valid_at, invalid_at, recorded_at, superseded_by
            ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, NULL, ?, NULL)
            """,
            (entity_id, fact_domain, fact_key, val_json, n_hash, confidence_tier, int(source_chat_seq), int(source_msg_id), q_clean, v_at, r_at),
        )
        new_id = int(cur.lastrowid)
        con.execute(
            "INSERT INTO temporal_fact_events(fact_id, event_type, event_at, details) VALUES (?, 'recorded', ?, ?)",
            (new_id, r_at, f"valid_at={v_at}"),
        )
        sup_id = None
        if active:
            sup_id = int(active["id"])
            con.execute(
                "UPDATE temporal_facts SET invalid_at = ?, confidence_tier = 'superseded', superseded_by = ? WHERE id = ?",
                (v_at, new_id, sup_id),
            )
            con.execute(
                "INSERT INTO temporal_fact_events(fact_id, event_type, event_at, details) VALUES (?, 'superseded', ?, ?)",
                (sup_id, r_at, f"superseded_by={new_id}"),
            )
        con.commit()
        return {
            "action": "superseded" if sup_id else "created",
            "fact_id": new_id,
            "superseded_fact_id": sup_id,
            "confidence_tier": confidence_tier,
        }
    finally:
        con.close()


def get_fact_as_of(
    root: str | pathlib.Path,
    *,
    entity_id: str,
    fact_domain: str,
    fact_key: str,
    as_of: str,
    known_at: str | None = None,
    db_path: pathlib.Path | None = None,
) -> dict[str, Any] | None:
    """Query the exact fact valid at business timestamp `as_of` (and optionally recorded by `known_at`)."""
    con = _connect(db_path or _resolve_db_path(root))
    try:
        params: list[Any] = [entity_id, fact_domain, fact_key, as_of, as_of]
        known_clause = ""
        if known_at:
            known_clause = " AND recorded_at <= ?"
            params.append(known_at)
        row = con.execute(
            f"""
            SELECT id, fact_value_json, confidence_tier, valid_at, invalid_at, recorded_at, superseded_by, source_quote
            FROM temporal_facts
            WHERE entity_id = ? AND fact_domain = ? AND fact_key = ?
              AND valid_at <= ? AND (invalid_at IS NULL OR invalid_at > ?)
              AND confidence_tier != 'archived'
              {known_clause}
            ORDER BY valid_at DESC, recorded_at DESC, id DESC
            LIMIT 1
            """,
            params,
        ).fetchone()
    finally:
        con.close()
    if not row:
        return None
    return {
        "fact_id": int(row["id"]),
        "fact_value": json.loads(row["fact_value_json"]),
        "confidence_tier": str(row["confidence_tier"]),
        "valid_at": row["valid_at"],
        "invalid_at": row["invalid_at"],
        "recorded_at": row["recorded_at"],
        "superseded_by": row["superseded_by"],
        "source_quote": row["source_quote"],
    }


def run_memory_lint(
    root: str | pathlib.Path,
    *,
    stale_days: int = 60,
    now_iso: str | None = None,
    dry_run: bool = False,
    db_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    """
    Archive stale uncorroborated `tentative`/`observed` facts older than `stale_days` (default 60).
    Never deletes historical rows and never expires `stated` facts or preserved transaction snapshots.
    """
    now_dt = _parse_iso(now_iso) if now_iso else datetime.datetime.now(datetime.timezone.utc)
    cutoff_iso = (now_dt - datetime.timedelta(days=int(stale_days))).strftime("%Y-%m-%dT%H:%M:%SZ")
    now_str = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    con = _connect(db_path or _resolve_db_path(root))
    try:
        candidates = con.execute(
            """
            SELECT id, entity_id, fact_domain, fact_key, confidence_tier, recorded_at
            FROM temporal_facts
            WHERE confidence_tier IN ('tentative', 'observed')
              AND confirmation_count < 2
              AND invalid_at IS NULL
              AND recorded_at < ?
            """,
            (cutoff_iso,),
        ).fetchall()

        eligible = [dict(r) for r in candidates if str(r["fact_domain"]) not in PRESERVED_DOMAINS]
        if dry_run or not eligible:
            return {"dry_run": dry_run, "cutoff_iso": cutoff_iso, "eligible_count": len(eligible), "archived_ids": [r["id"] for r in eligible]}

        con.execute("BEGIN IMMEDIATE;")
        archived_ids: list[int] = []
        for item in eligible:
            fid = int(item["id"])
            con.execute("UPDATE temporal_facts SET confidence_tier = 'archived', invalid_at = ? WHERE id = ?", (now_str, fid))
            con.execute(
                "INSERT INTO temporal_fact_events(fact_id, event_type, event_at, details) VALUES (?, 'archived_stale', ?, ?)",
                (fid, now_str, f"stale>{stale_days}d"),
            )
            archived_ids.append(fid)
        con.commit()
        return {"dry_run": False, "cutoff_iso": cutoff_iso, "eligible_count": len(archived_ids), "archived_ids": archived_ids}
    finally:
        con.close()
