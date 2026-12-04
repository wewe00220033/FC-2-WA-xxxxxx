# -*- coding: utf-8 -*-
"""Unit tests for the Python 3.15 <-> Python 3.12 Silero VAD bridge, SHA-256 verification, thresholds, and persistent daemon."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
VT_DIR = ROOT / "voice_transcriber"

_SPEC = importlib.util.spec_from_file_location("vad_gate_under_test", VT_DIR / "vad_gate.py")
assert _SPEC and _SPEC.loader
vad_gate = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(vad_gate)


class TestVadSubprocessBridge(unittest.TestCase):
    def tearDown(self) -> None:
        vad_gate.shutdown_vad_daemons()

    def test_missing_launcher_fails_open(self) -> None:
        res = vad_gate.check_voice_file_via_subprocess(
            ROOT / "nonexistent_voice_sample.opus",
            launcher=["definitely-missing-exe-xyz"],
            model_path=ROOT / "voice_transcriber" / "models" / "silero_vad.onnx",
            threshold=0.35,
            min_speech_ms=450.0,
            timeout_sec=10.0,
        )
        self.assertEqual(res.get("status"), "error")
        self.assertTrue(res.get("has_speech"))
        self.assertIn("subprocess", str(res.get("runtime", "")))

    def test_cli_main_nonexistent_audio_prints_parseable_json(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                str(VT_DIR / "vad_gate.py"),
                str(ROOT / "definitely_missing_audio_12345.opus"),
                "--model-path",
                str(ROOT / "voice_transcriber" / "models" / "silero_vad.onnx"),
                "--threshold",
                "0.35",
                "--min-speech-ms",
                "450.0",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0)
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        self.assertTrue(lines, f"Expected stdout JSON, got empty. stderr={proc.stderr!r}")
        payload = json.loads(lines[-1])
        self.assertIsInstance(payload, dict)
        self.assertNotEqual(payload.get("status"), "ok")
        self.assertTrue(payload.get("has_speech"))

    def test_evaluate_vad_probabilities_thresholds(self) -> None:
        # 15 frames * 32ms = 480ms >= 450ms at prob 0.8 >= 0.35 -> has_speech True
        speech_res = vad_gate.evaluate_vad_probabilities([0.8] * 15, threshold=0.35, min_speech_ms=450.0)
        self.assertEqual(speech_res["status"], "ok")
        self.assertTrue(speech_res["has_speech"])
        self.assertGreaterEqual(speech_res["speech_ms"], 450.0)

        # 10 frames * 32ms = 320ms < 450ms -> silence False
        short_res = vad_gate.evaluate_vad_probabilities([0.9] * 10, threshold=0.35, min_speech_ms=450.0)
        self.assertEqual(short_res["status"], "ok")
        self.assertFalse(short_res["has_speech"])

        # Long low-prob frames < 0.35 -> silence False
        quiet_res = vad_gate.evaluate_vad_probabilities([0.2] * 30, threshold=0.35, min_speech_ms=450.0)
        self.assertEqual(quiet_res["status"], "ok")
        self.assertFalse(quiet_res["has_speech"])

    def test_sha256_mismatch_fails_open(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            fake_model = tmp / "silero_vad.onnx"
            fake_model.write_bytes(b"corrupt_onnx_bytes")
            with self.assertRaises(ValueError) as ctx:
                vad_gate._get_onnx_session(fake_model)
            self.assertIn("onnx_sha256_mismatch", str(ctx.exception))

    def test_persistent_daemon_roundtrip_reuse(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            wav_p = pathlib.Path(td) / "silence.wav"
            with wave.open(str(wav_p), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00\x00" * 16000)

            res1 = vad_gate.check_voice_file_via_subprocess(
                ROOT / "missing_file_for_daemon_probe.opus",
                launcher=[sys.executable],
                threshold=0.35,
                min_speech_ms=450.0,
                timeout_sec=20.0,
                use_daemon=True,
            )
            res2 = vad_gate.check_voice_file_via_subprocess(
                wav_p,
                launcher=[sys.executable],
                model_path=ROOT / "definitely_missing_model.onnx",
                threshold=0.35,
                min_speech_ms=450.0,
                timeout_sec=20.0,
                use_daemon=True,
            )
            self.assertEqual(res1.get("runtime"), "subprocess_daemon")
            self.assertEqual(res2.get("runtime"), "subprocess_daemon")
            self.assertTrue(res1.get("has_speech"))
            self.assertTrue(res2.get("has_speech"))

    def test_daemon_handles_heavy_stderr_without_deadlock_and_recovers_from_bad_stdout(self) -> None:
        script_lines = (
            "import json, sys\n"
            "for line in sys.stdin:\n"
            "  req = json.loads(line)\n"
            "  if req.get('cmd') == 'quit': break\n"
            "  sys.stderr.write('WARN ' * 40000); sys.stderr.flush()\n"
            "  if 'corrupt' in req.get('audio', ''):\n"
            "    print('NOT_JSON_GARBAGE', flush=True)\n"
            "    print(json.dumps({'status': 'ok', 'has_speech': False, 'stale': True}), flush=True)\n"
            "    continue\n"
            "  print(json.dumps({'status': 'ok', 'has_speech': True, 'audio': req.get('audio')}), flush=True)\n"
        )
        client = vad_gate._VadDaemonClient([sys.executable, "-c", script_lines])
        # Override _start_locked cleanly for test harness without spawning vad_gate.py
        orig_start = client._start_locked

        def _custom_start() -> None:
            client._proc = subprocess.Popen(
                [sys.executable, "-X", "utf8", "-c", script_lines],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                bufsize=1,
            )

        client._start_locked = _custom_start  # type: ignore[method-assign]
        try:
            r1 = client.check({"audio": "a.opus"}, timeout_sec=5.0)
            self.assertTrue(r1["has_speech"])
            # Corrupt stdout closes daemon and retries cleanly instead of desyncing next call
            with self.assertRaises(Exception):
                client.check({"audio": "corrupt.opus"}, timeout_sec=5.0)
            r2 = client.check({"audio": "b.opus"}, timeout_sec=5.0)
            self.assertEqual(r2.get("audio"), "b.opus")
            self.assertTrue(r2["has_speech"])
        finally:
            client.close()
            _ = orig_start

    def test_sha256_custom_model_name_checked_and_not_poisoned(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            custom_m = pathlib.Path(td) / "silero_vad_custom.onnx"
            custom_m.write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                vad_gate._get_onnx_session(custom_m, verify_sha256=True)
            key = str(custom_m.resolve())
            self.assertNotIn(key, vad_gate._VERIFIED_SHAS)

    def test_persistent_daemon_reuses_live_onnx_across_two_real_waves(self) -> None:
        import math
        import struct

        launcher = vad_gate._resolve_launcher(["py", "-3.12"])
        model_p = ROOT / "voice_transcriber" / "models" / "silero_vad.onnx"
        if not launcher or not model_p.is_file():
            self.skipTest("py -3.12 or silero_vad.onnx not present")

        probe = subprocess.run(
            [*launcher, "-c", "import onnxruntime, numpy; print('ok')"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if probe.returncode != 0:
            self.skipTest("py -3.12 lacks onnxruntime/numpy")

        with tempfile.TemporaryDirectory() as td:
            wav1 = pathlib.Path(td) / "tone1.wav"
            wav2 = pathlib.Path(td) / "tone2.wav"
            frames = b"".join(
                struct.pack("<h", int(12000 * math.sin(2.0 * math.pi * 440.0 * i / 16000)))
                for i in range(16000)
            )
            for wp in (wav1, wav2):
                with wave.open(str(wp), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(16000)
                    wf.writeframes(frames)

            r1 = vad_gate.check_voice_file_via_subprocess(
                wav1, launcher=launcher, model_path=model_p, threshold=0.35, min_speech_ms=450.0, use_daemon=True
            )
            key = tuple(launcher)
            pid1 = vad_gate._DAEMONS[key]._proc.pid  # type: ignore[union-attr]
            r2 = vad_gate.check_voice_file_via_subprocess(
                wav2, launcher=launcher, model_path=model_p, threshold=0.35, min_speech_ms=450.0, use_daemon=True
            )
            pid2 = vad_gate._DAEMONS[key]._proc.pid  # type: ignore[union-attr]
            self.assertEqual(pid1, pid2)
            self.assertEqual(r1.get("status"), "ok")
            self.assertEqual(r2.get("status"), "ok")
            self.assertEqual(r1.get("runtime"), "subprocess_daemon")
            self.assertEqual(r2.get("runtime"), "subprocess_daemon")


if __name__ == "__main__":
    unittest.main()
