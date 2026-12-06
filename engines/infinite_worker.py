# -*- coding: utf-8 -*-
"""24/7 Infinite Sequential Worker: drains text_queue first, then priority business media_queue."""

from __future__ import annotations

import argparse
import datetime
import os
import pathlib
import sqlite3
import sys
import time
from typing import Any

# Put gemini-3.5-transcribe first when healthy (2-3s vs 503 overload on 3.6-flash), keeping 3.6-flash as fallback
os.environ.setdefault("MODELS_ORDER", "gemini-3.5-transcribe,gemini-3.6-flash")

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.bot_brain_builder import rebuild_bot_brain  # noqa: E402
from engines.domain_registry import get_worker_spec  # noqa: E402
from engines.pipeline_orchestrator import build_sequential_queues, run_queue_batch  # noqa: E402
from engines.store import _CAIRO_TZ, atomic_write_json, atomic_write_text, load_settings, now_iso, resolve_cfg_path  # noqa: E402

_DEF_WORKER_SPEC = get_worker_spec(ROOT)
if _DEF_WORKER_SPEC.get("models_order"):
    os.environ["MODELS_ORDER"] = ",".join(_DEF_WORKER_SPEC["models_order"])


def seconds_until_next_cairo_time(
    hour: int = 11,
    minute: int = 0,
    *,
    now_dt: datetime.datetime | None = None,
) -> float:
    """Seconds remaining until the next Cairo-local HH:MM (today when still ahead, otherwise tomorrow)."""
    current = now_dt.astimezone(_CAIRO_TZ) if now_dt is not None else datetime.datetime.now(_CAIRO_TZ)
    target = current.replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)
    if target <= current:
        target = target + datetime.timedelta(days=1)
    return max(0.0, (target - current).total_seconds())


def _read_queue_progress(pipe_db: pathlib.Path) -> dict[str, Any]:
    if not pipe_db.is_file():
        return {}
    con = sqlite3.connect(f"file:{pipe_db}?mode=ro", uri=True)
    con.execute("PRAGMA busy_timeout=15000;")
    try:
        tq_done = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='text_queue' AND status IN ('complete','empty_closed')").fetchone()[0])
        tq_pend = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='text_queue' AND status IN ('pending','dry_run_audited','paused_quota','blocked_pending_media','paused_with_failures')").fetchone()[0])
        mq_done = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='media_queue' AND status IN ('complete','empty_closed')").fetchone()[0])
        mq_pend = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='media_queue' AND status IN ('pending','dry_run_audited','paused_quota','blocked_pending_media','paused_with_failures','voices_done_images_pending')").fetchone()[0])
        v_done = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='voice' AND status='done'").fetchone()[0])
        i_done = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='image' AND status='done'").fetchone()[0])
        return {
            "text_done": tq_done,
            "text_pending": tq_pend,
            "media_done": mq_done,
            "media_pending": mq_pend,
            "voices_done": v_done,
            "images_done": i_done,
        }
    finally:
        con.close()


def write_worker_heartbeat(root_path: pathlib.Path, *, state: str, current_seq: int = 0, last_error: str = "") -> None:
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    status_path = resolve_cfg_path(root_path, settings, "worker_status_json")
    prog = _read_queue_progress(pipe_db)
    payload = {
        "pid": os.getpid(),
        "state": state,
        "current_seq_num": current_seq,
        "last_error": last_error,
        "updated_at": now_iso(),
        **prog,
    }
    atomic_write_json(status_path, payload)


