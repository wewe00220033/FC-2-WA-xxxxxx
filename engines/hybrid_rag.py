# -*- coding: utf-8 -*-
"""
Derived Hybrid RAG Engine (`T27-07` + `T27-08`):
Rebuildable SQLite FTS5 + Arabizi normalizer + bi-temporal entity fact join inside `state/rag_index.db`.
Zero PyTorch dependencies; integrates optional external vector scores seamlessly via callback/mapping.
"""

from __future__ import annotations

import json
import pathlib
import re
import sqlite3
from typing import Any

from engines.domain_registry import get_hybrid_rag_spec
from engines.pricing_calculator import load_dialect_glossary
from engines.store import load_settings, now_iso, read_json, resolve_cfg_path
from guards.public_repo_sanitizer import scrub_national_ids_and_secrets

_ARABIC_NORM = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"})
_DIACRITICS_RE = re.compile(r"[\u064b-\u065f\u0670\u0640]")
_TOKEN_RE = re.compile(r"[\w\u0621-\u064a]+", re.UNICODE)

_RAG_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS rag_docs (
    doc_id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    topic TEXT NOT NULL DEFAULT '',
    entity_id TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    body_clean TEXT NOT NULL,
    norm_body TEXT NOT NULL,
    quote_excerpt TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rag_type ON rag_docs(source_type, topic);
CREATE INDEX IF NOT EXISTS idx_rag_entity ON rag_docs(entity_id);
CREATE VIRTUAL TABLE IF NOT EXISTS rag_fts USING fts5(
    doc_id UNINDEXED,
    source_type UNINDEXED,
    title,
    norm_body,
    tokenize='unicode61'
);
"""


def _rag_db_path(root: str | pathlib.Path, db_path: pathlib.Path | None = None) -> pathlib.Path:
    if db_path is not None:
        return pathlib.Path(db_path).resolve()
    root_path = pathlib.Path(root).resolve()
    spec = get_hybrid_rag_spec(root_path)
    rel = pathlib.Path(spec["db_path"])
    return rel if rel.is_absolute() else (root_path / rel).resolve()


def _connect_rag(dbp: pathlib.Path) -> sqlite3.Connection:
    dbp.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(dbp), timeout=15.0)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=10000;")
    con.executescript(_RAG_SCHEMA_SQL)
    return con


def normalize_arabizi_text(root: str | pathlib.Path | None, text: str) -> str:
    """Normalize Arabic diacritics and expand Arabizi tokens via config/dialect_glossary.json."""
    raw = str(text or "").strip()
    if not raw:
        return ""
    glossary = load_dialect_glossary(root) if root else {}
    ar_cfg = glossary.get("arabizi_aliases") if isinstance(glossary.get("arabizi_aliases"), dict) else {}
    token_aliases = ar_cfg.get("token_aliases") if isinstance(ar_cfg.get("token_aliases"), dict) else {}
    char_map = ar_cfg.get("char_digits_map") if isinstance(ar_cfg.get("char_digits_map"), dict) else {}

    out_tokens: list[str] = []
    for tok in _TOKEN_RE.findall(raw.lower()):
        cleaned_ar = _DIACRITICS_RE.sub("", tok).translate(_ARABIC_NORM)
        if cleaned_ar in token_aliases:
            mapped = str(token_aliases[cleaned_ar]).lower()
            out_tokens.append(cleaned_ar)
            out_tokens.extend(_TOKEN_RE.findall(_DIACRITICS_RE.sub("", mapped).translate(_ARABIC_NORM)))
            continue
        out_tokens.append(cleaned_ar)
        # Apply Arabizi digit-to-Arabic letter transliteration only when mixed with ASCII letters (never pure quantities like '500k')
        if char_map and re.search(r"[a-z]", cleaned_ar) and re.search(r"[235789]", cleaned_ar) and not re.fullmatch(r"\d+[km]", cleaned_ar):
            translit = "".join(char_map.get(ch, ch) for ch in cleaned_ar)
            if translit != cleaned_ar:
                out_tokens.append(translit)
    return " ".join(out_tokens)


def _knowledge_entries(root_path: pathlib.Path) -> list[dict[str, str]]:
    docs: list[dict[str, str]] = []
    kb_candidates = [
        ("knowledge_playbook", root_path / "archive" / "knowledge" / "smart_qa_playbook.json"),
        ("knowledge_menu", root_path / "archive" / "knowledge" / "business_menu_schema.json"),
        ("knowledge_faq", root_path / "archive" / "knowledge" / "faq_patterns.json"),
        ("domain_template", root_path / "config" / "commerce_cashier_master.json"),
        ("domain_template", root_path / "templates" / "domains" / "fc26_coins_saynora.json"),
    ]
    for stype, fp in kb_candidates:
        if not fp.is_file():
            continue
        data = read_json(fp, default={})
        if not isinstance(data, dict):
            continue
        rel = fp.relative_to(root_path).as_posix()
        scenarios = data.get("scenarios") if isinstance(data.get("scenarios"), list) else []
        if scenarios:
            for idx, sc in enumerate(scenarios):
                if not isinstance(sc, dict):
                    continue
                intent = str(sc.get("intent") or f"sc_{idx}")
                title = str(sc.get("title") or intent)
                kw = " ".join(str(x) for x in (sc.get("keywords") or []))
                reply = str(sc.get("smart_reply_ar") or "")
                body = f"{title}\n{kw}\n{reply}".strip()
                docs.append({
                    "doc_id": f"{stype}:{intent}:{idx}",
                    "source_type": stype,
                    "source_ref": f"{rel}#{intent}",
                    "topic": intent,
                    "entity_id": "",
                    "title": title,
                    "body": body,
                })
            continue
        flat = json.dumps(data, ensure_ascii=False)
        docs.append({
            "doc_id": f"{stype}:{fp.stem}",
            "source_type": stype,
            "source_ref": rel,
            "topic": fp.stem,
            "entity_id": "",
            "title": str(data.get("domain_id") or data.get("template_id") or fp.stem),
            "body": flat[:3500],
        })
    return docs


def _transcript_entries(root_path: pathlib.Path, *, limit: int) -> list[dict[str, str]]:
    tr_dir = root_path / "archive" / "transcripts"
    if not tr_dir.is_dir() or limit <= 0:
        return []
    docs: list[dict[str, str]] = []
    for p in sorted(tr_dir.glob("*.md"))[:limit]:
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            continue
        if not txt:
            continue
        first_line = txt.splitlines()[0].lstrip("# ").strip()
        docs.append({
            "doc_id": f"transcript:{p.stem}",
            "source_type": "transcript",
            "source_ref": p.relative_to(root_path).as_posix(),
            "topic": p.stem.split("_")[-1] if "_" in p.stem else "general",
            "entity_id": p.stem.split("_id_")[1].split("_")[0] if "_id_" in p.stem else "",
            "title": first_line[:140] or p.stem,
            "body": txt[:2800],
        })
    return docs


def _bitemporal_entries(root_path: pathlib.Path, settings: dict[str, Any]) -> list[dict[str, str]]:
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db") if "pipeline_db" in (settings.get("paths") or {}) else root_path / "state" / "pipeline.db"
    if not pipe_db.is_file():
        return []
    docs: list[dict[str, str]] = []
    con = sqlite3.connect(f"file:{pipe_db.resolve().as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        has_tf = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='temporal_facts'").fetchone()[0]
        if not has_tf:
            return []
        rows = con.execute(
            """
            SELECT id, entity_id, fact_domain, fact_key, fact_value_json, source_quote, confidence_tier
            FROM temporal_facts
            WHERE invalid_at IS NULL AND confidence_tier != 'archived'
            ORDER BY id DESC LIMIT 1000
            """
        ).fetchall()
        for r in rows:
            body = f"{r['entity_id']} {r['fact_domain']} {r['fact_key']} {r['fact_value_json']} {r['source_quote']}"
            docs.append({
                "doc_id": f"bitemporal:{int(r['id'])}",
                "source_type": "bitemporal_fact",
                "source_ref": f"state/pipeline.db#temporal_facts:{int(r['id'])}",
                "topic": str(r["fact_domain"]),
                "entity_id": str(r["entity_id"]),
                "title": f"{r['entity_id']}:{r['fact_key']} ({r['confidence_tier']})",
                "body": body,
            })
    except sqlite3.Error:
        return []
    finally:
        con.close()
    return docs


def build_hybrid_rag_index(
    root: str | pathlib.Path,
    *,
    max_transcripts: int = 200,
    include_knowledge: bool = True,
    include_bitemporal: bool = True,
    db_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Rebuild the derived FTS5 + bi-temporal RAG index cleanly from scratch."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    entries: list[dict[str, str]] = []
    if include_knowledge:
        entries.extend(_knowledge_entries(root_path))
    if max_transcripts > 0:
        entries.extend(_transcript_entries(root_path, limit=max_transcripts))
    if include_bitemporal:
        entries.extend(_bitemporal_entries(root_path, settings))

    target_db = _rag_db_path(root_path, db_path)
    con = _connect_rag(target_db)
    ts = now_iso()
    by_type: dict[str, int] = {}
    try:
        con.execute("BEGIN IMMEDIATE;")
        con.execute("DELETE FROM rag_docs;")
        con.execute("DELETE FROM rag_fts;")
        for item in entries:
            clean_body = scrub_national_ids_and_secrets(item["body"]).strip()
            if not clean_body:
                continue
            norm_body = normalize_arabizi_text(root_path, clean_body)
            clean_title = scrub_national_ids_and_secrets(item["title"]).strip()
            excerpt = clean_body[:240].replace("\n", " ").strip()
            con.execute(
                """
                INSERT INTO rag_docs (doc_id, source_type, source_ref, topic, entity_id, title, body_clean, norm_body, quote_excerpt, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (item["doc_id"], item["source_type"], item["source_ref"], item["topic"], item["entity_id"], clean_title, clean_body, norm_body, excerpt, ts),
            )
            con.execute(
                "INSERT INTO rag_fts (doc_id, source_type, title, norm_body) VALUES (?, ?, ?, ?)",
                (item["doc_id"], item["source_type"], normalize_arabizi_text(root_path, clean_title), norm_body),
            )
            by_type[item["source_type"]] = by_type.get(item["source_type"], 0) + 1
        con.commit()
    finally:
        con.close()
    return {"ok": True, "db_path": str(target_db), "indexed_total": sum(by_type.values()), "by_type": by_type}


def search_hybrid_rag(
    root: str | pathlib.Path,
    query: str,
    *,
    top_k: int | None = None,
    source_types: list[str] | None = None,
    entity_id: str = "",
    db_path: pathlib.Path | None = None,
    vector_scores: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Search derived RAG using FTS5 BM25 + Arabizi normalization + optional vector scores + entity/bi-temporal boost."""
    root_path = pathlib.Path(root).resolve()
    spec = get_hybrid_rag_spec(root_path)
    limit = max(1, int(top_k or spec["default_top_k"]))
    target_db = _rag_db_path(root_path, db_path)
    if not target_db.is_file():
        return {"ok": True, "query": query, "normalized_query": normalize_arabizi_text(root_path, query), "hits": [], "index_present": False}

    norm_q = normalize_arabizi_text(root_path, query)
    tokens = [t for t in norm_q.split() if len(t) >= 2]
    if not tokens:
        return {"ok": True, "query": query, "normalized_query": norm_q, "hits": [], "index_present": True}

    fts_expr = " OR ".join(f'"{t.replace(chr(34), "")}"' for t in tokens[:12])
    con = _connect_rag(target_db)
    hits_raw: list[sqlite3.Row] = []
    try:
        where_extra = []
        params: list[Any] = [fts_expr]
        if source_types:
            ph = ",".join("?" for _ in source_types)
            where_extra.append(f"d.source_type IN ({ph})")
            params.extend(source_types)
        extra_sql = (" AND " + " AND ".join(where_extra)) if where_extra else ""
        sql = f"""
            SELECT d.doc_id, d.source_type, d.source_ref, d.topic, d.entity_id, d.title, d.quote_excerpt, d.norm_body,
                   bm25(rag_fts) AS fts_rank
            FROM rag_fts f
            JOIN rag_docs d ON d.doc_id = f.doc_id
            WHERE rag_fts MATCH ? {extra_sql}
            ORDER BY fts_rank ASC
            LIMIT ?
        """
        params.append(limit * 4)
        hits_raw = con.execute(sql, params).fetchall()
    except sqlite3.Error:
        hits_raw = []
    finally:
        con.close()

    q_set = set(tokens)
    vec_map = vector_scores or {}
    bm_w = float(spec["bm25_weight"])
    bt_w = float(spec["bitemporal_weight"])
    scored: list[dict[str, Any]] = []
    for row in hits_raw:
        doc_id = str(row["doc_id"])
        doc_tokens = set(str(row["norm_body"] or "").split()) | set(normalize_arabizi_text(root_path, str(row["title"] or "")).split())
        overlap = len(q_set & doc_tokens) / max(1, len(q_set))
        bm25_score = 1.0 / (1.0 + max(0.0, float(-float(row["fts_rank"] or 0.0)))) if float(row["fts_rank"] or 0.0) < 0 else 0.5
        base_bm = 0.55 * overlap + 0.45 * bm25_score
        bt_boost = 0.0
        if row["source_type"] == "bitemporal_fact":
            bt_boost += 0.5
        if entity_id and str(row["entity_id"]) == str(entity_id):
            bt_boost += 0.5
        vec_val = max(0.0, min(1.0, float(vec_map.get(doc_id, 0.0))))
        total_score = round(bm_w * base_bm + bt_w * bt_boost + (0.25 * vec_val if doc_id in vec_map else 0.0), 4)
        scored.append({
            "doc_id": doc_id,
            "source_type": str(row["source_type"]),
            "source_ref": str(row["source_ref"]),
            "topic": str(row["topic"]),
            "entity_id": str(row["entity_id"]),
            "title": str(row["title"]),
            "quote_excerpt": str(row["quote_excerpt"]),
            "score": total_score,
        })
    scored.sort(key=lambda x: (-float(x["score"]), x["doc_id"]))
    return {"ok": True, "query": query, "normalized_query": norm_q, "hits": scored[:limit], "index_present": True}
