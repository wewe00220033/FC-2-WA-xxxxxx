# -*- coding: utf-8 -*-
"""Google Drive / Colab voice media bundle export-import helpers."""

from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import sqlite3
from typing import Any

from engines.domain_registry import get_drive_media_spec
from engines.store import atomic_write_text, load_settings, now_iso, resolve_cfg_path
from voice_transcriber.bridge_worker import ensure_voice_glossary_applied

_TERMINAL_SKIP = {"done", "untranscribable_empty"}
_CONTROL_OUTPUT_FILES = {"run_state.json", "_voices_index.json", "manifest.json"}
_VOICE_REL_PREFIXES = ("Media/WhatsApp Business Voice Notes/", "Media/WhatsApp Business Audio/")


def _safe_int(val: Any) -> int:
    raw = str(val or "").strip().lower()
    if not raw or raw in {"none", "null", "unknown", "na", "n/a"}:
        return 0
    try:
        return int(raw)
    except (TypeError, ValueError):
        return 0


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_slug(value: Any) -> str:
    return str(value).replace("/", "_").replace("\\", "_").replace(":", "_")


def _find_manifest_path(input_dir: pathlib.Path) -> pathlib.Path | None:
    candidates = [input_dir / "manifest.jsonl", input_dir.parent / "manifest.jsonl"]
    manifest_path = next((p for p in candidates if p.is_file()), None)
    if manifest_path is None:
        for p in sorted(input_dir.rglob("manifest.jsonl")):
            manifest_path = p
            break
    return manifest_path


def _load_manifest_file(manifest_path: pathlib.Path) -> dict[int, dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        out[int(item["msg_id"])] = item
    return out


def _read_manifest(input_dir: pathlib.Path) -> dict[int, dict[str, Any]]:
    manifest_path = _find_manifest_path(input_dir)
    if manifest_path is None:
        raise FileNotFoundError(f"manifest.jsonl not found under {input_dir}")
    return _load_manifest_file(manifest_path)


def _parse_md_output(path: pathlib.Path) -> dict[str, Any] | None:
    """Parse the scheduled-Drive markdown transcript layout into a Colab-style payload."""
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return None
    if "### RAW_TRANSCRIPT" not in text and "### METADATA" not in text:
        return None
    sections: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("### "):
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            current = stripped[4:].strip().upper()
            buf = []
            continue
        if current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf).strip()

    data: dict[str, Any] = {}
    meta_raw = sections.get("METADATA", "").strip()
    if meta_raw:
        body = "\n".join(l for l in meta_raw.splitlines() if not l.strip().startswith("```")).strip()
        parsed: Any = None
        if body.startswith("{"):
            try:
                parsed = json.loads(body)
            except Exception:
                parsed = None
        if isinstance(parsed, dict):
            data.update(parsed)
        else:
            for line in body.splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip().lstrip("-*").strip().strip("`")
                    if key:
                        data[key] = value.strip().strip("`")
    raw_md = sections.get("RAW_TRANSCRIPT", "").strip()
    pol_md = sections.get("POLISHED_TRANSCRIPT", "").strip()
    if raw_md:
        data["raw_text"] = raw_md
    if pol_md:
        data["polished_text"] = pol_md
    if not str(data.get("status") or "").strip():
        data["status"] = "done" if (raw_md or pol_md) else "failed"
    return data


