# -*- coding: utf-8 -*-
"""Zero-PyTorch Local Silero VAD Gate (onnxruntime + numpy + in-memory ffmpeg).

Verified against snakers4/silero-vad ONNX graph contracts (zero torch, zero whisper):
  - `silero_vad.onnx` (streaming v5/v6 opset 16):
      Inputs : `input` float32 (1, 576) [64 context + 512 frame @ 16kHz],
               `state` float32 (2, 1, 128),
               `sr` int64 0-D scalar np.array(16000, dtype=np.int64)
      Outputs: `output` float32 (1, 1), `stateN` float32 (2, 1, 128)
  - Optional batched `silero_vad_16k_sequence.onnx`:
      Inputs : `input` (N, 576), `h` (1, 1, 128), `c` (1, 1, 128)
      Outputs: `speech_probs`, `hn`, `cn`

Decision contract:
  - Reject as silence/noise ONLY when `speech_ms < min_speech_ms (450)` OR `max_prob < min_max_prob (0.35)`.
  - Always `fail_open` (`status='fail_open', has_speech=True`) if `numpy` / `onnxruntime` / `ffmpeg` / model
    is unavailable or decode fails so transcription is never blocked.
"""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import threading
import wave
from typing import Any

SAMPLE_RATE = 16000
FRAME_SAMPLES = 512
CONTEXT_SAMPLES = 64
FRAME_MS = 32.0
EXPECTED_ONNX_SHA256 = "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31"

DEFAULT_MIN_SPEECH_MS = 450.0
DEFAULT_SPEECH_THRESHOLD = 0.35

_CACHE_LOCK = threading.RLock()
_SESSIONS: dict[str, tuple[Any, str]] = {}


def resolve_ffmpeg_exe(explicit: str | None = None) -> str | None:
    """Locate system ffmpeg binary or fallback to pip imageio_ffmpeg."""
    if explicit:
        p = pathlib.Path(explicit)
        return str(p) if p.is_file() else shutil.which(explicit)
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    try:
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and pathlib.Path(exe).is_file():
            return str(exe)
    except Exception:
        pass
    return None


def decode_audio_16k_mono(
    audio_path: str | pathlib.Path,
    *,
    ffmpeg_exe: str | None = None,
    timeout_sec: float = 30.0,
) -> tuple[Any, str]:
    """Decode .opus/.ogg/.wav/.mp3 to normalized float32 16kHz mono PCM array in memory."""
    import numpy as np  # lazy import so callers without numpy still fail-open cleanly

    p = pathlib.Path(audio_path)
    if not p.is_file():
        return None, "missing_on_disk"
    if p.stat().st_size == 0:
        return np.zeros(0, dtype=np.float32), "empty_zero_bytes"

    if p.suffix.lower() == ".wav":
        try:
            with wave.open(str(p), "rb") as wf:
                if wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == SAMPLE_RATE:
                    raw = wf.readframes(wf.getnframes())
                    arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
                    return np.ascontiguousarray(arr, dtype=np.float32), "ok_native_wav"
        except Exception:
            pass

    ff = resolve_ffmpeg_exe(ffmpeg_exe)
    if not ff:
        return None, "ffmpeg_unavailable"

    cmd = [
        ff, "-nostdin", "-hide_banner", "-loglevel", "error",
        "-i", str(p), "-vn", "-sn", "-dn",
        "-ac", "1", "-ar", str(SAMPLE_RATE),
        "-f", "f32le", "-acodec", "pcm_f32le", "pipe:1",
    ]
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout_sec, check=False)
    except subprocess.TimeoutExpired:
        return None, "ffmpeg_timeout"
    except OSError as exc:
        return None, f"ffmpeg_os_error:{type(exc).__name__}"

    if proc.returncode != 0:
        return None, f"ffmpeg_failed:{proc.stderr.decode('utf-8', errors='replace').strip()[:120]}"

    raw = proc.stdout
    usable = len(raw) - (len(raw) % 4)
    if usable <= 0:
        return np.zeros(0, dtype=np.float32), "decoded_empty_pcm"
    samples = np.frombuffer(raw[:usable], dtype="<f4").copy()
    samples = np.nan_to_num(samples, nan=0.0, posinf=1.0, neginf=-1.0)
    np.clip(samples, -1.0, 1.0, out=samples)
    return samples, "ok_ffmpeg"


def _detect_session_mode(sess: Any) -> str:
    in_names = {i.name for i in sess.get_inputs()}
    if {"input", "state", "sr"} <= in_names:
        return "streaming"
    if {"input", "h", "c"} <= in_names:
        return "sequence"
    raise ValueError(f"Unsupported Silero ONNX inputs: {sorted(in_names)}")


