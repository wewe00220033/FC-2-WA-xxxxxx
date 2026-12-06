# -*- coding: utf-8 -*-
"""Thread-local HTTP byte meter and persistent per-provider network bandwidth tracker."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import threading
import urllib.parse
from contextlib import contextmanager
from typing import Any, Iterator

from engines.store import atomic_write_json, load_settings, now_iso, resolve_cfg_path

_TLS = threading.local()
_HOOK_LOCK = threading.Lock()
_HOOKS_INSTALLED = False
_DB_WRITE_LOCK = threading.Lock()


def _current_bucket() -> dict[str, Any] | None:
    return getattr(_TLS, "bucket", None)


def _add_counts(*, tx: int = 0, rx: int = 0, reqs: int = 0) -> None:
    b = _current_bucket()
    if b is not None:
        b["tx_bytes"] += max(0, int(tx))
        b["rx_bytes"] += max(0, int(rx))
        b["requests"] += max(0, int(reqs))


def _headers_byte_size(headers: Any) -> int:
    if not headers:
        return 0
    try:
        items = headers.items()
    except Exception:
        return 0
    total = 0
    for k, v in items:
        total += len(str(k).encode("utf-8", errors="ignore")) + len(str(v).encode("utf-8", errors="ignore")) + 4
    return total


def _estimate_request_bytes(method: str, url: str, kwargs: dict[str, Any]) -> int:
    body = kwargs.get("data")
    content = kwargs.get("content")
    j = kwargs.get("json")
    body_len = 0
    if j is not None:
        try:
            body_len = len(json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        except Exception:
            body_len = len(str(j).encode("utf-8", errors="ignore"))
    elif isinstance(content, (bytes, bytearray)):
        body_len = len(content)
    elif isinstance(body, (bytes, bytearray)):
        body_len = len(body)
    elif isinstance(body, str):
        body_len = len(body.encode("utf-8", errors="ignore"))
    elif isinstance(body, dict):
        body_len = len(urllib.parse.urlencode(body, doseq=True).encode("utf-8"))
    elif body is not None:
        body_len = len(str(body).encode("utf-8", errors="ignore"))

    req_line = len(str(method).encode("ascii", errors="ignore")) + len(str(url).encode("utf-8", errors="ignore")) + 12
    hdrs_len = _headers_byte_size(kwargs.get("headers"))
    return req_line + hdrs_len + body_len


def _wrap_response_rx(resp: Any, is_stream: bool) -> Any:
    rx_hdrs = _headers_byte_size(getattr(resp, "headers", None)) + 16
    _add_counts(rx=rx_hdrs)
    if is_stream and (hasattr(resp, "iter_content") or hasattr(resp, "iter_lines")):
        in_iter_content = [False]
        if hasattr(resp, "iter_content"):
            orig_iter = resp.iter_content

            def _counted_iter(*ia: Any, **ik: Any) -> Any:
                in_iter_content[0] = True
                try:
                    for chunk in orig_iter(*ia, **ik):
                        if chunk:
                            _add_counts(rx=len(chunk))
                        yield chunk
                finally:
                    in_iter_content[0] = False

            resp.iter_content = _counted_iter
        if hasattr(resp, "iter_lines"):
            orig_lines = resp.iter_lines

            def _counted_lines(*ia: Any, **ik: Any) -> Any:
                for line in orig_lines(*ia, **ik):
                    if line and not in_iter_content[0]:
                        n_bytes = len(line) if isinstance(line, (bytes, bytearray)) else len(str(line).encode("utf-8", errors="ignore"))
                        _add_counts(rx=n_bytes + 1)
                    yield line

            resp.iter_lines = _counted_lines
        return resp

    try:
        raw_content = getattr(resp, "content", b"") or b""
        _add_counts(rx=len(raw_content))
    except Exception:
        pass
    return resp


def _ensure_http_hooks_installed() -> None:
    global _HOOKS_INSTALLED
    if _HOOKS_INSTALLED:
        return
    with _HOOK_LOCK:
        if _HOOKS_INSTALLED:
            return
        try:
            import requests

            orig_req = requests.Session.request
            if not getattr(orig_req, "_wb_net_hooked", False):
                def _tracked_requests_request(self: Any, method: Any, url: Any, *args: Any, **kwargs: Any) -> Any:
                    if _current_bucket() is None:
                        return orig_req(self, method, url, *args, **kwargs)
                    _add_counts(tx=_estimate_request_bytes(str(method), str(url), kwargs), reqs=1)
                    resp = orig_req(self, method, url, *args, **kwargs)
                    return _wrap_response_rx(resp, bool(kwargs.get("stream")))

                setattr(_tracked_requests_request, "_wb_net_hooked", True)
                requests.Session.request = _tracked_requests_request  # type: ignore[method-assign]
        except Exception:
            pass

        try:
            from curl_cffi.requests import Session as CurlSession

            orig_curl_req = CurlSession.request
            if not getattr(orig_curl_req, "_wb_net_hooked", False):
                def _tracked_curl_request(self: Any, method: Any, url: Any, *args: Any, **kwargs: Any) -> Any:
                    if _current_bucket() is None:
                        return orig_curl_req(self, method, url, *args, **kwargs)
                    _add_counts(tx=_estimate_request_bytes(str(method), str(url), kwargs), reqs=1)
                    resp = orig_curl_req(self, method, url, *args, **kwargs)
                    return _wrap_response_rx(resp, bool(kwargs.get("stream")))

                setattr(_tracked_curl_request, "_wb_net_hooked", True)
                CurlSession.request = _tracked_curl_request  # type: ignore[method-assign]
        except Exception:
            pass

        _HOOKS_INSTALLED = True


@contextmanager
def track_provider_network(provider: str) -> Iterator[dict[str, Any]]:
    """Measure TX/RX HTTP bytes performed by the current thread during a single provider call."""
    _ensure_http_hooks_installed()
    prev_bucket = _current_bucket()
    bucket: dict[str, Any] = {
        "provider": provider,
        "requests": 0,
        "tx_bytes": 0,
        "rx_bytes": 0,
        "total_bytes": 0,
    }
    _TLS.bucket = bucket
    try:
        yield bucket
    finally:
        bucket["total_bytes"] = int(bucket["tx_bytes"]) + int(bucket["rx_bytes"])
        _TLS.bucket = prev_bucket
        if prev_bucket is not None:
            prev_bucket["requests"] += int(bucket["requests"])
            prev_bucket["tx_bytes"] += int(bucket["tx_bytes"])
            prev_bucket["rx_bytes"] += int(bucket["rx_bytes"])
            prev_bucket["total_bytes"] = int(prev_bucket["tx_bytes"]) + int(prev_bucket["rx_bytes"])


def _ensure_net_table(con: sqlite3.Connection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS network_usage_stats (
            provider TEXT PRIMARY KEY,
            calls_ok INTEGER NOT NULL DEFAULT 0,
            calls_err INTEGER NOT NULL DEFAULT 0,
            requests_count INTEGER NOT NULL DEFAULT 0,
            tx_bytes INTEGER NOT NULL DEFAULT 0,
            rx_bytes INTEGER NOT NULL DEFAULT 0,
            total_bytes INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        )
        """
    )