def _build_msgstore_fallback_index(
    s_con: sqlite3.Connection,
    p_con: sqlite3.Connection,
) -> dict[str, Any]:
    """Build O(1) lookup indexes once so importing 12K+ scheduled outputs finishes cleanly in <1s."""
    chat_to_seq: dict[int, int] = {}
    try:
        q_rows = p_con.execute(
            "SELECT seq_num, chat_row_id, merged_lids_json FROM queue_chats WHERE queue_name = 'media_queue' ORDER BY seq_num ASC"
        ).fetchall()
        for seq_num, cid, meta_raw in q_rows:
            s_i = int(seq_num)
            if cid is not None:
                chat_to_seq.setdefault(int(cid), s_i)
            if meta_raw:
                try:
                    meta = json.loads(meta_raw)
                    ids = meta.get("chat_row_ids") if isinstance(meta, dict) else meta
                    if isinstance(ids, list):
                        for raw_cid in ids:
                            if str(raw_cid).lstrip("-").isdigit():
                                chat_to_seq.setdefault(int(raw_cid), s_i)
                except Exception:
                    continue
    except sqlite3.Error:
        pass

    by_id: dict[int, tuple[int, int, str, int]] = {}
    by_rel: dict[str, tuple[int, int, str, int]] = {}
    by_stem: dict[str, tuple[int, int, str, int]] = {}
    rows = s_con.execute(
        "SELECT m._id, m.chat_row_id, mm.file_path FROM message m "
        "JOIN message_media mm ON mm.message_row_id = m._id "
        "ORDER BY m._id ASC"
    ).fetchall()
    for mid_raw, cid_raw, fp_raw in rows:
        mid = int(mid_raw)
        cid = int(cid_raw)
        rel_norm = str(fp_raw or "").replace("\\", "/").lstrip("/")
        seq_num = chat_to_seq.get(cid, 0)
        entry = (mid, cid, rel_norm, seq_num)
        by_id[mid] = entry
        if rel_norm:
            by_rel.setdefault(rel_norm, entry)
            stem = pathlib.PurePosixPath(rel_norm).stem
            if stem:
                by_stem.setdefault(stem, entry)
    return {"by_id": by_id, "by_rel": by_rel, "by_stem": by_stem}


def _resolve_from_index(
    index: dict[str, Any],
    *,
    msg_id: int,
    rel_hint: str,
    file_stem: str,
) -> tuple[int, int, str, int] | None:
    if msg_id > 0 and msg_id in index["by_id"]:
        return index["by_id"][msg_id]
    if rel_hint:
        hint = rel_hint.replace("\\", "/").lstrip("/")
        if hint in index["by_rel"]:
            return index["by_rel"][hint]
        for pref in _VOICE_REL_PREFIXES:
            if (pref + hint) in index["by_rel"]:
                return index["by_rel"][pref + hint]
    if file_stem and file_stem in index["by_stem"]:
        return index["by_stem"][file_stem]
    return None


