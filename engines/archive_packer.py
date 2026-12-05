# -*- coding: utf-8 -*-
"""
Compact GitHub Sharding & Cloud-Vision Offload Manifest:
Exports organized conversations in chunked `.jsonl.zst` (or `.jsonl.gz` fallback) under GitHub <20MB limit,
and separates heavy images into a cloud offload manifest (voice remains local, images run on cloud/GitHub).
"""

from __future__ import annotations

import gzip
import json
import pathlib
import sqlite3
from typing import Any

from engines.store import atomic_write_json, load_settings, now_iso, resolve_cfg_path
from guards.public_repo_sanitizer import sanitize_public_text

_SHARD_SECRET_SCRUB_RULES = frozenset({"citation_tag", "national_id", "token"})

try:
    import zstandard as _zstd  # type: ignore[import-not-found]
except Exception:
    _zstd = None


def _open_compressed_writer(dst_path: pathlib.Path) -> tuple[Any, str]:
    if _zstd is not None:
        cctx = _zstd.ZstdCompressor(level=5)
        fh = open(dst_path, "wb")
        return cctx.stream_writer(fh), "zstd", fh  # type: ignore[return-value]
    fh = gzip.open(dst_path, "wb", compresslevel=6)
    return fh, "gzip", fh  # type: ignore[return-value]


