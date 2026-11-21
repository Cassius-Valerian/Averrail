from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from averrail_runtime.evidence import SQLiteEvidenceStore
from runtime.examples.run_local_demo import _verify_evidence


class LocalDemoEvidenceVerificationTests(unittest.TestCase):
    def _write_evidence(self, database: Path, *, approved: bool) -> None:
        store = SQLiteEvidenceStore(database)
        try:
            common = {
                "principal_id": "sample-agent",
                "request_sha256": "a" * 64,
                "policy_version": "sample-policy-v1",
            }
            store.append(
                event_type="execution_finished",
                tool_name="demo_echo",
                decision="allow",
                reason="policy_allowed",
                execution_status="executed",
                **common,
            )
            store.append(
                event_type="decision",
                tool_name="demo_admin_preview",
                decision="deny",
                reason="required_scope_missing",
                execution_status="not_started",
                **common,
            )
            store.append(
                event_type="approval_required",
                tool_name="demo_approval_preview",
                decision="approval_required",
                reason="user_approval_required",
                execution_status="not_started",
                **common,
            )
            if approved:
                store.append(
                    event_type="execution_started",
                    tool_name="demo_approval_preview",
                    decision="allow",
                    reason="approval_consumed",
                    execution_status="started",
                    **common,
                )
                store.append(
                    event_type="execution_finished",
                    tool_name="demo_approval_preview",
                    decision="allow",
                    reason="connector_returned",
                    execution_status="executed",
                    **common,
                )
        finally:
            store.close()

    def test_approved_request_keeps_initial_pending_event_and_passes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "approved.sqlite3"
            self._write_evidence(database, approved=True)
            self.assertTrue(_verify_evidence(database, interactive_approval=True))

    def test_unconfirmed_request_remains_blocked_and_passes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "pending.sqlite3"
            self._write_evidence(database, approved=False)
            self.assertFalse(_verify_evidence(database, interactive_approval=True))
            self.assertFalse(_verify_evidence(database, interactive_approval=False))


if __name__ == "__main__":
    unittest.main()