def export_media_drive_bundle(
    root: str | pathlib.Path,
    *,
    out_dir: str | pathlib.Path | None = None,
    kind: str = "voice",
    limit: int = 0,
    batch_size: int = 500,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Export queued WhatsApp voice OR image media as a secret-free Drive/Colab bundle."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    extracted_dir = resolve_cfg_path(root_path, settings, "extracted_dir")
    w4b_dir = extracted_dir / "w4b"
    src_db = w4b_dir / "decrypted" / "msgstore.db"
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not src_db.is_file():
        raise FileNotFoundError(f"msgstore.db not found: {src_db}")
    if not pipe_db.is_file():
        raise FileNotFoundError(f"pipeline.db not found: {pipe_db}")

    adapter_spec = get_drive_media_spec(settings, kind=kind)
    media_kind = str(adapter_spec["media_type"])
    msg_type = int(adapter_spec["msg_type"])
    default_folder = f"{media_kind}_drive_bundle"
    out_root = pathlib.Path(out_dir).resolve() if out_dir is not None else (root_path / "workspaces" / default_folder).resolve()

    p_con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
    s_con = sqlite3.connect(f"file:{src_db.as_posix()}?mode=ro", uri=True)
    p_con.execute("PRAGMA busy_timeout=15000;")
    s_con.execute("PRAGMA busy_timeout=15000;")
    rows: list[dict[str, Any]] = []
    try:
        q_rows = p_con.execute(
            """
            SELECT seq_num, chat_row_id, merged_lids_json
            FROM queue_chats
            WHERE queue_name = 'media_queue'
            ORDER BY priority_tier ASC, seq_num ASC
            """
        ).fetchall()
        for seq_num, cid, meta_raw in q_rows:
            meta = json.loads(meta_raw or "{}")
            all_cids = meta.get("chat_row_ids") or [cid]
            placeholders = ",".join("?" for _ in all_cids)
            media_rows = s_con.execute(
                f"""
                SELECT m._id, m.chat_row_id, mm.file_path
                FROM message m
                JOIN message_media mm ON mm.message_row_id = m._id
                WHERE m.chat_row_id IN ({placeholders}) AND m.message_type = ?
                ORDER BY m.timestamp ASC, m._id ASC
                """,
                (*all_cids, msg_type),
            ).fetchall()
            for mid, chat_row_id, rel_path in media_rows:
                mi = p_con.execute("SELECT status FROM media_items WHERE msg_id = ?", (int(mid),)).fetchone()
                if mi and str(mi[0]) in _TERMINAL_SKIP:
                    continue
                rel_norm = str(rel_path or "").replace("\\", "/")
                abs_path = (w4b_dir / rel_norm) if rel_norm else pathlib.Path("")
                if not rel_norm or not abs_path.is_file():
                    continue
                rows.append({
                    "seq_num": int(seq_num),
                    "chat_row_id": int(chat_row_id),
                    "msg_id": int(mid),
                    "media_type": media_kind,
                    "rel_path": rel_norm,
                    "abs_path": abs_path,
                })
                if limit and len(rows) >= int(limit):
                    break
            if limit and len(rows) >= int(limit):
                break
    finally:
        p_con.close()
        s_con.close()

    manifest: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, 1):
        batch_no = ((idx - 1) // max(1, int(batch_size))) + 1
        batch_name = f"batch_{batch_no:03d}"
        ext = row["abs_path"].suffix or ".opus"
        dst_name = f"seq_{row['seq_num']:05d}__chat_{row['chat_row_id']}__msg_{row['msg_id']}{ext}"
        bundle_rel = f"{batch_name}/{dst_name}"
        item = {
            "seq_num": row["seq_num"],
            "chat_row_id": row["chat_row_id"],
            "msg_id": row["msg_id"],
            "media_type": row["media_type"],
            "media_adapter": adapter_spec["kind"],
            "processor": adapter_spec["processor"],
            "expected_output_schema": list(adapter_spec["output_fields"]),
            "retry_policy": "skip_done_only",
            "rel_path": row["rel_path"],
            "bundle_rel_path": bundle_rel,
            "sha256": _sha256(row["abs_path"]),
        }
        manifest.append(item)
        if not dry_run:
            dst = out_root / bundle_rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(row["abs_path"], dst)

    if not dry_run:
        out_root.mkdir(parents=True, exist_ok=True)
        atomic_write_text(
            out_root / "manifest.jsonl",
            "\n".join(json.dumps(m, ensure_ascii=False) for m in manifest) + ("\n" if manifest else ""),
        )
        vt_dir = root_path / "voice_transcriber"
        for name in ("glossary.json", "roles.json", "glossary.py"):
            src = vt_dir / name
            if src.is_file():
                shutil.copy2(src, out_root / name)
        colab_src = root_path / "scripts" / "colab_transcribe_drive.py"
        if colab_src.is_file():
            shutil.copy2(colab_src, out_root / "colab_transcribe_drive.py")
        readme = (
            "# Drive / Colab Media Bundle\n\n"
            "1. Upload this entire folder (`" + out_root.name + "`) to `Google Drive -> MyDrive`.\n"
            "2. Open Google Colab (`https://colab.research.google.com`) and add Secret `GEMINI_API_KEYS` (enabled for notebook access).\n"
            "3. Run these cells in Colab:\n\n"
            "```python\n"
            "from google.colab import drive, userdata\n"
            "drive.mount('/content/drive')\n"
            "```\n\n"
            "```bash\n"
            "!pip install -q google-generativeai\n"
            "```\n\n"
            "```python\n"
            "import os\n"
            "os.environ['GEMINI_API_KEYS'] = userdata.get('GEMINI_API_KEYS')\n"
            "os.environ['GEMINI_MODEL'] = 'gemini-2.5-flash'\n"
            f"BUNDLE_DIR = '/content/drive/MyDrive/{out_root.name}'\n"
            "!python \"$BUNDLE_DIR/colab_transcribe_drive.py\" \"$BUNDLE_DIR\"\n"
            "```\n\n"
            "4. If quota stops early, just re-run the last cell next day (`run_state.json` & `status=done + sha256` skip completed files automatically).\n"
            "5. Download `outputs/` back into this bundle folder and run:\n"
            "   `python -X utf8 cli.py import-voice-drive --input-dir <bundle-folder>` (or `.\\scripts\\drive_voice_sync.ps1 -Action import`).\n\n"
            "This bundle intentionally excludes `keys.json`, `.env`, and all local runtime secrets.\n"
        )
        atomic_write_text(out_root / "README_COLAB_UPLOAD.md", readme)

    return {
        "ok": True,
        "dry_run": bool(dry_run),
        "out_dir": str(out_root),
        "kind": media_kind,
        "selected_count": len(rows),
        "exported_count": 0 if dry_run else len(rows),
        "batch_size": int(batch_size),
        "batches": ((len(rows) - 1) // max(1, int(batch_size)) + 1) if rows else 0,
        "items": [{k: v for k, v in m.items() if k != "sha256"} for m in manifest[:25]],
    }


def import_media_drive_outputs(root: str | pathlib.Path, *, input_dir: str | pathlib.Path) -> dict[str, Any]:
    """Import Colab Drive outputs for either voice or image adapters idempotently with SHA-256 verification."""
    root_path = pathlib.Path(root).resolve()
    in_path = pathlib.Path(input_dir).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db.is_file():
        raise FileNotFoundError(f"pipeline.db not found: {pipe_db}")
    manifest_path = _find_manifest_path(in_path)
    mode = "manifest" if manifest_path is not None else "msgstore_fallback"
    manifest: dict[int, dict[str, Any]] = _load_manifest_file(manifest_path) if manifest_path is not None else {}
    w4b_dir = resolve_cfg_path(root_path, settings, "extracted_dir") / "w4b"
    s_con: sqlite3.Connection | None = None
    src_db = None
    if mode == "msgstore_fallback":
        src_db = w4b_dir / "decrypted" / "msgstore.db"
        if not src_db.is_file():
            raise FileNotFoundError(f"manifest.jsonl not found under {in_path} and msgstore.db not found: {src_db}")
    outputs_dir = in_path / "outputs" if (in_path / "outputs").is_dir() else in_path
    json_files = [p for p in sorted(outputs_dir.rglob("*.json")) if p.name not in _CONTROL_OUTPUT_FILES]
    json_stems = {p.stem for p in json_files}
    md_files = [p for p in sorted(outputs_dir.rglob("*.md")) if p.stem not in json_stems]
    imported = 0
    skipped = 0
    md_fallback_count = 0
    by_account_lane: dict[str, int] = {}
    errors: list[str] = []
    con = sqlite3.connect(str(pipe_db))
    try:
        con.execute("PRAGMA busy_timeout=15000;")
        if src_db is not None:
            s_con = sqlite3.connect(f"file:{src_db.as_posix()}?mode=ro", uri=True)
            s_con.execute("PRAGMA busy_timeout=15000;")
        fallback_index = _build_msgstore_fallback_index(s_con, con) if s_con is not None else None
        for jf in [*json_files, *md_files]:
            is_md = jf.suffix.lower() == ".md"
            try:
                if is_md:
                    parsed_md = _parse_md_output(jf)
                    if parsed_md is None:
                        continue
                    data = parsed_md
                else:
                    data = json.loads(jf.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    skipped += 1
                    continue
                msg_id = _safe_int(data.get("msg_id"))
                if msg_id <= 0:
                    stem = jf.stem
                    if "__msg_" in stem:
                        msg_id = _safe_int(stem.rsplit("__msg_", 1)[1].split(".", 1)[0])
                if mode == "manifest":
                    if msg_id not in manifest:
                        skipped += 1
                        continue
                    man = manifest[msg_id]
                else:
                    assert fallback_index is not None
                    file_stem = str(data.get("file_stem") or "").strip() or jf.stem
                    rel_hint = str(data.get("rel_path") or data.get("source_rel_path") or "").strip()
                    resolved = _resolve_from_index(fallback_index, msg_id=msg_id, rel_hint=rel_hint, file_stem=file_stem)
                    if resolved is None:
                        skipped += 1
                        continue
                    msg_id, chat_row_id, rel_norm, seq_num = resolved
                    audio_path = (w4b_dir / rel_norm) if rel_norm else None
                    man = {
                        "seq_num": seq_num,
                        "chat_row_id": chat_row_id,
                        "media_type": str(data.get("media_type") or "voice"),
                        "rel_path": rel_norm,
                        "sha256": _sha256(audio_path) if audio_path is not None and audio_path.is_file() else "",
                    }
                if str(data.get("status") or "").strip().lower() != "done":
                    skipped += 1
                    continue
                got_sha = str(data.get("sha256") or "").strip()
                exp_sha = str(man.get("sha256") or "").strip()
                if mode == "manifest" and exp_sha and not got_sha:
                    errors.append(f"sha256 missing msg_id={msg_id}")
                    continue
                if exp_sha and got_sha and got_sha.lower() != exp_sha.lower():
                    errors.append(f"sha256 mismatch msg_id={msg_id}")
                    continue
                account_lane = str(data.get("account_lane") or "").strip()
                provider = "drive_scheduled" if account_lane else "drive_colab"
                man_type = str(data.get("media_type") or man.get("media_type") or "voice").strip().lower()
                if man_type == "image":
                    raw_text = str(data.get("raw_text") or data.get("ocr_text") or data.get("caption") or "").strip()
                    sem = data.get("semantic_json")
                    sem_txt = json.dumps(sem, ensure_ascii=False) if isinstance(sem, dict) else str(sem or "").strip()
                    polished_text = str(data.get("polished_text") or sem_txt or data.get("caption") or raw_text).strip()
                    if not raw_text and not polished_text:
                        skipped += 1
                        continue
                else:
                    raw_text = str(data.get("raw_text") or data.get("raw") or "").strip()
                    polished_text = str(data.get("polished_text") or data.get("polished") or "").strip()
                    if not raw_text and not polished_text:
                        skipped += 1
                        continue
                    raw_fixed, pol_fixed = ensure_voice_glossary_applied(raw_text)
                    if not polished_text:
                        polished_text = pol_fixed
                    if not raw_text:
                        raw_text = raw_fixed
                con.execute(
                    """
                    INSERT INTO media_items (
                        msg_id, queue_seq_num, chat_row_id, media_type, rel_path, status,
                        raw_text, polished_text, provider, model, error_note, updated_at
                    ) VALUES (?, ?, ?, ?, ?, 'done', ?, ?, ?, ?, '', ?)
                    ON CONFLICT(msg_id) DO UPDATE SET
                        queue_seq_num = excluded.queue_seq_num,
                        chat_row_id = excluded.chat_row_id,
                        media_type = excluded.media_type,
                        rel_path = excluded.rel_path,
                        status = 'done',
                        raw_text = excluded.raw_text,
                        polished_text = excluded.polished_text,
                        provider = excluded.provider,
                        model = excluded.model,
                        error_note = '',
                        updated_at = excluded.updated_at
                    """,
                    (
                        msg_id,
                        int(man["seq_num"]),
                        int(man["chat_row_id"]),
                        str(man.get("media_type") or "voice"),
                        str(man.get("rel_path") or ""),
                        raw_text,
                        polished_text,
                        provider,
                        str(data.get("model") or "gemini_colab"),
                        now_iso(),
                    ),
                )
                imported += 1
                if is_md:
                    md_fallback_count += 1
                lane_key = account_lane or "unassigned"
                by_account_lane[lane_key] = by_account_lane.get(lane_key, 0) + 1
            except Exception as exc:
                errors.append(f"{jf.name}: {type(exc).__name__}: {str(exc)[:160]}")
        con.commit()
    finally:
        con.close()
        if s_con is not None:
            s_con.close()
    return {
        "ok": not errors,
        "input_dir": str(in_path),
        "imported_count": imported,
        "skipped_count": skipped,
        "errors": errors,
        "mode": mode,
        "md_fallback_count": md_fallback_count,
        "by_account_lane": by_account_lane,
    }


def export_voice_drive_bundle(
    root: str | pathlib.Path,
    *,
    out_dir: str | pathlib.Path | None = None,
    kind: str = "voice",
    limit: int = 0,
    batch_size: int = 500,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Backward-compatible wrapper preserving CLI and test callers for voice bundles."""
    return export_media_drive_bundle(root, out_dir=out_dir, kind=kind, limit=limit, batch_size=batch_size, dry_run=dry_run)


def import_voice_drive_outputs(root: str | pathlib.Path, *, input_dir: str | pathlib.Path) -> dict[str, Any]:
    """Backward-compatible wrapper preserving CLI and test callers for voice bundle imports."""
    return import_media_drive_outputs(root, input_dir=input_dir)