def record_network_usage(
    root: str | pathlib.Path,
    *,
    provider: str,
    stats: dict[str, Any],
    ok: bool = True,
) -> dict[str, Any]:
    """Persist cumulative per-provider HTTP bytes atomically into pipeline.db + state/network_usage.json."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    pipe_db.parent.mkdir(parents=True, exist_ok=True)
    snap_path = root_path / "state" / "network_usage.json"

    tx_b = max(0, int(stats.get("tx_bytes", 0) or 0))
    rx_b = max(0, int(stats.get("rx_bytes", 0) or 0))
    tot_b = max(tx_b + rx_b, int(stats.get("total_bytes", 0) or 0))
    reqs = max(0, int(stats.get("requests", 0) or 0))
    ok_inc = 1 if ok else 0
    err_inc = 0 if ok else 1
    ts = now_iso()

    with _DB_WRITE_LOCK:
        con = sqlite3.connect(str(pipe_db), timeout=30.0)
        try:
            con.execute("PRAGMA journal_mode=WAL;")
            con.execute("PRAGMA busy_timeout=15000;")
            _ensure_net_table(con)
            con.execute(
                """
                INSERT INTO network_usage_stats (
                    provider, calls_ok, calls_err, requests_count, tx_bytes, rx_bytes, total_bytes, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider) DO UPDATE SET
                    calls_ok = network_usage_stats.calls_ok + excluded.calls_ok,
                    calls_err = network_usage_stats.calls_err + excluded.calls_err,
                    requests_count = network_usage_stats.requests_count + excluded.requests_count,
                    tx_bytes = network_usage_stats.tx_bytes + excluded.tx_bytes,
                    rx_bytes = network_usage_stats.rx_bytes + excluded.rx_bytes,
                    total_bytes = network_usage_stats.total_bytes + excluded.total_bytes,
                    updated_at = excluded.updated_at
                """,
                (str(provider or "unknown"), ok_inc, err_inc, reqs, tx_b, rx_b, tot_b, ts),
            )
            con.commit()
            summary = _read_summary_from_con(con)
        finally:
            con.close()
        atomic_write_json(snap_path, summary)
        return summary


def _read_summary_from_con(con: sqlite3.Connection) -> dict[str, Any]:
    rows = con.execute(
        "SELECT provider, calls_ok, calls_err, requests_count, tx_bytes, rx_bytes, total_bytes, updated_at "
        "FROM network_usage_stats ORDER BY total_bytes DESC"
    ).fetchall()
    by_provider: dict[str, Any] = {}
    tot_tx = tot_rx = tot_all = tot_reqs = tot_ok = tot_err = 0
    for prov, c_ok, c_err, reqs, tx_b, rx_b, sum_b, upd in rows:
        calls = int(c_ok) + int(c_err)
        tot_tx += int(tx_b)
        tot_rx += int(rx_b)
        tot_all += int(sum_b)
        tot_reqs += int(reqs)
        tot_ok += int(c_ok)
        tot_err += int(c_err)
        by_provider[str(prov)] = {
            "calls_ok": int(c_ok),
            "calls_err": int(c_err),
            "requests": int(reqs),
            "tx_bytes": int(tx_b),
            "rx_bytes": int(rx_b),
            "total_bytes": int(sum_b),
            "total_mb": round(sum_b / (1024.0 * 1024.0), 3),
            "avg_kb_per_call": round((sum_b / 1024.0) / max(1, calls), 2),
            "updated_at": str(upd),
        }
    return {
        "updated_at": now_iso(),
        "total_calls_ok": tot_ok,
        "total_calls_err": tot_err,
        "total_requests": tot_reqs,
        "total_tx_bytes": tot_tx,
        "total_rx_bytes": tot_rx,
        "total_bytes": tot_all,
        "total_mb": round(tot_all / (1024.0 * 1024.0), 3),
        "by_provider": by_provider,
    }


def get_network_usage_summary(root: str | pathlib.Path) -> dict[str, Any]:
    """Read cumulative measured network usage from pipeline.db safely (read-only) or JSON snapshot."""
    root_path = pathlib.Path(root).resolve()
    snap_path = root_path / "state" / "network_usage.json"
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if pipe_db.is_file():
        try:
            con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
            con.execute("PRAGMA busy_timeout=15000;")
            try:
                has_tbl = con.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='network_usage_stats'"
                ).fetchone()[0]
                if has_tbl:
                    return _read_summary_from_con(con)
            finally:
                con.close()
        except sqlite3.Error:
            pass
    if snap_path.is_file():
        try:
            return json.loads(snap_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "updated_at": now_iso(),
        "total_calls_ok": 0,
        "total_calls_err": 0,
        "total_requests": 0,
        "total_tx_bytes": 0,
        "total_rx_bytes": 0,
        "total_bytes": 0,
        "total_mb": 0.0,
        "by_provider": {},
    }
