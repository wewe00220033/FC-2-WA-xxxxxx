# -*- coding: utf-8 -*-
"""Tests for DEC-013 dynamic tools audit engine, guard, and idempotent Markdown sync."""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

from engines.tools_audit import run_tools_audit  # noqa: E402
from guards.tools_audit_guard import validate_tools_audit  # noqa: E402


class TestToolsAudit(unittest.TestCase):
    def _make_sandbox(self, tmp: pathlib.Path, *, tool_overrides: dict[str, dict] | None = None) -> None:
        (tmp / "config").mkdir(parents=True, exist_ok=True)
        (tmp / "state").mkdir(parents=True, exist_ok=True)
        now_s = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
        settings = {
            "tools_audit": {
                "enabled": True,
                "catalog_file": "state/tools_catalog.json",
                "audit_md": "TOOLS_AUDIT_AND_TARGETS.md",
                "max_review_age_days": 30,
                "required_fields": [
                    "tool_id",
                    "name",
                    "status",
                    "taken",
                    "not_taken_yet",
                    "similar_tools",
                    "evidence_links",
                    "last_reviewed_at",
                ],
                "key_tools": ["silero-vad"],
                "deferred_tools": ["gemini-decision-1"],
                "allowed_status": ["adopted", "partial", "target", "deferred", "benchmark"],
            }
        }
        (tmp / "config" / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")

        tools = [
            {
                "tool_id": "silero-vad",
                "name": "Silero VAD",
                "status": "adopted",
                "taken": ["vad_gate.py"],
                "not_taken_yet": [],
                "similar_tools": ["onnxruntime"],
                "evidence_links": [
                    {"url": "https://github.com/snakers4/silero-vad", "source": "GitHub", "note": "repo"},
                    {"url": "https://github.com/snakers4/silero-vad/wiki", "source": "Wiki", "note": "docs"},
                ],
                "last_reviewed_at": now_s,
            },
            {
                "tool_id": "gemini-decision-1",
                "name": "Gemini Decision 1",
                "status": "deferred",
                "taken": ["consensus design"],
                "not_taken_yet": ["live calls"],
                "similar_tools": ["jev-ai-pro"],
                "evidence_links": [
                    {"url": "https://ai.google.dev", "source": "Docs", "note": "deferred"},
                ],
                "last_reviewed_at": now_s,
            },
        ]
        if tool_overrides:
            for item in tools:
                if item["tool_id"] in tool_overrides:
                    item.update(tool_overrides[item["tool_id"]])
        catalog = {"schema_version": "2.0", "updated_at": now_s, "tools": tools}
        (tmp / "state" / "tools_catalog.json").write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
        (tmp / "TOOLS_AUDIT_AND_TARGETS.md").write_text("# Audit\n\nManual section.\n", encoding="utf-8")

    def test_missing_required_field_triggers_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            self._make_sandbox(tmp)
            cat_p = tmp / "state" / "tools_catalog.json"
            data = json.loads(cat_p.read_text(encoding="utf-8"))
            del data["tools"][0]["similar_tools"]
            cat_p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            res = run_tools_audit(tmp)
            self.assertFalse(res["ok"])
            self.assertTrue(any("similar_tools" in err for err in res["errors"]))
            self.assertTrue(validate_tools_audit(tmp))

    def test_key_tool_under_two_links_triggers_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            self._make_sandbox(
                tmp,
                tool_overrides={
                    "silero-vad": {
                        "evidence_links": [{"url": "https://github.com/snakers4/silero-vad", "source": "GitHub", "note": "only one"}]
                    }
                },
            )
            res = run_tools_audit(tmp)
            self.assertFalse(res["ok"])
            self.assertTrue(any("silero-vad" in err and "2" in err for err in res["errors"]))

    def test_deferred_tool_wrong_status_triggers_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            self._make_sandbox(tmp, tool_overrides={"gemini-decision-1": {"status": "adopted"}})
            res = run_tools_audit(tmp)
            self.assertFalse(res["ok"])
            self.assertTrue(any("gemini-decision-1" in err and "deferred" in err for err in res["errors"]))

    def test_stale_review_is_warning_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            old_ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=45)).replace(microsecond=0).isoformat()
            self._make_sandbox(tmp, tool_overrides={"gemini-decision-1": {"last_reviewed_at": old_ts}})
            res = run_tools_audit(tmp)
            self.assertTrue(res["ok"])
            self.assertEqual(res["errors"], [])
            self.assertIn("gemini-decision-1", res["stale"])
            self.assertTrue(res["warnings"])

    def test_sync_writes_auto_block_and_is_byte_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            self._make_sandbox(tmp)
            res1 = run_tools_audit(tmp, sync=True)
            self.assertTrue(res1["ok"])
            md_path = tmp / "TOOLS_AUDIT_AND_TARGETS.md"
            first_bytes = md_path.read_bytes()
            self.assertIn(b"<!-- TOOLS_AUDIT_AUTO_START -->", first_bytes)
            self.assertIn(b"<!-- TOOLS_AUDIT_AUTO_END -->", first_bytes)

            res2 = run_tools_audit(tmp, sync=True)
            self.assertTrue(res2["ok"])
            second_bytes = md_path.read_bytes()
            self.assertEqual(first_bytes, second_bytes)

    def test_live_repo_tools_audit_ok(self) -> None:
        res = run_tools_audit(ROOT)
        self.assertTrue(res["ok"], f"Live repo tools_audit failed: {res.get('errors')}")
        self.assertGreaterEqual(res["counts"].get("total", 0), 39)

    def test_upsert_tool_entry_creates_schema_v2_compliant_record(self) -> None:
        from engines.tools_catalog import upsert_tool_entry

        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            self._make_sandbox(tmp)
            (tmp / "TOOLS_AND_REFERENCES.md").write_text("", encoding="utf-8")
            cfg_p = tmp / "config" / "settings.json"
            cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
            cfg["paths"] = {"tools_json": "state/tools_catalog.json", "tools_md": "TOOLS_AND_REFERENCES.md"}
            cfg_p.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")

            res = upsert_tool_entry(
                tmp,
                tool_id="example-new-tool",
                name="Example New Tool",
                category="Benchmarks",
                pricing_model="MIT",
                source_platform="GitHub",
                url="https://github.com/example/new-tool",
                role_in_project="اختبار توافق مخطط 2.0",
                adopt_or_replicate="مرجع اختباري فقط",
            )
            self.assertEqual(res["total_tools"], 3)
            audit = run_tools_audit(tmp)
            self.assertTrue(audit["ok"], f"New entry failed audit: {audit.get('errors')}")


if __name__ == "__main__":
    unittest.main()
