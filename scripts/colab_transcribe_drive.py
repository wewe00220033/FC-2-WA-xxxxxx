# -*- coding: utf-8 -*-
"""Colab helper for Drive voice bundles.

Reads a bundle exported by engines.drive_media_bundle, writes one JSON plus raw/polished TXT
per audio file under outputs/. API keys must come from Colab Secrets or environment variables.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import time
from typing import Any


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_keys() -> list[str]:
    raw = os.environ.get("GEMINI_API_KEYS") or os.environ.get("GEMINI_API_KEY") or ""
    keys = [k.strip() for k in raw.replace(";", ",").split(",") if k.strip()]
    if keys:
        return keys
    try:
        from google.colab import userdata  # type: ignore
        secret = userdata.get("GEMINI_API_KEYS") or userdata.get("GEMINI_API_KEY") or ""
        return [k.strip() for k in str(secret).replace(";", ",").split(",") if k.strip()]
    except Exception:
        return []


def _apply_glossary_local(text: str, bundle_dir: pathlib.Path, target: str) -> str:
    glossary_py = bundle_dir / "glossary.py"
    glossary_json = bundle_dir / "glossary.json"
    if not glossary_json.is_file():
        return text
    if glossary_py.is_file():
        sys.path.insert(0, str(bundle_dir))
        try:
            from glossary import Glossary  # type: ignore
            fixed, _ = Glossary(str(glossary_json)).apply(text, target=target, count_hits=False)
            return fixed
        except Exception:
            pass
    return text


def _atomic_write_text(target: pathlib.Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, target)


def _is_completed_output(out_json: pathlib.Path, *, expected_sha: str) -> bool:
    """Only skip an already-done output matching sha256; never skip corrupt, failed, or empty outputs."""
    if not out_json.is_file():
        return False
    try:
        doc = json.loads(out_json.read_text(encoding="utf-8"))
    except Exception:
        return False
    if str(doc.get("status") or "").strip().lower() != "done":
        return False
    if expected_sha and str(doc.get("sha256") or "").strip().lower() != expected_sha.lower():
        return False
    raw = str(doc.get("raw_text") or doc.get("ocr_text") or doc.get("caption") or "").strip()
    pol = str(doc.get("polished_text") or "").strip()
    return bool(raw or pol)


def _transcribe_with_gemini(audio_path: pathlib.Path, api_key: str) -> dict[str, Any]:
    try:
        import google.generativeai as genai  # type: ignore
        genai.configure(api_key=api_key)
        uploaded = genai.upload_file(str(audio_path))
        prompt = "فرّغ هذا الفويس باللهجة المصرية بدقة. اكتب النص فقط بدون مقدمات."
        model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        model = genai.GenerativeModel(model_name)
        resp = model.generate_content([prompt, uploaded])
        text = (getattr(resp, "text", "") or "").strip()
        if not text:
            return {"status": "failed_retryable", "error": "empty_response"}
        return {"status": "done", "raw_text": text, "model": model_name}
    except Exception as exc:
        return {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}


def _extract_image_with_gemini(image_path: pathlib.Path, api_key: str) -> dict[str, Any]:
    try:
        import google.generativeai as genai  # type: ignore
        genai.configure(api_key=api_key)
        uploaded = genai.upload_file(str(image_path))
        prompt = "اقرأ الصورة بدقة واستخرج أي نصوص وأرقام أو تفاصيل حساب/إيصال باللهجة المصرية ومصطلحات FC."
        model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        model = genai.GenerativeModel(model_name)
        resp = model.generate_content([prompt, uploaded])
        text = (getattr(resp, "text", "") or "").strip()
        if not text:
            return {"status": "failed_retryable", "error": "empty_response"}
        return {"status": "done", "raw_text": text, "caption": text, "model": model_name}
    except Exception as exc:
        return {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}


def run(bundle_dir: str | pathlib.Path, *, limit: int = 0, sleep_sec: float = 0.5) -> dict[str, Any]:
    root = pathlib.Path(bundle_dir).resolve()
    manifest_path = root / "manifest.jsonl"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"manifest.jsonl not found: {manifest_path}")
    keys = _load_keys()
    if not keys:
        raise RuntimeError("Missing GEMINI_API_KEYS/GEMINI_API_KEY in Colab Secrets or environment")
    out_dir = root / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    run_state_path = out_dir / "run_state.json"
    items = [json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    done = 0
    retryable_failed = 0
    quota_stopped = False
    last_msg_id = 0
    key_i = 0

    def _save_run_state() -> None:
        _atomic_write_text(
            run_state_path,
            json.dumps(
                {
                    "processed": done,
                    "failed_retryable": retryable_failed,
                    "quota_stopped": quota_stopped,
                    "last_msg_id": last_msg_id,
                    "total_manifest": len(items),
                },
                ensure_ascii=False,
                indent=2,
            ),
        )

    for item in items:
        if limit and done >= int(limit):
            break
        media_path = root / item["bundle_rel_path"]
        stem = pathlib.Path(item["bundle_rel_path"]).stem
        out_json = out_dir / f"{stem}.json"
        last_msg_id = int(item.get("msg_id") or 0)
        if _is_completed_output(out_json, expected_sha=str(item.get("sha256") or "")):
            continue
        actual_sha = _sha256(media_path)
        if item.get("sha256") and actual_sha.lower() != str(item["sha256"]).lower():
            _atomic_write_text(
                out_json,
                json.dumps({"msg_id": item["msg_id"], "status": "failed_terminal", "error": "sha256_mismatch", "sha256": actual_sha}, ensure_ascii=False, indent=2),
            )
            _save_run_state()
            continue
        media_kind = str(item.get("media_adapter") or item.get("media_type") or "audio").strip().lower()
        adapter_fn = _extract_image_with_gemini if media_kind == "image" else _transcribe_with_gemini
        result = None
        attempts = 0
        while attempts < len(keys):
            key = keys[key_i % len(keys)]
            key_i += 1
            attempts += 1
            result = adapter_fn(media_path, key)
            err = str((result or {}).get("error") or "")
            if (result or {}).get("status") == "done":
                break
            if any(tok in err.lower() for tok in ("quota", "429", "resource_exhausted")):
                continue
            break
        if not result or result.get("status") != "done":
            err = str((result or {}).get("error") or "unknown_error")
            if any(tok in err.lower() for tok in ("quota", "429", "resource_exhausted")):
                quota_stopped = True
                _save_run_state()
                break
            retryable_failed += 1
            _atomic_write_text(
                out_json,
                json.dumps({"msg_id": item["msg_id"], "status": "failed_retryable", "error": err, "sha256": actual_sha}, ensure_ascii=False, indent=2),
            )
            _save_run_state()
            continue
        raw_text = str(result.get("raw_text") or result.get("caption") or "")
        raw_fixed = _apply_glossary_local(raw_text, root, "raw")
        polished = _apply_glossary_local(raw_text, root, "polished")
        payload = {
            "msg_id": item["msg_id"],
            "media_type": str(item.get("media_type") or "voice"),
            "raw_text": raw_fixed,
            "polished_text": polished,
            "sha256": actual_sha,
            "model": result.get("model", "gemini"),
            "status": "done",
        }
        _atomic_write_text(out_json, json.dumps(payload, ensure_ascii=False, indent=2))
        _atomic_write_text(out_dir / f"{stem}.raw.txt", raw_fixed)
        _atomic_write_text(out_dir / f"{stem}.polished.txt", polished)
        done += 1
        _save_run_state()
        time.sleep(max(0.0, sleep_sec))
    _save_run_state()
    return {"ok": not quota_stopped, "processed": done, "failed_retryable": retryable_failed, "quota_stopped": quota_stopped, "outputs_dir": str(out_dir)}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Transcribe an exported WhatsApp voice Drive bundle in Colab")
    ap.add_argument("bundle_dir", nargs="?", default=".")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sleep-sec", type=float, default=0.5)
    ns = ap.parse_args()
    print(json.dumps(run(ns.bundle_dir, limit=ns.limit, sleep_sec=ns.sleep_sec), ensure_ascii=False, indent=2))