def pack_chats_for_github(
    root: str | pathlib.Path,
    *,
    max_shard_mb: float = 20.0,
    include_empty: bool = False,
) -> dict[str, Any]:
    """
    Pack all completed organized/compacted conversations from pipeline.db (read-only) into bounded
    `<20MB` shards (`archive/shards/chats_part_XXXX.jsonl.zst` or `.jsonl.gz`) safe for GitHub push limits.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    shards_dir = (
        resolve_cfg_path(root_path, settings, "shards_dir")
        if "shards_dir" in settings.get("paths", {})
        else (root_path / "archive" / "shards")
    )
    shards_dir.mkdir(parents=True, exist_ok=True)
    if not pipe_db.is_file():
        return {"ok": False, "reason": "pipeline_db_missing", "shards": []}

    ext_suffix = ".jsonl.zst" if _zstd is not None else ".jsonl.gz"
    codec = "zstd" if _zstd is not None else "gzip"
    cap_bytes = max(256 * 1024, int(float(max_shard_mb) * 1024 * 1024))

    con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    shards_info: list[dict[str, Any]] = []
    total_rows = 0
    total_uncompressed = 0

    try:
        where_extra = "" if include_empty else "WHERE m.raw_count > 0"
        cur = con.execute(
            f"""
            SELECT m.seq_num, m.chat_row_id, m.canonical_jid, m.primary_topic, m.raw_count,
                   m.compacted_count, m.summary_text, m.ai_organized_json, m.updated_at
            FROM chat_memories m
            {where_extra}
            ORDER BY m.seq_num ASC
            """
        )

        part_idx = 1
        cur_rows = 0
        cur_raw_bytes = 0
        cur_path = shards_dir / f"chats_part_{part_idx:04d}{ext_suffix}"

        def _open_new(fp: pathlib.Path) -> tuple[Any, Any]:
            if _zstd is not None:
                raw_fh = open(fp, "wb")
                cctx = _zstd.ZstdCompressor(level=5)
                return cctx.stream_writer(raw_fh), raw_fh
            gz = gzip.open(fp, "wb", compresslevel=6)
            return gz, gz

        writer, raw_fh = _open_new(cur_path)
        try:
            for r in cur:
                clean_sum, _ = sanitize_public_text(str(r["summary_text"] or ""), rules=_SHARD_SECRET_SCRUB_RULES)
                ai_raw = str(r["ai_organized_json"] or "")
                ai_clean, _ = sanitize_public_text(ai_raw, rules=_SHARD_SECRET_SCRUB_RULES) if ai_raw else ("", [])
                rec = {
                    "seq_num": int(r["seq_num"]),
                    "chat_row_id": int(r["chat_row_id"]),
                    "canonical_jid": str(r["canonical_jid"]),
                    "primary_topic": str(r["primary_topic"]),
                    "raw_count": int(r["raw_count"]),
                    "compacted_count": int(r["compacted_count"]),
                    "summary_text": clean_sum,
                    "ai_organized_json": ai_clean,
                    "updated_at": str(r["updated_at"]),
                }
                line_b = (json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
                writer.write(line_b)
                total_rows += 1
                cur_rows += 1
                cur_raw_bytes += len(line_b)
                total_uncompressed += len(line_b)

                # Estimate compressed size check safely without closing on every line
                if cur_raw_bytes >= cap_bytes * 2 or (cur_path.is_file() and cur_path.stat().st_size >= int(cap_bytes * 0.85)):
                    writer.flush()
                    if writer is not raw_fh:
                        writer.close()
                    raw_fh.close()
                    shards_info.append(
                        {
                            "file": cur_path.relative_to(root_path).as_posix(),
                            "rows": cur_rows,
                            "compressed_bytes": cur_path.stat().st_size,
                        }
                    )
                    part_idx += 1
                    cur_rows = 0
                    cur_raw_bytes = 0
                    cur_path = shards_dir / f"chats_part_{part_idx:04d}{ext_suffix}"
                    writer, raw_fh = _open_new(cur_path)
        finally:
            try:
                writer.flush()
            except Exception:
                pass
            if writer is not raw_fh:
                try:
                    writer.close()
                except Exception:
                    pass
            try:
                raw_fh.close()
            except Exception:
                pass

        if cur_rows > 0 and cur_path.is_file():
            shards_info.append(
                {
                    "file": cur_path.relative_to(root_path).as_posix(),
                    "rows": cur_rows,
                    "compressed_bytes": cur_path.stat().st_size,
                }
            )
        elif cur_rows == 0 and cur_path.is_file():
            cur_path.unlink(missing_ok=True)
    finally:
        con.close()

    total_comp = sum(s["compressed_bytes"] for s in shards_info)
    manifest = {
        "schema_version": "1.0",
        "generated_at": now_iso(),
        "codec": codec,
        "max_shard_mb": max_shard_mb,
        "total_rows": total_rows,
        "total_uncompressed_bytes": total_uncompressed,
        "total_compressed_bytes": total_comp,
        "compression_ratio": round(total_uncompressed / max(1, total_comp), 2),
        "shards": shards_info,
    }
    atomic_write_json(shards_dir / "shards_manifest.json", manifest)
    return {"ok": True, **manifest}


def build_cloud_vision_offload_plan(root: str | pathlib.Path, *, repo_bucket_mb: float = 900.0) -> dict[str, Any]:
    """
    Build a read-only offload plan separating heavy images from local mobile bandwidth:
    voices stay local via Gemini; pending images are partitioned into repo/host batches.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    ext_media = resolve_cfg_path(root_path, settings, "extracted_dir") / "w4b" / "Media"
    shards_dir = (
        resolve_cfg_path(root_path, settings, "shards_dir")
        if "shards_dir" in settings.get("paths", {})
        else (root_path / "archive" / "shards")
    )

    total_imgs = 0
    total_bytes = 0
    if ext_media.is_dir():
        for p in ext_media.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                total_imgs += 1
                total_bytes += p.stat().st_size

    bucket_b = max(50 * 1024 * 1024, int(float(repo_bucket_mb) * 1024 * 1024))
    est_repos = max(1, (total_bytes + bucket_b - 1) // bucket_b) if total_bytes else 0
    plan = {
        "schema_version": "1.0",
        "generated_at": now_iso(),
        "voice_execution": "local_gemini_plus_silero_vad",
        "image_execution": "cloud_repo_sharded_offload",
        "total_images_on_disk": total_imgs,
        "total_images_mb": round(total_bytes / (1024.0 * 1024.0), 2),
        "bucket_cap_mb": repo_bucket_mb,
        "estimated_github_buckets": est_repos,
    }
    atomic_write_json(shards_dir / "cloud_vision_offload_plan.json", plan)
    return {"ok": True, **plan}
