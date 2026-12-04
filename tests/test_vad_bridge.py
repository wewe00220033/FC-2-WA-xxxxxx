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


if __name__ == "__main__":
    unittest.main()
