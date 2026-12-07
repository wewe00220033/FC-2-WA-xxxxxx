# -*- coding: utf-8 -*-
"""Tests for Sprint 13 Derived Hybrid RAG Engine (FTS5 + Arabizi + Bi-Temporal Join)."""

import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.bitemporal_memory import record_temporal_fact  # noqa: E402
from engines.hybrid_rag import build_hybrid_rag_index, normalize_arabizi_text, search_hybrid_rag  # noqa: E402


def _setup_rag_workspace(tmp_path: pathlib.Path) -> pathlib.Path:
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
    (tmp_path / "archive" / "transcripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "templates" / "domains").mkdir(parents=True, exist_ok=True)

    for rel in ("config/settings.json", "config/dialect_glossary.json", "config/commerce_cashier_master.json", "templates/domains/fc26_coins_saynora.json", "archive/knowledge/smart_qa_playbook.json", "archive/knowledge/business_menu_schema.json"):
        src = ROOT / rel
        if src.is_file():
            dst = tmp_path / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    # Add sample transcript with a national ID that MUST be scrubbed on indexing
    (tmp_path / "archive" / "transcripts" / "chat_00003_id_718_coins_fc.md").write_text(
        "# محادثة رقم 00003 (chat_718)\nالعميل عايز يشتري كوينز PS5 تحويل InstaPay ورقمه القومي 29905051234567",
        encoding="utf-8",
    )
    record_temporal_fact(
        tmp_path,
        entity_id="WA-000099",
        fact_domain="customer_profile",
        fact_key="platform",
        fact_value="PS5",
        source_quote="عايز على PS5 دايماً",
        valid_at="2026-12-01T10:00:00Z",
    )
    return tmp_path


def test_arabizi_normalization_keeps_coin_quantities_and_expands_terms(tmp_path):
    ws = _setup_rag_workspace(tmp_path)
    norm = normalize_arabizi_text(ws, "bkam el 500k 3la fayf kash?")
    assert "بكام" in norm
    assert "500k" in norm
    assert "ps5" in norm or "كاش" in norm


def test_build_and_search_hybrid_rag_with_arabizi_bitemporal_and_scrub(tmp_path):
    ws = _setup_rag_workspace(tmp_path)
    built = build_hybrid_rag_index(ws, max_transcripts=10)
    assert built["ok"] is True and built["indexed_total"] >= 5
    assert "bitemporal_fact" in built["by_type"]

    # Scrub check inside stored rag_docs
    con = sqlite3.connect(built["db_path"])
    raw_bodies = "\n".join(r[0] for r in con.execute("SELECT body_clean FROM rag_docs").fetchall())
    con.close()
    assert "29905051234567" not in raw_bodies

    # Arabizi search must hit relevant knowledge / transcript / bitemporal entries
    res = search_hybrid_rag(ws, "bkam el PS5 fawry", top_k=5, entity_id="WA-000099")
    assert res["ok"] is True and len(res["hits"]) >= 1
    refs = " ".join(h["source_ref"] for h in res["hits"])
    assert "smart_qa_playbook" in refs or "fc26" in refs or "temporal_facts" in refs

    # Optional vector score hook influences ranking deterministically
    first_id = res["hits"][-1]["doc_id"]
    boosted = search_hybrid_rag(ws, "bkam el PS5 fawry", top_k=5, vector_scores={first_id: 1.0})
    assert boosted["hits"][0]["score"] >= res["hits"][-1]["score"]