def _get_onnx_session(model_path: pathlib.Path) -> tuple[Any, str]:
    key = str(model_path.resolve())
    with _CACHE_LOCK:
        if key in _SESSIONS:
            return _SESSIONS[key]
        import onnxruntime as ort  # type: ignore

        opts = ort.SessionOptions()
        opts.inter_op_num_threads = 1
        opts.intra_op_num_threads = 1
        providers = ["CPUExecutionProvider"] if "CPUExecutionProvider" in ort.get_available_providers() else None
        sess = ort.InferenceSession(key, sess_options=opts, providers=providers)
        mode = _detect_session_mode(sess)
        _SESSIONS[key] = (sess, mode)
        return sess, mode


def run_vad_on_samples(
    samples_1d: Any,
    *,
    session: Any | None = None,
    model_path: str | pathlib.Path | None = None,
    threshold: float = DEFAULT_SPEECH_THRESHOLD,
    min_speech_ms: float = DEFAULT_MIN_SPEECH_MS,
) -> dict[str, Any]:
    """Run Silero ONNX inference on float32 16kHz mono samples (supports injected mock Session for unit tests)."""
    import numpy as np

    samples = np.ascontiguousarray(samples_1d, dtype=np.float32).reshape(-1)
    duration_ms = round((samples.size / SAMPLE_RATE) * 1000.0, 2)
    if samples.size == 0:
        return {
            "status": "ok",
            "has_speech": False,
            "speech_ms": 0.0,
            "max_prob": 0.0,
            "n_chunks": 0,
            "duration_ms": 0.0,
            "reason": "empty_audio_samples",
        }

    if session is not None:
        sess, mode = session, _detect_session_mode(session)
    else:
        mp = pathlib.Path(model_path) if model_path else (pathlib.Path(__file__).resolve().parent / "models" / "silero_vad.onnx")
        if not mp.is_file():
            return {"status": "fail_open", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "n_chunks": 0, "duration_ms": duration_ms, "reason": "model_missing"}
        sess, mode = _get_onnx_session(mp)

    n_chunks = int(np.ceil(samples.size / FRAME_SAMPLES))
    padded = np.zeros(n_chunks * FRAME_SAMPLES, dtype=np.float32)
    padded[: samples.size] = samples
    probs: list[float] = []

    if mode == "streaming":
        state = np.zeros((2, 1, 128), dtype=np.float32)
        context = np.zeros((1, CONTEXT_SAMPLES), dtype=np.float32)
        sr_arr = np.array(SAMPLE_RATE, dtype=np.int64)
        out_names = [o.name for o in sess.get_outputs()][:2] or None
        for idx in range(n_chunks):
            chunk = padded[idx * FRAME_SAMPLES : (idx + 1) * FRAME_SAMPLES].reshape(1, FRAME_SAMPLES)
            x = np.concatenate([context, chunk], axis=1)  # shape (1, 576)
            outs = sess.run(out_names, {"input": x, "state": state, "sr": sr_arr})
            probs.append(float(np.asarray(outs[0]).reshape(-1)[0]))
            state = np.asarray(outs[1], dtype=np.float32)
            context = x[:, -CONTEXT_SAMPLES:].copy()
    else:
        # Sequence batched model: build (n_chunks, 576) with 64-sample rolling context
        windows = []
        prev_ctx = np.zeros(CONTEXT_SAMPLES, dtype=np.float32)
        for idx in range(n_chunks):
            chunk = padded[idx * FRAME_SAMPLES : (idx + 1) * FRAME_SAMPLES]
            win = np.concatenate([prev_ctx, chunk])
            windows.append(win)
            prev_ctx = win[-CONTEXT_SAMPLES:]
        batch = np.stack(windows, axis=0).astype(np.float32)
        h0 = np.zeros((1, 1, 128), dtype=np.float32)
        c0 = np.zeros((1, 1, 128), dtype=np.float32)
        outs = sess.run(None, {"input": batch, "h": h0, "c": c0})
        probs = [float(p) for p in np.asarray(outs[0]).reshape(-1)]

    return evaluate_vad_probabilities(probs, threshold=threshold, min_speech_ms=min_speech_ms, duration_ms=duration_ms)


def evaluate_vad_probabilities(
    probs: list[float],
    *,
    threshold: float = DEFAULT_SPEECH_THRESHOLD,
    min_speech_ms: float = DEFAULT_MIN_SPEECH_MS,
    duration_ms: float = 0.0,
) -> dict[str, Any]:
    """Pure threshold evaluation so decision rules are deterministically unit-testable without deps."""
    speech_chunks = sum(1 for p in probs if float(p) >= float(threshold))
    speech_ms = round(speech_chunks * FRAME_MS, 2)
    max_prob = round(max((float(p) for p in probs), default=0.0), 4)
    has_speech = bool(speech_ms >= float(min_speech_ms) and max_prob >= float(threshold))
    reason = "speech_detected" if has_speech else f"no_speech(speech_ms={speech_ms}<{min_speech_ms} or max_prob={max_prob}<{threshold})"
    return {
        "status": "ok",
        "has_speech": has_speech,
        "speech_ms": speech_ms,
        "max_prob": max_prob,
        "n_chunks": len(probs),
        "duration_ms": duration_ms or round(len(probs) * FRAME_MS, 2),
        "reason": reason,
    }


