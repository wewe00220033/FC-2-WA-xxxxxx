# -*- coding: utf-8 -*-
"""Clean bridge connecting WhatsApp_Bridge_Concept sequential queue with localized voice_transcriber."""

from __future__ import annotations

import importlib.util
import os
import pathlib
import sys
from typing import Any

VT_DIR = pathlib.Path(__file__).resolve().parent


def _ensure_vt_env(vt_dir: pathlib.Path = VT_DIR) -> None:
    """Guarantee voice_transcriber/config.py is loaded while keeping project root packages shadowed-safe."""
    os.environ.setdefault("MODELS_ORDER", "gemini-3.5-transcribe,gemini-3.6-flash")
    vt_resolved = vt_dir.resolve()
    proj_resolved = vt_resolved.parent.resolve()
    vt_str = str(vt_resolved)
    proj_str = str(proj_resolved)
    if vt_str in sys.path:
        sys.path.remove(vt_str)
    if proj_str in sys.path:
        sys.path.remove(proj_str)
    sys.path.insert(0, vt_str)
    sys.path.insert(0, proj_str)

    cfg_path = vt_resolved / "config.py"
    cfg_mod = sys.modules.get("config")
    mod_file = getattr(cfg_mod, "__file__", None) if cfg_mod is not None else None
    needs_reload = cfg_mod is None or not hasattr(cfg_mod, "Config") or not mod_file
    if not needs_reload and mod_file:
        needs_reload = pathlib.Path(mod_file).resolve() != cfg_path.resolve()
    if cfg_path.is_file() and needs_reload:
        spec = importlib.util.spec_from_file_location("config", str(cfg_path))
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            sys.modules["config"] = mod
            spec.loader.exec_module(mod)


def ensure_voice_glossary_applied(raw_text: str) -> tuple[str, str]:
    """Return (raw_fixed, polished_fixed) using the localized Glossary without mutating hit stats unless live."""
    _ensure_vt_env(VT_DIR)
    g_file = VT_DIR / "glossary.json"
    if not g_file.is_file():
        return raw_text, raw_text
    from glossary import Glossary  # type: ignore

    gl = Glossary(str(g_file))
    raw_out, _ = gl.apply(raw_text, target="raw", count_hits=False)
    pol_out, _ = gl.apply(raw_text, target="polished", count_hits=False)
    return raw_out, pol_out


def get_voice_quota_status() -> dict[str, Any]:
    """Inspect configured Gemini keys locally without printing any secret characters."""
    _ensure_vt_env(VT_DIR)
    from config import Config  # type: ignore

    vt_str = str(VT_DIR)

    has_keys_json = os.path.isfile(Config.KEYS_JSON_FILE)
    has_keys_txt = os.path.isfile(Config.KEYS_TXT_FILE)
    return {
        "voice_transcriber_dir": vt_str,
        "glossary_exists": os.path.isfile(Config.GLOSSARY_FILE),
        "keys_json_present": has_keys_json,
        "keys_txt_present": has_keys_txt,
        "models_configured": list(Config.MODELS),
        "ready_for_api_calls": has_keys_json or has_keys_txt,
    }


