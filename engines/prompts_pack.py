# -*- coding: utf-8 -*-
"""Portable PROMPTS_PACK Parser, Manifest Fingerprinter, and Config Threshold Synchronizer."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from typing import Any

from engines.store import atomic_write_text, load_settings, now_iso

MANIFEST_START = "<!-- PROMPTS_PACK_MANIFEST_START -->"
MANIFEST_END = "<!-- PROMPTS_PACK_MANIFEST_END -->"

REQUIRED_PROMPT_TOKENS: dict[int, tuple[str, ...]] = {
    1: ("n8n-io/nod", "TOOLS_AUDIT_AND_TARGETS.md", "Whisper", "Baileys", "tools-audit"),
    2: ("untrusted_chat_data", "pricing_history.json", "owner_reply_audit.json"),
    3: ("decision_arbiter.py", "AUTO_APPROVED", "ESCALATE_ARBITER", "noul"),
    4: ("wewe00220033/FC-2-WA-xxxxxx", "AGENTS.md", "TOOLS_AUDIT_AND_TARGETS.md", "tools-audit"),
    5: ("voice_transcriber/", "fc_business", "ensure_voice_glossary_applied"),
    6: ("TOOLS_AUDIT_AND_TARGETS.md", "PyTorch", "tools-audit"),
    7: ("verify --public-repo", "backfill-organizer"),
}

CHECKED_PATHS: tuple[str, ...] = (
    "AGENTS.md",
    "NEW_CHAT_HANDOFF.md",
    "RUN_GUIDE.md",
    "AGENT_REVIEW_PLAN.md",
    "TOOLS_AND_REFERENCES.md",
    "TOOLS_AUDIT_AND_TARGETS.md",
    "CONVERSATION_QA.md",
    "DECISIONS_HISTORY.md",
    "config/settings.json",
    "engines/decision_arbiter.py",
    "guards/checkpoint_arbiter_guard.py",
    "engines/vision_router.py",
    "engines/chat_organizer.py",
    "engines/bot_brain_builder.py",
    "telegram_bot/simulator.py",
    "voice_transcriber/bridge_worker.py",
    "voice_transcriber/glossary.json",
    "voice_transcriber/roles.json",
    "voice_transcriber/settings.json",
    "archive/knowledge/smart_qa_playbook.json",
)


def strip_manifest_block(md_text: str) -> str:
    """Return PROMPTS_PACK content excluding the auto-generated manifest block for stable hashing."""
    return re.sub(
        rf"\n*{re.escape(MANIFEST_START)}.*?{re.escape(MANIFEST_END)}\s*$",
        "",
        md_text or "",
        flags=re.DOTALL,
    ).rstrip()


def compute_pack_fingerprint(md_text: str) -> str:
    body = strip_manifest_block(md_text).encode("utf-8")
    return hashlib.sha256(body).hexdigest()[:24]


def extract_prompt_blocks(md_text: str) -> list[dict[str, Any]]:
    """Parse numbered prompt sections (1..7) and their ```text fenced prompts."""
    body = strip_manifest_block(md_text)
    sections = re.split(r"(?=^##\s+[1-7])", body, flags=re.MULTILINE)
    prompts: list[dict[str, Any]] = []
    for sec in sections:
        hdr_m = re.match(r"^##\s+([1-7])\S*\s+(.+)", sec.strip())
        if not hdr_m:
            continue
        num = int(hdr_m.group(1))
        title = hdr_m.group(2).strip()
        fence_m = re.search(r"```text\s*\n(.*?)\n```", sec, flags=re.DOTALL)
        prompts.append({
            "index": num,
            "title": title,
            "has_text_fence": bool(fence_m),
            "prompt_text": fence_m.group(1).strip() if fence_m else "",
        })
    return prompts


def _sync_prompt3_thresholds(body: str, cons: dict[str, Any]) -> str:
    min_c = f"{float(cons.get('min_confidence', 0.90)):.2f}"
    min_p = f"{float(cons.get('min_probability', 0.85)):.2f}"
    max_d = f"{float(cons.get('max_probability_delta', 0.05)):.2f}"
    min_m = f"{float(cons.get('min_top2_margin', 0.15)):.2f}"
    updated = re.sub(r"(min_confidence\s*>=\s*)\d+(?:\.\d+)?", rf"\g<1>{min_c}", body)
    updated = re.sub(r"(min_probability\s*>=\s*)\d+(?:\.\d+)?", rf"\g<1>{min_p}", updated)
    updated = re.sub(r"(max_probability_delta\s*\()\d+(?:\.\d+)?(\))", rf"\g<1>{max_d}\g<2>", updated)
    updated = re.sub(r"(min_top2_margin\s*\()\d+(?:\.\d+)?(\))", rf"\g<1>{min_m}\g<2>", updated)
    return updated


def inspect_prompts_pack(root: str | pathlib.Path) -> dict[str, Any]:
    """Inspect PROMPTS_PACK.md structure, references, thresholds, and manifest sync status."""
    root_path = pathlib.Path(root).resolve()
    pack_path = root_path / "PROMPTS_PACK.md"
    if not pack_path.is_file():
        return {"present": False, "ok": True, "errors": [], "prompt_count": 0}

    settings = load_settings(root_path)
    cons = settings.get("decision_arbiter", {}).get("consensus", {})
    md_text = pack_path.read_text(encoding="utf-8")
    prompts = extract_prompt_blocks(md_text)
    fingerprint = compute_pack_fingerprint(md_text)

    missing_refs = [rel for rel in CHECKED_PATHS if not (root_path / rel).exists()]
    manifest_m = re.search(rf"{re.escape(MANIFEST_START)}.*?```json\s*(\{{.*?\}})\s*```.*?{re.escape(MANIFEST_END)}", md_text, flags=re.DOTALL)
    manifest_obj: dict[str, Any] = {}
    if manifest_m:
        try:
            manifest_obj = json.loads(manifest_m.group(1))
        except Exception:
            manifest_obj = {}

    vt_cfg = {}
    vt_set_p = root_path / "voice_transcriber" / "settings.json"
    if vt_set_p.is_file():
        try:
            vt_cfg = json.loads(vt_set_p.read_text(encoding="utf-8"))
        except Exception:
            vt_cfg = {}

    return {
        "present": True,
        "fingerprint": fingerprint,
        "manifest_fingerprint": manifest_obj.get("content_fingerprint", ""),
        "manifest_in_sync": manifest_obj.get("content_fingerprint") == fingerprint,
        "prompt_count": len(prompts),
        "prompts": prompts,
        "missing_references": missing_refs,
        "checked_references_count": len(CHECKED_PATHS),
        "thresholds": {
            "min_confidence": float(cons.get("min_confidence", 0.90)),
            "min_probability": float(cons.get("min_probability", 0.85)),
            "max_probability_delta": float(cons.get("max_probability_delta", 0.05)),
            "min_top2_margin": float(cons.get("min_top2_margin", 0.15)),
        },
        "fc_business_role": vt_cfg.get("role", ""),
    }


def sync_prompts_pack(root: str | pathlib.Path) -> dict[str, Any]:
    """Idempotently refresh Prompt #3 thresholds from config/settings.json and rewrite manifest block."""
    root_path = pathlib.Path(root).resolve()
    pack_path = root_path / "PROMPTS_PACK.md"
    if not pack_path.is_file():
        return {"synced": False, "reason": "prompts_pack_absent"}

    settings = load_settings(root_path)
    cons = settings.get("decision_arbiter", {}).get("consensus", {})
    raw_text = pack_path.read_text(encoding="utf-8")
    body = _sync_prompt3_thresholds(strip_manifest_block(raw_text), cons)
    fp = hashlib.sha256(body.encode("utf-8")).hexdigest()[:24]
    prompts = extract_prompt_blocks(body)
    missing_refs = [rel for rel in CHECKED_PATHS if not (root_path / rel).exists()]

    vt_set_p = root_path / "voice_transcriber" / "settings.json"
    vt_role = ""
    if vt_set_p.is_file():
        try:
            vt_role = str(json.loads(vt_set_p.read_text(encoding="utf-8")).get("role", ""))
        except Exception:
            vt_role = ""

    manifest = {
        "version": "2.1",
        "content_fingerprint": fp,
        "prompt_count": len(prompts),
        "checked_references": len(CHECKED_PATHS) - len(missing_refs),
        "missing_references": missing_refs,
        "decision_arbiter_thresholds": {
            "min_confidence": float(cons.get("min_confidence", 0.90)),
            "min_probability": float(cons.get("min_probability", 0.85)),
            "max_probability_delta": float(cons.get("max_probability_delta", 0.05)),
            "min_top2_margin": float(cons.get("min_top2_margin", 0.15)),
        },
        "fc_business_active_role": vt_role,
        "synced_at": now_iso(),
    }
    block = (
        f"\n\n{MANIFEST_START}\n---\n\n"
        f"## 📦 بيان التزامن الآلي لحزمة البرومبتات (`PROMPTS_PACK Manifest`)\n\n"
        f"```json\n{json.dumps(manifest, ensure_ascii=False, indent=2)}\n```\n"
        f"{MANIFEST_END}\n"
    )
    new_content = body + block
    # Keep deterministic timestamps if fingerprint didn't change so repeated syncs remain clean
    old_info = inspect_prompts_pack(root_path)
    if old_info.get("manifest_in_sync") and body == strip_manifest_block(raw_text):
        return {"synced": False, "unchanged": True, **old_info}

    atomic_write_text(pack_path, new_content)
    return {"synced": True, "unchanged": False, **inspect_prompts_pack(root_path)}