def check_voice_file(
    audio_path: str | pathlib.Path,
    *,
    model_path: str | pathlib.Path | None = None,
    ffmpeg_exe: str | None = None,
    threshold: float = DEFAULT_SPEECH_THRESHOLD,
    min_speech_ms: float = DEFAULT_MIN_SPEECH_MS,
) -> dict[str, Any]:
    """
    Safe Pre-API VAD gate entry point:
      - Returns status='ok', has_speech=False ONLY when audio decodes and VAD confirms silence/noise.
      - Always fails open (status='fail_open', has_speech=True) when runtime libs/ffmpeg/model are absent.
    """
    p = pathlib.Path(audio_path)
    if not p.is_file():
        return {"status": "fail_open", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": "file_not_found"}

    try:
        samples, dec_status = decode_audio_16k_mono(p, ffmpeg_exe=ffmpeg_exe)
    except Exception as exc:
        return {"status": "fail_open", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": f"decode_fail_open:{type(exc).__name__}"}

    if samples is None:
        return {"status": "fail_open", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": dec_status}

    try:
        res = run_vad_on_samples(samples, model_path=model_path, threshold=threshold, min_speech_ms=min_speech_ms)
        res["decode_status"] = dec_status
        return res
    except Exception as exc:
        return {"status": "fail_open", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": f"vad_fail_open:{type(exc).__name__}"}


def check_voice_file_via_subprocess(
    audio_path: str | pathlib.Path,
    *,
    launcher: list[str],
    model_path: str | pathlib.Path | None = None,
    threshold: float = DEFAULT_SPEECH_THRESHOLD,
    min_speech_ms: float = DEFAULT_MIN_SPEECH_MS,
    timeout_sec: float = 60.0,
) -> dict[str, Any]:
    """Run Silero VAD check in an isolated Python subprocess (fail-open on any runtime error)."""
    if not launcher:
        return {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": "empty_launcher", "runtime": "subprocess"}

    cmd: list[str] = [
        *[str(x) for x in launcher],
        "-X",
        "utf8",
        str(pathlib.Path(__file__).resolve()),
        str(audio_path),
        "--threshold",
        str(float(threshold)),
        "--min-speech-ms",
        str(float(min_speech_ms)),
    ]
    if model_path is not None and str(model_path).strip():
        cmd.extend(["--model-path", str(model_path)])

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=float(timeout_sec),
        )
    except subprocess.TimeoutExpired:
        return {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": "subprocess_timeout", "runtime": "subprocess"}
    except Exception as exc:
        return {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": f"subprocess_launch_err:{type(exc).__name__}", "runtime": "subprocess"}

    if proc.returncode != 0:
        return {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": f"subprocess_exit_{proc.returncode}", "runtime": "subprocess"}

    lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
    if not lines:
        return {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": "subprocess_empty_stdout", "runtime": "subprocess"}

    try:
        parsed = json.loads(lines[-1])
    except Exception as exc:
        return {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": f"subprocess_bad_json:{type(exc).__name__}", "runtime": "subprocess"}

    if not isinstance(parsed, dict):
        return {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": "subprocess_non_dict", "runtime": "subprocess"}

    parsed.setdefault("has_speech", True)
    parsed["runtime"] = "subprocess"
    return parsed


def _json_default(val: Any) -> Any:
    if hasattr(val, "__float__"):
        return float(val)
    return str(val)


def _cli_main() -> int:
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Run Silero VAD gate on a single audio file.")
    parser.add_argument("audio", help="Path to audio file (.opus/.ogg/.wav/.mp3)")
    parser.add_argument("--model-path", default=None, help="Optional path to silero_vad.onnx")
    parser.add_argument("--threshold", type=float, default=DEFAULT_SPEECH_THRESHOLD)
    parser.add_argument("--min-speech-ms", type=float, default=DEFAULT_MIN_SPEECH_MS)
    args = parser.parse_args()

    try:
        res = check_voice_file(
            args.audio,
            model_path=args.model_path,
            threshold=args.threshold,
            min_speech_ms=args.min_speech_ms,
        )
    except Exception as exc:
        res = {"status": "error", "has_speech": True, "speech_ms": 0.0, "max_prob": 0.0, "reason": f"cli_error:{type(exc).__name__}"}
    print(json.dumps(res, ensure_ascii=False, default=_json_default))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main())
