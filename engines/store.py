# -*- coding: utf-8 -*-
"""Shared config loader, atomic UTF-8 persistence, and timestamp utilities."""

from __future__ import annotations

import datetime as _dt
import json
import os
import pathlib
import re
import tempfile
import time
from typing import Any

try:
    from zoneinfo import ZoneInfo

    _CAIRO_TZ: _dt.tzinfo = ZoneInfo("Africa/Cairo")
except Exception:
    _CAIRO_TZ = _dt.timezone(_dt.timedelta(hours=2))
_DEFAULT_SETTINGS_REL = pathlib.Path("config") / "settings.json"


def now_iso() -> str:
    """Return current local Cairo timestamp in ISO-8601 format."""
    return _dt.datetime.now(_CAIRO_TZ).isoformat(timespec="seconds")


def load_settings(root: str | pathlib.Path) -> dict[str, Any]:
    """Load config/settings.json as the single source of truth."""
    root_path = pathlib.Path(root).resolve()
    cfg_path = root_path / _DEFAULT_SETTINGS_REL
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing settings file: {cfg_path}")
    return json.loads(cfg_path.read_text(encoding="utf-8"))


def resolve_cfg_path(root: str | pathlib.Path, settings: dict[str, Any], key: str) -> pathlib.Path:
    """Resolve a relative path from settings['paths'][key] safely inside project root."""
    rel = settings.get("paths", {}).get(key)
    if not rel or not isinstance(rel, str):
        raise KeyError(f"Missing path setting: paths.{key}")
    root_resolved = pathlib.Path(root).resolve()
    target = (root_resolved / rel).resolve()
    target.relative_to(root_resolved)
    return target


def read_json(path: pathlib.Path, default: Any = None) -> Any:
    """Read UTF-8 JSON file or return default when absent."""
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_write_text(path: pathlib.Path, content: str) -> None:
    """Write UTF-8 text atomically via temp file + fsync + replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.replace("\r\n", "\n")
    if normalized and not normalized.endswith("\n"):
        normalized += "\n"
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
            fh.flush()
            os.fsync(fh.fileno())
        for attempt in range(6):
            try:
                os.replace(tmp_path, path)
                break
            except PermissionError:
                if attempt >= 5:
                    raise
                time.sleep(0.05 * (attempt + 1))
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def atomic_write_json(path: pathlib.Path, data: Any) -> None:
    """Serialize data to readable UTF-8 JSON atomically."""
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    atomic_write_text(path, payload)


def normalize_identifier(value: str) -> str:
    """Normalize phone/JID/group identifier for deduplication."""
    cleaned = re.sub(r"\s+", "", value.strip().lower())
    return cleaned
