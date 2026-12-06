# -*- coding: utf-8 -*-
"""Dual-Judge Decision Consensus Engine (Gemini Decision 1 + Jev AI + Arbiter escalation)."""

from __future__ import annotations

import dataclasses
import pathlib
from typing import Any

from engines.store import load_settings


@dataclasses.dataclass(frozen=True)
class JudgeVote:
    """Normalized structured vote from either Gemini Decision 1 or Jev AI."""

    judge_id: str
    choice: str
    probability: float
    confidence: float
    probabilities: dict[str, float] = dataclasses.field(default_factory=dict)


def _top2_margin(probabilities: dict[str, float]) -> float | None:
    if len(probabilities) < 2:
        return None
    ordered = sorted((float(v) for v in probabilities.values()), reverse=True)
    return round(ordered[0] - ordered[1], 6)


def evaluate_consensus(
    root: str | pathlib.Path,
    *,
    vote_a: JudgeVote,
    vote_b: JudgeVote,
    require_distribution: bool = False,
) -> dict[str, Any]:
    """Compare Judge A (gemini-decision-1) and Judge B (jev-ai.pro) against config thresholds."""
    settings = load_settings(root)
    arb_cfg = settings.get("decision_arbiter", {})
    cons = arb_cfg.get("consensus", {})

    require_match = bool(cons.get("require_exact_choice_match", True))
    min_conf = float(cons.get("min_confidence", 0.90))
    min_prob = float(cons.get("min_probability", 0.85))
    max_delta = float(cons.get("max_probability_delta", 0.05))
    min_margin = float(cons.get("min_top2_margin", 0.15))
    escalate_target = str(cons.get("escalate_target", "arbiter_llm_or_fixed_rule"))
    need_dist = bool(require_distribution or cons.get("require_top2_distribution", False))

    reasons: list[str] = []
    if require_match and vote_a.choice != vote_b.choice:
        reasons.append(f"choice_mismatch: {vote_a.judge_id}='{vote_a.choice}' vs {vote_b.judge_id}='{vote_b.choice}'")

    if vote_a.confidence < min_conf:
        reasons.append(f"low_confidence:{vote_a.judge_id}={vote_a.confidence:.4f}<{min_conf}")
    if vote_b.confidence < min_conf:
        reasons.append(f"low_confidence:{vote_b.judge_id}={vote_b.confidence:.4f}<{min_conf}")

    if vote_a.probability < min_prob:
        reasons.append(f"low_probability:{vote_a.judge_id}={vote_a.probability:.4f}<{min_prob}")
    if vote_b.probability < min_prob:
        reasons.append(f"low_probability:{vote_b.judge_id}={vote_b.probability:.4f}<{min_prob}")

    prob_delta = round(abs(vote_a.probability - vote_b.probability), 6)
    if prob_delta > max_delta:
        reasons.append(f"probability_delta_exceeded:{prob_delta:.4f}>{max_delta}")

    for v in (vote_a, vote_b):
        margin = _top2_margin(v.probabilities)
        if margin is None:
            if need_dist and str(v.choice).lower() != "noul":
                reasons.append(f"missing_top2_distribution:{v.judge_id}")
        elif margin < min_margin:
            reasons.append(f"narrow_top2_margin:{v.judge_id}={margin:.4f}<{min_margin}")

    approved = len(reasons) == 0
    return {
        "status": "AUTO_APPROVED" if approved else "ESCALATE_ARBITER",
        "approved": approved,
        "final_choice": vote_a.choice if approved else None,
        "escalate_to": None if approved else escalate_target,
        "prob_delta": prob_delta,
        "reasons": reasons,
        "judge_a": dataclasses.asdict(vote_a),
        "judge_b": dataclasses.asdict(vote_b),
    }


def probe_configured_judges(root: str | pathlib.Path) -> dict[str, Any]:
    """Check readiness metadata for configured decision providers without spending quota or printing secrets."""
    import json
    from engines.store import read_json, resolve_cfg_path

    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    arb = settings.get("decision_arbiter", {})
    ja = arb.get("judge_a", {})
    jb = arb.get("judge_b", {})
    vt_dir = resolve_cfg_path(root_path, settings, "voice_transcriber_dir")
    keys_json = vt_dir / "keys.json"
    keys_txt = vt_dir / "keys.txt"
    ja_keys_count = 0
    if keys_json.is_file():
        kdata = read_json(keys_json, default={})
        ja_keys_count = len(kdata.get("keys", []) or [])
    elif keys_txt.is_file():
        ja_keys_count = sum(1 for ln in keys_txt.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip() and not ln.strip().startswith("#"))

    lp_path = resolve_cfg_path(root_path, settings, "local_paths_json") if "local_paths_json" in settings.get("paths", {}) else (root_path / "config" / "local_paths.json")
    lp_data = read_json(lp_path, default={}) if lp_path.is_file() else {}
    jev_dir_raw = ""
    if isinstance(lp_data, dict):
        da_lp = lp_data.get("decision_arbiter") or {}
        if isinstance(da_lp, dict):
            jev_dir_raw = str(da_lp.get("jev_ai_dir", "")).strip()
    if not jev_dir_raw:
        jev_dir_raw = str(jb.get("provider_dir", "")).strip()
    jev_dir = pathlib.Path(jev_dir_raw) if jev_dir_raw else pathlib.Path("__missing_jev_dir__")
    jev_client = jev_dir / str(jb.get("client_script", "01_jev_client.py"))
    return {
        "judge_a": {
            "id": ja.get("id"),
            "model": ja.get("model"),
            "api_version": ja.get("api_version"),
            "keys_file_present": keys_json.is_file() or keys_txt.is_file(),
            "keys_configured_count": ja_keys_count,
            "ready_offline_config": bool(ja.get("model") and (keys_json.is_file() or keys_txt.is_file())),
        },
        "judge_b": {
            "id": jb.get("id"),
            "provider_dir_exists": jev_dir.is_dir(),
            "client_script_exists": jev_client.is_file(),
            "models": {
                "text": jb.get("text_model"),
                "image": jb.get("image_model"),
                "audio": jb.get("audio_model"),
            },
        },
        "consensus": arb.get("consensus", {}),
    }
