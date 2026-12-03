# -*- coding: utf-8 -*-
"""Integrity guard hook for dynamic tools audit compliance."""

from __future__ import annotations

import pathlib

from engines.store import load_settings
from engines.tools_audit import run_tools_audit


def validate_tools_audit(root: str | pathlib.Path) -> list[str]:
    """Return error strings if `tools_audit` is enabled and catalog+md exist and fail audit checks; skip gracefully otherwise."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    cfg = settings.get("tools_audit")
    if not isinstance(cfg, dict) or not cfg.get("enabled", True):
        return []
    cat_path = (root_path / str(cfg.get("catalog_file") or "state/tools_catalog.json")).resolve()
    md_path = (root_path / str(cfg.get("audit_md") or "TOOLS_AUDIT_AND_TARGETS.md")).resolve()
    if not cat_path.is_file() or not md_path.is_file():
        return []
    res = run_tools_audit(root_path, mark_reviewed=False, sync=False)
    return list(res.get("errors", []))
