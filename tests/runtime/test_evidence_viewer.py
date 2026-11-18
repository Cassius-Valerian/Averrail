from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from averrail_runtime.evidence import SQLiteEvidenceStore
from runtime.examples.render_evidence_viewer import build_html, render_database


class EvidenceViewerTests(unittest.TestCase):
    def test_html_escapes_script_termination_and_uses_text_content(self) -> None:
        hostile_value = "</script><img src=x onerror=alert(1)>"
        html = build_html(
            [
                {
                    "record_id": "event-1",
                    "record_type": "runtime_event",
                    "occurred_at_utc": "2026-01-01T00:00:00+00:00",
                    "subject": {"principal_id": hostile_value},
                    "target": {"id": "demo_tool"},
                    "observations": {
                        "decision": "deny",
                        "enforcement": "blocked",
                        "execution": "not_executed",
                        "postcondition": "not_checked",
                    },
                    "event": {"type": "decision", "reason": hostile_value},
                }
            ]
        )

        self.assertNotIn(hostile_value, html)
        self.assertIn("\\u003c/script\\u003e", html)
        self.assertIn("node.textContent = String(value)", html)
        self.assertIn("connect-src 'none'", html)
        self.assertNotIn("https://", html)

    def test_render_database_creates_standalone_html(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = root / "runtime.sqlite3"
            output = root / "reports" / "runtime-evidence.html"
            store = SQLiteEvidenceStore(database)
            try:
                store.append(
                    event_type="decision",
                    principal_id="sample-agent",
                    tool_name="demo_echo",
                    request_sha256="a" * 64,
                    policy_version="demo-policy-v2",
                    decision="allow",
                    reason="policy_allowed",
                    execution_status="not_started",
                    execution_id="execution-1",
                )
                store.append(
                    event_type="execution_finished",
                    principal_id="sample-agent",
                    tool_name="demo_echo",
                    request_sha256="a" * 64,
                    policy_version="demo-policy-v2",
                    decision="allow",
                    reason="connector_returned",
                    execution_status="executed",
                    execution_id="execution-1",
                )
                store.append(
                    event_type="decision",
                    principal_id="sample-agent",
                    tool_name="demo_admin_preview",
                    request_sha256="b" * 64,
                    policy_version="demo-policy-v2",
                    decision="deny",
                    reason="required_scope_missing",
                    execution_status="not_started",
                    execution_id="execution-2",
                )
            finally:
                store.close()

            count = render_database(database, output)
            html = output.read_text(encoding="utf-8")

            self.assertEqual(count, 3)
            self.assertTrue(output.is_file())
            self.assertIn("demo_echo", html)
            self.assertIn("demo_admin_preview", html)
            self.assertIn("required_scope_missing", html)
            self.assertIn("unknown", html)
            self.assertIn("No network", html) if "No network" in html else self.assertIn("NO NETWORK", html)

    def test_missing_database_is_not_silently_created(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "does-not-exist.sqlite3"
            with self.assertRaises(FileNotFoundError):
                render_database(missing, Path(directory) / "out.html")
            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
