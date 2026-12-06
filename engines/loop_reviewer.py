# -*- coding: utf-8 -*-
"""30-Minute Self-Review, Prompt/Glossary Evolver, Integrity Guard, and Clean GitHub Auto-Push Cycle."""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import json
from typing import Any

from engines.bot_brain_builder import rebuild_bot_brain
from engines.dossier_sync import sync_index_and_handoff
from engines.prompts_pack import sync_prompts_pack
from engines.tools_audit import run_tools_audit
from engines.store import atomic_write_text, load_settings, now_iso, read_json, resolve_cfg_path
from guards.integrity_guard import validate_public_repo_ready


def _resolve_github_pat(root_path: pathlib.Path | None = None) -> str | None:
    env_pat = str(os.environ.get("GITHUB_PAT") or "").strip()
    if env_pat:
        return env_pat
    candidates: list[str] = []
    if root_path is not None:
        settings = load_settings(root_path)
        lp_path = resolve_cfg_path(root_path, settings, "local_paths_json") if "local_paths_json" in settings.get("paths", {}) else (root_path / "config" / "local_paths.json")
        lp = read_json(lp_path, default={}) if lp_path.is_file() else {}
        if isinstance(lp, dict):
            gh_cfg = lp.get("github") or {}
            if isinstance(gh_cfg, dict):
                direct_pat = str(gh_cfg.get("pat") or "").strip()
                if direct_pat:
                    candidates.append(direct_pat)
                pat_file_raw = str(gh_cfg.get("pat_file") or "").strip()
                if pat_file_raw:
                    pf = pathlib.Path(pat_file_raw)
                    if pf.is_file():
                        txt = pf.read_text(encoding="utf-8", errors="ignore")
                        candidates.extend(re.findall(r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})", txt))
    for cand in candidates:
        try:
            req = urllib.request.Request(
                "https://api.github.com/repos/wewe00220033/FC-2-WA-xxxxxx",
                headers={"Authorization": f"token {cand}", "Accept": "application/vnd.github+json", "User-Agent": "wa-loop-push"},
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                info = json.loads(resp.read().decode("utf-8"))
            if info.get("permissions", {}).get("push"):
                return cand
        except Exception:
            continue
    return None


def _is_pid_running(pid_val: int) -> bool:
    if pid_val <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes

            k32 = ctypes.windll.kernel32
            h = k32.OpenProcess(0x1000, False, int(pid_val))
            if not h:
                return False
            try:
                code = ctypes.c_ulong()
                if k32.GetExitCodeProcess(h, ctypes.byref(code)):
                    return code.value == 259  # STILL_ACTIVE
                return False
            finally:
                k32.CloseHandle(h)
        except Exception:
            return False
    try:
        os.kill(pid_val, 0)
        return True
    except Exception:
        return False


def _git_auto_push(root_path: pathlib.Path, insights: dict[str, Any]) -> dict[str, Any]:
    guard = validate_public_repo_ready(root_path)
    if not guard["ok"]:
        return {"pushed": False, "reason": "guard_blocked", "errors": guard["errors"]}

    st = subprocess.run(["git", "status", "--porcelain"], cwd=str(root_path), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not st.stdout.strip():
        return {"pushed": False, "reason": "no_changes"}

    pat = _resolve_github_pat(root_path)
    if not pat:
        return {"pushed": False, "reason": "no_github_pat_available"}

    # Explicitly stage safe public repo paths only (NEVER blind git add -A!)
    safe_stage_targets = [
        p
        for p in (
            "archive/knowledge",
            "archive/transcripts",
            "archive/profiles/raw",
            "archive/profiles/smart",
            "archive/profiles/identity_index.json",
            "INDEX.md",
            "HANDOFF.md",
            "PROGRESS.md",
            "RESUME.md",
            "state/loop_journal.md",
        )
        if (root_path / p).exists()
    ]
    if not safe_stage_targets:
        return {"pushed": False, "reason": "no_safe_stage_targets"}
    subprocess.run(["git", "add", "--", *safe_stage_targets], cwd=str(root_path), check=True)
    # Unstage any accidental runtime tg_* or secret-adjacent file just in case
    subprocess.run(["git", "reset", "-q", "HEAD", "--", "archive/profiles/*/tg_*", "config/local_paths.json", "state/pricing_live.json"], cwd=str(root_path), check=False)
    msg = (
        f"Loop review: text={insights.get('text_chats_compacted', 0)}, "
        f"media={insights.get('media_chats_completed', 0)}, "
        f"voices={insights.get('voices_transcribed', 0)}, "
        f"images={insights.get('images_analyzed', 0)}"
    )
    cm = subprocess.run(["git", "commit", "-m", msg], cwd=str(root_path), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if cm.returncode != 0 and "nothing to commit" not in cm.stdout:
        return {"pushed": False, "reason": f"commit_failed: {cm.stderr[:180]}"}

    auth_url = "https://wewe00220033@github.com/wewe00220033/FC-2-WA-xxxxxx.git"
    with tempfile.TemporaryDirectory() as tmpd:
        ask = pathlib.Path(tmpd) / "askpass.bat"
        ask.write_text("@echo off\r\necho %GH_TEMP_PASS%\r\n", encoding="ascii")
        env = os.environ.copy()
        env["GIT_ASKPASS"] = str(ask)
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GH_TEMP_PASS"] = pat
        ps = subprocess.run(["git", "push", auth_url, "HEAD:refs/heads/main"], cwd=str(root_path), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if ps.returncode != 0:
            return {"pushed": False, "reason": f"push_failed: {ps.stderr[:180]}"}

    sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=str(root_path)).decode("utf-8").strip()
    return {"pushed": True, "commit": sha}


def ensure_daemons_running(root_path: pathlib.Path) -> dict[str, bool]:
    """Start detached infinite_worker and smart_sales_bot if stopped (single instance via PID locks)."""
    settings = load_settings(root_path)
    w_status = read_json(resolve_cfg_path(root_path, settings, "worker_status_json"), default={})
    w_pid_file = root_path / "state" / "infinite_worker.pid"
    w_raw = w_pid_file.read_text(encoding="utf-8", errors="ignore").strip() if w_pid_file.is_file() else ""
    w_pid = int(w_raw) if w_raw.isdigit() else int(w_status.get("pid", 0) or 0)
    worker_alive = _is_pid_running(w_pid)

    b_pid_file = root_path / "state" / "telegram_bot.pid"
    b_raw = b_pid_file.read_text(encoding="utf-8", errors="ignore").strip() if b_pid_file.is_file() else ""
    b_pid = int(b_raw) if b_raw.isdigit() else 0
    bot_alive = _is_pid_running(b_pid)

    cflags = (subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS) if os.name == "nt" else 0
    started_any = False
    if not worker_alive:
        log_w = root_path / "state" / "infinite_worker.log"
        log_w.parent.mkdir(parents=True, exist_ok=True)
        with open(log_w, "a", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                [sys.executable, "-X", "utf8", "-u", str(root_path / "engines" / "infinite_worker.py")],
                cwd=str(root_path),
                stdout=lf,
                stderr=lf,
                stdin=subprocess.DEVNULL,
                creationflags=cflags,
                close_fds=True,
            )
        worker_alive = _is_pid_running(proc.pid)
        started_any = True
    if not bot_alive:
        log_b = root_path / "state" / "telegram_bot.log"
        log_b.parent.mkdir(parents=True, exist_ok=True)
        with open(log_b, "a", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                [sys.executable, "-X", "utf8", "-u", str(root_path / "telegram_bot" / "smart_sales_bot.py")],
                cwd=str(root_path),
                stdout=lf,
                stderr=lf,
                stdin=subprocess.DEVNULL,
                creationflags=cflags,
                close_fds=True,
            )
        bot_alive = _is_pid_running(proc.pid)
        started_any = True
    if started_any:
        time.sleep(1.2)
    return {"worker_alive": worker_alive, "bot_alive": bot_alive}


def run_review_cycle(root: str | pathlib.Path, *, auto_push: bool = True) -> dict[str, Any]:
    """Execute one 30-min autonomous review cycle: health check, brain & glossary evolution, sync, guard, push."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    w_status = read_json(resolve_cfg_path(root_path, settings, "worker_status_json"), default={})
    w_pid_p = root_path / "state" / "infinite_worker.pid"
    w_pid_raw = w_pid_p.read_text(encoding="utf-8", errors="ignore").strip() if w_pid_p.is_file() else ""
    worker_alive = _is_pid_running(int(w_pid_raw)) if w_pid_raw.isdigit() else False
    if not worker_alive:
        worker_alive = _is_pid_running(int(w_status.get("pid", 0) or 0))
    bot_pid_p = root_path / "state" / "telegram_bot.pid"
    bot_pid_raw = bot_pid_p.read_text(encoding="utf-8", errors="ignore").strip() if bot_pid_p.is_file() else ""
    bot_alive = _is_pid_running(int(bot_pid_raw)) if bot_pid_raw.isdigit() else False

    insights = rebuild_bot_brain(root_path)
    sync_prompts_pack(root_path)
    try:
        run_tools_audit(root_path, sync=True)
    except Exception:
        pass
    sync_index_and_handoff(root_path)

    # Append cycle record cleanly to state/loop_journal.md before commit/push
    journal_p = resolve_cfg_path(root_path, settings, "loop_journal_md") if "loop_journal_md" in settings.get("paths", {}) else (root_path / "state" / "loop_journal.md")
    prev = journal_p.read_text(encoding="utf-8") if journal_p.is_file() else "# سجل دورات المراجعة اللانهائية\n\n"
    entry = (
        f"## دورة `{now_iso()}`\n"
        f"- **Worker الحي:** `{'ALIVE' if worker_alive else 'STOPPED'}` | **Bot الحي:** `{'ALIVE' if bot_alive else 'STOPPED'}`\n"
        f"- **النصوص المضغوطة:** `{insights.get('text_chats_compacted', 0)}` | **شاتات الميديا:** `{insights.get('media_chats_completed', 0)}`\n"
        f"- **الفويسات المفرغة:** `{insights.get('voices_transcribed', 0)}` | **الصور المحللة:** `{insights.get('images_analyzed', 0)}`\n"
        f"- **مصطلحات أضيفت للقاموس:** `{insights.get('auto_added_glossary_terms', [])}`\n\n"
    )
    atomic_write_text(journal_p, prev + entry)

    push_res = _git_auto_push(root_path, insights) if auto_push else {"pushed": False, "reason": "auto_push_disabled"}

    return {
        "worker_alive": worker_alive,
        "bot_alive": bot_alive,
        "insights": insights,
        "push": push_res,
    }
