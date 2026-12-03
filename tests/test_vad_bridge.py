# -*- coding: utf-8 -*-
"""Unit tests for the Python 3.15 <-> Python 3.12 Silero VAD subprocess bridge."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
VT_DIR = ROOT / "voice_transcriber"

_SPEC = importlib.util.spec_from_file_location("vad_gate_under_test", VT_DIR / "vad_gate.py")
assert _SPEC and _SPEC.loader
vad_gate = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(vad_gate)


class TestVadSubprocessBridge(unittest.TestCase):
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
        self.assertEqual(res.get("runtime"), "subprocess")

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


if __name__ == "__main__":
    unittest.main()
