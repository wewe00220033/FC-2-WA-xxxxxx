# -*- coding: utf-8 -*-
"""Offline Crypt15 decryption (wa-crypt-tools) and HTML/JSON export (WhatsApp-Chat-Exporter)."""

from __future__ import annotations

import os
import pathlib
import re
import sqlite3
import subprocess
import sys
import zlib
from typing import Any

from engines.store import atomic_write_json, load_settings, now_iso, resolve_cfg_path

_HEX_64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def normalize_64_key(raw_key: str) -> str:
    """Normalize and validate a 64-digit hex WhatsApp E2EE key without storing it."""
    cleaned = re.sub(r"[\s\-:_]+", "", (raw_key or "").strip())
    if not _HEX_64_RE.fullmatch(cleaned):
        raise ValueError(
            "Invalid 64-digit key format: expected 64 hexadecimal characters (0-9, a-f)."
        )
    return cleaned.lower()


def _find_wtsexporter_cmd() -> list[str]:
    scripts_dir = pathlib.Path(sys.executable).resolve().parent / "Scripts"
    candidates = [
        scripts_dir / "wtsexporter.exe",
        pathlib.Path.home() / "AppData" / "Roaming" / "Python" / f"Python{sys.version_info.major}{sys.version_info.minor}" / "Scripts" / "wtsexporter.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return [str(cand)]
    return [sys.executable, "-m", "WhatsApp_Chat_Exporter"]


def decrypt_crypt15_file(enc_path: pathlib.Path, out_path: pathlib.Path, hex_key: str) -> dict[str, Any]:
    """Decrypt a single .crypt15 file in-memory via wa-crypt-tools and verify SQLite when applicable."""
    from wa_crypt_tools.lib.db.dbfactory import DatabaseFactory
    from wa_crypt_tools.lib.key.keyfactory import KeyFactory

    normalized = normalize_64_key(hex_key)
    key = KeyFactory.new(normalized)

    with enc_path.open("rb") as f_enc:
        db = DatabaseFactory.from_file(f_enc)
        raw_decrypted = db.decrypt(key, f_enc.read())

    try:
        z_obj = zlib.decompressobj()
        payload = z_obj.decompress(raw_decrypted)
    except zlib.error:
        payload = bytes(raw_decrypted)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    tmp_path.write_bytes(payload)
    os.replace(tmp_path, out_path)

    is_sqlite = payload[:16] == b"SQLite format 3\x00"
    table_count = 0
    if is_sqlite:
        con = sqlite3.connect(f"file:{out_path}?mode=ro", uri=True)
        try:
            table_count = con.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
            ).fetchone()[0]
        finally:
            con.close()

    return {
        "source": str(enc_path),
        "output": str(out_path),
        "bytes": len(payload),
        "is_sqlite": is_sqlite,
        "table_count": table_count,
    }


def export_decrypted_chats(
    root: str | pathlib.Path,
    *,
    db_path: pathlib.Path,
    wa_path: pathlib.Path | None,
    media_dir: pathlib.Path | None,
    out_dir: pathlib.Path,
) -> dict[str, Any]:
    """Run WhatsApp-Chat-Exporter offline against decrypted msgstore.db + wa.db."""
    out_dir.mkdir(parents=True, exist_ok=True)
    json_out = out_dir / "json"
    json_out.mkdir(parents=True, exist_ok=True)

    cmd = _find_wtsexporter_cmd() + [
        "--android",
        "--db",
        str(db_path),
        "--output",
        str(out_dir / "html"),
        "--json",
        str(json_out),
        "--per-chat",
        "--avoid-encoding-json",
        "--time-offset",
        "2",
        "--no-banner",
        "--dont-filter-empty",
    ]
    if wa_path and wa_path.is_file():
        cmd.extend(["--wa", str(wa_path)])
    if media_dir and media_dir.is_dir():
        cmd.extend(["--media", str(media_dir)])

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    html_files = list((out_dir / "html").rglob("*.html")) if (out_dir / "html").is_dir() else []
    json_files = list(json_out.rglob("*.json"))
    return {
        "returncode": proc.returncode,
        "html_count": len(html_files),
        "json_count": len(json_files),
        "out_dir": str(out_dir),
        "stderr_tail": (proc.stderr or "")[-600:],
    }


def decrypt_and_export_w4b(
    root: str | pathlib.Path,
    *,
    hex_key: str,
    run_export: bool = True,
) -> dict[str, Any]:
    """Decrypt pulled WhatsApp Business crypt15 databases and optionally export HTML/JSON."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    extracted_dir = resolve_cfg_path(root_path, settings, "extracted_dir")
    w4b_dir = extracted_dir / "w4b"
    dec_dir = w4b_dir / "decrypted"

    targets = [
        (w4b_dir / "Databases" / "msgstore.db.crypt15", dec_dir / "msgstore.db"),
        (w4b_dir / "Backups" / "wa.db.crypt15", dec_dir / "wa.db"),
        (w4b_dir / "Backups" / "smb_backup.db.crypt15", dec_dir / "smb_backup.db"),
        (w4b_dir / "Backups" / "chatsettingsbackup.db.crypt15", dec_dir / "chatsettingsbackup.db"),
    ]

    decrypted_results: list[dict[str, Any]] = []
    for src, dst in targets:
        if src.is_file():
            decrypted_results.append(decrypt_crypt15_file(src, dst, hex_key))

    msgstore_db = dec_dir / "msgstore.db"
    wa_db = dec_dir / "wa.db"
    export_res: dict[str, Any] | None = None
    if run_export and msgstore_db.is_file():
        media_dir = w4b_dir / "Media" if (w4b_dir / "Media").is_dir() else None
        export_res = export_decrypted_chats(
            root_path,
            db_path=msgstore_db,
            wa_path=wa_db if wa_db.is_file() else None,
            media_dir=media_dir,
            out_dir=w4b_dir / "exported",
        )

    summary = {
        "updated_at": now_iso(),
        "decrypted": decrypted_results,
        "export": export_res,
    }
    atomic_write_json(w4b_dir / "decrypt_summary.json", summary)
    return summary