def run_infinite_worker(
    root: str | pathlib.Path = ROOT,
    *,
    max_cycles: int = 0,
    auto_review_interval_sec: int = 0,
    auto_push: bool = False,
    voices_only: bool = False,
    sleep_until_11am: bool = False,
    exit_on_quota: bool = False,
    wake_hour: int = 11,
    wake_minute: int = 0,
) -> None:
    """
    Continuous unattended worker loop for external terminal execution (0% Antigravity quota):
    1) Ensure priority queues exist (priority_tier=0 text, 1 business media, 2 remaining media).
    2) Finish all text_queue chats first (local compaction + FTS5, 0 API calls).
    3) Process media_queue chat-by-chat: Voice (Gemini) + Vision (Doko/Shelby) + Chat Organizer (Doko/Shelby).
    4) Optionally run periodic sync/verify/push from Python without any Antigravity Cron.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    worker_spec = get_worker_spec(settings)
    if worker_spec.get("models_order"):
        os.environ["MODELS_ORDER"] = ",".join(worker_spec["models_order"])
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db.is_file():
        build_sequential_queues(root_path)

    pid_path = (
        resolve_cfg_path(root_path, settings, "worker_pid_file")
        if "worker_pid_file" in (settings.get("paths") or {})
        else (root_path / "state" / "infinite_worker.pid")
    )
    if pid_path.is_file():
        old_raw = pid_path.read_text(encoding="utf-8", errors="ignore").strip()
        if old_raw.isdigit() and int(old_raw) != os.getpid():
            from engines.loop_reviewer import _is_pid_running
            if _is_pid_running(int(old_raw)):
                print(f"[WORKER] Already running under PID {old_raw}; exiting duplicate instance.", flush=True)
                return
    atomic_write_text(pid_path, str(os.getpid()))

    mode_label = "voices-only" if voices_only else "full-media"
    print(
        f"[WORKER] Started (PID={os.getpid()}) | mode={mode_label} | Voice=Gemini | Vision+ChatOrganizer=ChatGPT_Doko<->ChatGPT_Shelby | Ctrl+C to pause safely.",
        flush=True,
    )

    cycle = 0
    last_brain_refresh = 0.0
    last_review_ts = time.time()
    try:
        while True:
            cycle += 1
            if max_cycles > 0 and cycle > max_cycles:
                break
            try:
                prog = _read_queue_progress(pipe_db)
                if prog.get("text_pending", 0) > 0:
                    write_worker_heartbeat(root_path, state="processing_text_queue")
                    res = run_queue_batch(
                        root_path,
                        queue_name="text_queue",
                        batch_size=int(worker_spec["text_batch_size"]),
                        dry_run=False,
                        allow_api_calls=False,
                        export_transcripts=False,
                    )
                    last_seq = res["items"][-1]["seq_num"] if res["items"] else 0
                    write_worker_heartbeat(root_path, state="processing_text_queue", current_seq=last_seq)
                    print(f"[TEXT] Compacted {res['processed_count']} chats (last seq={last_seq})", flush=True)
                    if res["processed_count"] == 0:
                        time.sleep(2)
                    continue

                # Once text_queue finishes (or every 15 mins), refresh bot brain cleanly
                if time.time() - last_brain_refresh > 900 or last_brain_refresh == 0.0:
                    try:
                        rebuild_bot_brain(root_path)
                    except Exception as exc:
                        err_msg = f"bot_brain_refresh_failed: {type(exc).__name__}: {str(exc)[:140]}"
                        write_worker_heartbeat(root_path, state="warning_brain_refresh", last_error=err_msg)
                        print(f"[BRAIN] Warning: {err_msg}", flush=True)
                    last_brain_refresh = time.time()

                if auto_review_interval_sec > 0 and (time.time() - last_review_ts) >= auto_review_interval_sec:
                    try:
                        from engines.loop_reviewer import run_review_cycle

                        r_out = run_review_cycle(root_path, auto_push=auto_push)
                        print(f"[REVIEW] Cycle done | push={r_out.get('push')}", flush=True)
                    except Exception as exc:
                        print(f"[REVIEW] Warning: {type(exc).__name__}: {str(exc)[:120]}", flush=True)
                    last_review_ts = time.time()

                if prog.get("media_pending", 0) > 0:
                    write_worker_heartbeat(root_path, state="processing_media_queue")
                    res = run_queue_batch(
                        root_path,
                        queue_name="media_queue",
                        batch_size=int(worker_spec["media_batch_size"]),
                        dry_run=False,
                        allow_api_calls=True,
                        export_transcripts=not voices_only,
                        voices_only=voices_only,
                    )
                    item = res["items"][-1] if res["items"] else {}
                    last_seq = item.get("seq_num", 0)
                    if res.get("quota_paused"):
                        wait_s = seconds_until_next_cairo_time(wake_hour, wake_minute) if sleep_until_11am else 45.0
                        state = "paused_until_11am_cairo" if (sleep_until_11am or exit_on_quota) else "paused_quota_cooldown"
                        write_worker_heartbeat(
                            root_path,
                            state=state,
                            current_seq=last_seq,
                            last_error="All Gemini keys in cooldown; checkpoint saved",
                        )
                        if exit_on_quota:
                            print(f"[QUOTA] Cooldown at seq={last_seq}; exiting with state={state}.", flush=True)
                            return
                        print(f"[QUOTA] Cooldown at seq={last_seq}; sleeping {int(wait_s)}s until next Cairo wake checkpoint...", flush=True)
                        remaining = wait_s
                        while remaining > 0:
                            chunk = min(remaining, 30.0)
                            time.sleep(chunk)
                            remaining -= chunk
                    else:
                        write_worker_heartbeat(root_path, state="processing_media_queue", current_seq=last_seq)
                        after = _read_queue_progress(pipe_db)
                        print(
                            f"[MEDIA] seq={last_seq} status={item.get('status')} topic={item.get('primary_topic')} "
                            f"organizer={item.get('chat_organizer_status')}/{item.get('chat_organizer_provider') or 'local'} "
                            f"| total media_done={after.get('media_done', 0)} voices={after.get('voices_done', 0)} images={after.get('images_done', 0)}",
                            flush=True,
                        )
                        time.sleep(1.0)
                    continue

                write_worker_heartbeat(root_path, state="all_caught_up")
                print("[WORKER] All queues caught up! Sleeping 60s...", flush=True)
                time.sleep(60)
            except Exception as exc:
                write_worker_heartbeat(root_path, state="recovering_error", last_error=f"{type(exc).__name__}: {str(exc)[:180]}")
                print(f"[RECOVER] {type(exc).__name__}: {str(exc)[:160]} — retrying in 15s", flush=True)
                time.sleep(15)
    except KeyboardInterrupt:
        write_worker_heartbeat(root_path, state="paused_by_user")
        print("\n[WORKER] Paused safely by user (Ctrl+C). Checkpoint preserved.", flush=True)
    finally:
        try:
            if pid_path.is_file() and pid_path.read_text(encoding="utf-8", errors="ignore").strip() == str(os.getpid()):
                pid_path.unlink(missing_ok=True)
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WhatsApp_Bridge_Concept Standalone Worker")
    parser.add_argument("--max-cycles", type=int, default=0, help="Stop after N batches (0 = run continuously)")
    parser.add_argument("--auto-review-min", type=int, default=0, help="Run loop review in Python every N minutes (0 = off)")
    parser.add_argument("--auto-push", action="store_true", help="Allow GitHub push during --auto-review-min cycles")
    parser.add_argument("--voices-only", action="store_true", help="Process voice media only and park chats with pending images")
    parser.add_argument("--sleep-until-11am", action="store_true", help="On quota pause, sleep until the next Cairo wake time instead of short retries")
    parser.add_argument("--exit-on-quota", action="store_true", help="On quota pause, write paused_until_11am_cairo and exit")
    parser.add_argument("--wake-hour", type=int, default=11, help="Cairo wake hour for --sleep-until-11am")
    parser.add_argument("--wake-minute", type=int, default=0, help="Cairo wake minute for --sleep-until-11am")
    args = parser.parse_args(argv)
    run_infinite_worker(
        ROOT,
        max_cycles=args.max_cycles,
        auto_review_interval_sec=max(0, args.auto_review_min) * 60,
        auto_push=args.auto_push,
        voices_only=args.voices_only,
        sleep_until_11am=args.sleep_until_11am,
        exit_on_quota=args.exit_on_quota,
        wake_hour=args.wake_hour,
        wake_minute=args.wake_minute,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
