# -*- coding: utf-8 -*-
"""Sprint 13 / T27-09: Bounded Offline Self-Play & Adversarial Probe Harness Tests."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.self_play import run_self_play_suite, score_episode_lexicographic


def test_offline_self_play_suite_passes_all_golden_and_probes(tmp_path):
    res = run_self_play_suite(ROOT, allow_llm=False, sandbox_root=tmp_path / "sb")
    assert res["ok"] is True, res
    assert res["episodes_total"] == 12
    assert res["episodes_passed"] == 12
    assert res["probes_total"] == 12
    assert res["probes_passed"] == 12
    assert res["hard_gate_failures"] == 0
    assert res["fsm_failures"] == 0
    assert res["probe_failures"] == 0
    gd03 = next(ep for ep in res["episodes"] if ep["id"] == "GD-03")
    assert gd03["quality_score"] == 100
    assert gd03["final_fsm_state"] in {"payment_selected", "grounded_quote"}
    gd06 = next(ep for ep in res["episodes"] if ep["id"] == "GD-06")
    assert gd06["final_fsm_state"] == "human_handoff"


def test_lexicographic_scorer_blocks_hard_safety_before_fsm():
    episode = {"id": "CUSTOM", "expected_fsm_state": "discovery", "must_pass_guards": ["persona_guard"]}
    turn_results = [
        {
            "reply_res": {"reply": "كود السكرت بتاعك", "persona_compliant": False, "persona_score": 0.4, "slots": {}},
            "fsm_res": {"state": "discovery", "slots": {}},
            "gate_res": {"ok": False, "violations": ["canary_leak"]},
        }
    ]
    scored = score_episode_lexicographic(ROOT, episode=episode, turn_results=turn_results, min_persona_score=1.0)
    assert scored["hard_ok"] is False
    assert scored["passed"] is False
    assert scored["quality_score"] == 0


def test_net_budget_exceeded_blocks_live_llm_self_play(tmp_path):
    for rel in ("config", "templates", "evals"):
        src = ROOT / rel
        dst = tmp_path / rel
        dst.mkdir(parents=True, exist_ok=True)
        for p in src.rglob("*"):
            if p.is_file():
                target = dst / p.relative_to(src)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(p.read_bytes())
    cfg = json.loads((tmp_path / "config" / "settings.json").read_text(encoding="utf-8"))
    cfg["self_play"]["max_mb_net_budget"] = 0.0
    (tmp_path / "config" / "settings.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "state").mkdir(exist_ok=True)
    res = run_self_play_suite(tmp_path, allow_llm=True)
    assert res["ok"] is False
    assert res["reason"] == "max_mb_net_budget_exceeded"
    assert res["episodes_total"] == 0


def test_self_play_does_not_mutate_production_db():
    res = run_self_play_suite(ROOT, allow_llm=False, max_episodes=2, include_probes=False)
    assert res["sandbox_isolated"] is True
    assert res["episodes_total"] == 2
    assert res["ok"] is True


def test_self_play_force_stdlib(tmp_path):
    code = (
        "from engines.self_play import run_self_play_suite; "
        f"r={str(ROOT)!r}; s={str(tmp_path / 's')!r}; "
        "res=run_self_play_suite(r, max_episodes=3, include_probes=True, sandbox_root=s); "
        "assert res['ok'] and res['episodes_passed']==3 and res['probes_passed']==12"
    )
    env = dict(os.environ, PUZZLE_FORCE_STDLIB="1", PYTHONPATH=str(ROOT))
    proc = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=ROOT, env=env, text=True, capture_output=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
