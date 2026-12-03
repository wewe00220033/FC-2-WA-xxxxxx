# -*- coding: utf-8 -*-
"""Integrity Guard for PROMPTS_PACK.md structure, references, manifest SHA-256, and arbiter thresholds."""

from __future__ import annotations

import pathlib
import re
from typing import Any

from engines.prompts_pack import REQUIRED_PROMPT_TOKENS, inspect_prompts_pack
from engines.store import load_settings


def validate_prompts_pack(root: str | pathlib.Path) -> dict[str, Any]:
    """Validate PROMPTS_PACK.md strictly when present (skips cleanly inside minimal sandboxes without it)."""
    root_path = pathlib.Path(root).resolve()
    info = inspect_prompts_pack(root_path)
    if not info.get("present"):
        return {"ok": True, "skipped": True, "errors": []}

    errors: list[str] = []
    prompts = info.get("prompts", [])
    by_idx = {p["index"]: p for p in prompts}

    for idx in range(1, 8):
        p = by_idx.get(idx)
        if not p:
            errors.append(f"PROMPTS_PACK.md missing prompt section #{idx}")
            continue
        if not p.get("has_text_fence") or not p.get("prompt_text"):
            errors.append(f"PROMPTS_PACK.md prompt #{idx} missing ```text fenced block")
            continue
        txt = p["prompt_text"]
        for tok in REQUIRED_PROMPT_TOKENS.get(idx, ()):
            if tok.lower() not in txt.lower():
                errors.append(f"PROMPTS_PACK.md prompt #{idx} missing required reference token '{tok}'")

    # Verify Whisper / Baileys / PyTorch prohibitions and DEGRADED_SINGLE_JUDGE remains absent/disabled
    for p_idx in (1, 5):
        if p_idx in by_idx and "whisper" not in by_idx[p_idx]["prompt_text"].lower():
            errors.append(f"PROMPTS_PACK.md prompt #{p_idx} must explicitly forbid Whisper")

    settings = load_settings(root_path)
    arb = settings.get("decision_arbiter", {})
    if arb.get("degraded_single_judge") or arb.get("DEGRADED_SINGLE_JUDGE"):
        errors.append("config/settings.json must NOT enable degraded single-judge mode")
    cons = arb.get("consensus", {})
    p3_txt = (by_idx.get(3) or {}).get("prompt_text", "")
    threshold_patterns = {
        "min_confidence": r"min_confidence\s*>=\s*(\d+(?:\.\d+)?)",
        "min_probability": r"min_probability\s*>=\s*(\d+(?:\.\d+)?)",
        "max_probability_delta": r"max_probability_delta\s*\((\d+(?:\.\d+)?)\)",
        "min_top2_margin": r"min_top2_margin\s*\((\d+(?:\.\d+)?)\)",
    }
    for key, pat in threshold_patterns.items():
        m = re.search(pat, p3_txt)
        if not m:
            errors.append(f"PROMPTS_PACK.md prompt #3 missing threshold token '{key}'")
            continue
        if abs(float(m.group(1)) - float(cons.get(key, 0.0))) > 1e-6:
            errors.append(f"PROMPTS_PACK.md prompt #3 '{key}' ({m.group(1)}) != config/settings.json ({cons.get(key)})")

    for missing_ref in info.get("missing_references", []):
        errors.append(f"PROMPTS_PACK.md references missing project path: {missing_ref}")

    if not info.get("manifest_in_sync"):
        errors.append("PROMPTS_PACK.md manifest content_fingerprint is out of sync (run `cli.py prompts-pack --sync`)")

    return {
        "ok": len(errors) == 0,
        "skipped": False,
        "prompt_count": len(prompts),
        "fingerprint": info.get("fingerprint", ""),
        "errors": errors,
    }