def process_voice_item_guarded(
    audio_path: pathlib.Path,
    *,
    allow_api_calls: bool = False,
) -> dict[str, Any]:
    """
    Transcribe one .opus file via local voice_transcriber when allow_api_calls=True.
    In pre-flight/dry-run mode (allow_api_calls=False), verifies local audio availability only.
    """
    if not audio_path.is_file():
        return {"status": "missing_on_disk", "raw": "", "polished": "", "error": "audio_file_not_found"}

    if not allow_api_calls:
        return {
            "status": "deferred_dry_run",
            "bytes": audio_path.stat().st_size,
            "raw": "",
            "polished": "",
            "error": "",
        }

    _ensure_vt_env(VT_DIR)
    # Optional Zero-PyTorch Pre-API Silero VAD check: fail-open unless decoded audio strictly confirms no speech
    try:
        import json as _json
        import vad_gate  # type: ignore

        _settings_path = VT_DIR.parent / "config" / "settings.json"
        _settings = _json.loads(_settings_path.read_text(encoding="utf-8")) if _settings_path.is_file() else {}
        vad_cfg = (_settings.get("voice_vad_gate") if isinstance(_settings, dict) else None) or {}
        if bool(vad_cfg.get("enabled", True)):
            raw_model_path = vad_cfg.get("model_path")
            model_path = (
                (VT_DIR.parent / str(raw_model_path)).resolve()
                if raw_model_path
                else None
            )
            threshold = float(vad_cfg.get("threshold", 0.35))
            min_speech_ms = float(vad_cfg.get("min_speech_ms", 450.0))
            runtime = str(vad_cfg.get("runtime", "auto")).strip().lower()
            has_ort = (
                importlib.util.find_spec("onnxruntime") is not None
                and importlib.util.find_spec("numpy") is not None
            )
            if runtime == "inprocess" or (runtime == "auto" and has_ort):
                vad_res = vad_gate.check_voice_file(
                    audio_path,
                    model_path=model_path,
                    threshold=threshold,
                    min_speech_ms=min_speech_ms,
                )
            else:
                launcher = [str(part) for part in (vad_cfg.get("subprocess_launcher") or ["py", "-3.12"])]
                timeout_sec = float(vad_cfg.get("subprocess_timeout_sec", 60))
                vad_res = vad_gate.check_voice_file_via_subprocess(
                    audio_path,
                    launcher=launcher,
                    model_path=model_path,
                    threshold=threshold,
                    min_speech_ms=min_speech_ms,
                    timeout_sec=timeout_sec,
                )
            if vad_res.get("status") == "ok" and not vad_res.get("has_speech", True):
                return {
                    "status": "untranscribable_empty",
                    "raw": "",
                    "polished": "[فويس صامت / ضوضاء بدون كلام بشري (Silero VAD)]",
                    "provider": "silero_vad",
                    "model": "silero_vad_onnx",
                    "key_label": "",
                    "error": str(vad_res.get("reason") or "vad_no_speech"),
                }
    except Exception:
        pass

    import key_manager as km_mod  # type: ignore
    import settings as vt_settings  # type: ignore
    from transcriber import DeferredError, transcribe_audio_file  # type: ignore

    if vt_settings.effective_role() == "general":
        try:
            import prompts as vt_prompts  # type: ignore
            if "fc_business" in vt_prompts.all_roles():
                vt_settings.set_value("role", "fc_business")
        except Exception:
            pass

    km_instance = getattr(km_mod, "key_manager", None)
    if km_instance is None:
        km_instance = km_mod.KeyManager()
    keys_list = km_instance.data.get("keys", [])
    if not keys_list:
        return {"status": "paused_quota", "raw": "", "polished": "", "error": "no_gemini_keys_loaded"}

    try:
        res = transcribe_audio_file(str(audio_path))
        raw_txt = res[0] if isinstance(res, tuple) else str(res)
        model_used = res[1] if isinstance(res, tuple) and len(res) > 1 else ""
        key_label = res[2] if isinstance(res, tuple) and len(res) > 2 else ""
        raw_fixed, pol_fixed = ensure_voice_glossary_applied(raw_txt)
        return {
            "status": "done",
            "raw": raw_fixed,
            "polished": pol_fixed,
            "model": model_used,
            "key_label": key_label,
            "error": "",
        }
    except DeferredError as exc:
        if audio_path.stat().st_size < 3500:
            return {
                "status": "untranscribable_empty",
                "raw": "",
                "polished": "[فويس قصير جداً/صامت غير قابل للتفريغ]",
                "model": "",
                "key_label": "",
                "error": str(exc),
            }
        return {"status": "paused_quota", "raw": "", "polished": "", "error": str(exc)}
    except Exception as exc:
        err_s = str(exc)
        if ("رد بدون نص" in err_s or "فارغ" in err_s or "رفض المحتوى" in err_s) and audio_path.stat().st_size < 6500:
            return {
                "status": "untranscribable_empty",
                "raw": "",
                "polished": "[فويس قصير/صامت بدون كلام مفهوم]",
                "model": "",
                "key_label": "",
                "error": err_s,
            }
        return {"status": "failed", "raw": "", "polished": "", "error": f"{type(exc).__name__}: {err_s}"}
