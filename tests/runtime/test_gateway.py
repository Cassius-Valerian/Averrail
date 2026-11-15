from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from averrail_runtime.approval import ApprovalManager
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway, FunctionConnector
from averrail_runtime.models import AgentPrincipal, ToolRule
from averrail_runtime.policy import PolicyEngine


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.calls: list[tuple[str, dict]] = []
        self.principal = AgentPrincipal(
            "agent-alpha",
            frozenset({"protected-action:execute"}),
            credential_id="local-agent-alpha",
        )
        self.directory = tempfile.TemporaryDirectory()
        self.evidence_path = Path(self.directory.name) / "evidence.sqlite3"
        self.evidence = SQLiteEvidenceStore(self.evidence_path)

        async def protected_action(arguments):
            self.calls.append(("protected_action", dict(arguments)))
            return {"accepted": True, "count": len(self.calls)}

        async def approval_action(arguments):
            self.calls.append(("approval_action", dict(arguments)))
            return {"approved_path": True}

        self.connector = FunctionConnector({
            "protected_action": protected_action,
            "approval_action": approval_action,
        })
        self.policy = PolicyEngine(
            version="runtime-policy-v1",
            rules=(
                ToolRule(
                    "protected_action",
                    required_scopes=frozenset({"protected-action:execute"}),
                    allowed_principals=frozenset({"agent-alpha"}),
                ),
                ToolRule("approval_action", approval_required=True),
            ),
        )
        self.approvals = ApprovalManager()
        self.gateway = ExecutionGateway(
            policy=self.policy,
            connector=self.connector,
            evidence=self.evidence,
            approvals=self.approvals,
        )

    async def asyncTearDown(self) -> None:
        self.evidence.close()
        self.directory.cleanup()

    async def test_denied_request_never_reaches_connector(self) -> None:
        result = await self.gateway.execute(
            principal=AgentPrincipal("agent-beta"),
            tool_name="protected_action",
            arguments={"private_value": "do-not-log"},
        )
        self.assertEqual(result.status, "denied")
        self.assertFalse(result.executed)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.evidence.read_events()[0]["event_type"], "decision")
        envelope = self.evidence.read_evidence_envelopes()[0]
        self.assertEqual(envelope["observations"]["decision"], "deny")
        self.assertEqual(envelope["observations"]["enforcement"], "blocked")
        self.assertEqual(envelope["observations"]["execution"], "not_executed")

    async def test_allowed_request_executes_once(self) -> None:
        result = await self.gateway.execute(
            principal=self.principal, tool_name="protected_action", arguments={"amount": 1},
        )
        self.assertEqual(result.status, "executed")
        self.assertTrue(result.executed)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(
            [e["event_type"] for e in self.evidence.read_events()],
            ["decision", "execution_started", "execution_finished"],
        )

    async def test_approval_is_required_then_consumed_once(self) -> None:
        arguments = {"amount": 5}
        pending = await self.gateway.execute(
            principal=self.principal, tool_name="approval_action", arguments=arguments,
        )
        self.assertEqual(pending.status, "approval_required")
        self.assertEqual(self.calls, [])
        pending_envelope = self.evidence.read_evidence_envelopes()[0]
        self.assertEqual(pending_envelope["observations"]["decision"], "approval_required")
        self.assertEqual(pending_envelope["observations"]["enforcement"], "blocked")
        self.assertEqual(pending_envelope["observations"]["execution"], "not_executed")

        token = self.approvals.issue_after_user_confirmation(
            principal=self.principal,
            tool_name="approval_action",
            arguments=arguments,
            policy_version=self.policy.version,
        )
        allowed = await self.gateway.execute(
            principal=self.principal, tool_name="approval_action",
            arguments=arguments, approval_token=token,
        )
        self.assertEqual(allowed.status, "executed")
        self.assertTrue(allowed.executed)
        self.assertEqual(self.calls, [("approval_action", arguments)])

        replayed = await self.gateway.execute(
            principal=self.principal, tool_name="approval_action",
            arguments=arguments, approval_token=token,
        )
        self.assertEqual(replayed.status, "denied")
        self.assertFalse(replayed.executed)
        self.assertEqual(len(self.calls), 1)

    async def test_authorized_request_uses_snapshot_during_async_dispatch(self) -> None:
        original_arguments = {"nested": {"amount": 5}}
        expected_digest = self.policy.evaluate(
            self.principal, "approval_action", original_arguments
        ).request_sha256
        token = self.approvals.issue_after_user_confirmation(
            principal=self.principal,
            tool_name="approval_action",
            arguments=original_arguments,
            policy_version=self.policy.version,
        )

        connector_started = asyncio.Event()
        allow_connector_to_finish = asyncio.Event()
        observed_arguments: list[dict] = []

        class DelayedConnector:
            async def execute(self, tool_name, arguments):
                connector_started.set()
                await allow_connector_to_finish.wait()
                observed_arguments.append(dict(arguments))
                return {"accepted": True}

        gateway = ExecutionGateway(
            policy=self.policy,
            connector=DelayedConnector(),
            evidence=self.evidence,
            approvals=self.approvals,
        )
        task = asyncio.create_task(
            gateway.execute(
                principal=self.principal,
                tool_name="approval_action",
                arguments=original_arguments,
                approval_token=token,
            )
        )

        # At this point the one-use approval has been consumed and the
        # connector is suspended before it reads the nested arguments.
        await connector_started.wait()
        original_arguments["nested"]["amount"] = 999
        allow_connector_to_finish.set()

        result = await task
        self.assertEqual(result.status, "executed")
        self.assertEqual(result.request_sha256, expected_digest)
        self.assertEqual(observed_arguments[0]["nested"]["amount"], 5)

    async def test_runtime_events_export_with_shared_envelope_and_correlation(self) -> None:
        result = await self.gateway.execute(
            principal=self.principal,
            tool_name="protected_action",
            arguments={"amount": 7},
        )
        self.assertEqual(result.status, "executed")

        raw_events = self.evidence.read_events()
        envelopes = self.evidence.read_evidence_envelopes()
        self.assertEqual(len(envelopes), 3)
        self.assertEqual(len({item["correlation"]["execution_id"] for item in envelopes}), 1)
        self.assertEqual(
            [item["observations"]["execution"] for item in envelopes],
            ["not_executed", "unknown", "executed"],
        )
        self.assertTrue(all(item["record_type"] == "runtime_event" for item in envelopes))
        self.assertEqual(envelopes[-1]["observations"]["decision"], "allow")
        self.assertEqual(envelopes[-1]["event"]["type"], "execution_finished")
        self.assertTrue(envelopes[-1]["provenance"]["request_integrity"]["format_valid"])
        serialized = json.dumps(envelopes)
        self.assertNotIn('"amount": 7', serialized)
        self.assertNotIn(self.principal.credential_id, serialized)
        self.assertEqual(
            len({event["execution_id"] for event in raw_events}),
            1,
        )

    async def test_runtime_failed_execution_is_unknown_not_asserted_not_executed(self) -> None:
        async def fails_after_dispatch(_arguments):
            raise RuntimeError("downstream details remain redacted")

        failing = ExecutionGateway(
            policy=self.policy,
            connector=FunctionConnector({"protected_action": fails_after_dispatch}),
            evidence=self.evidence,
        )
        await failing.execute(
            principal=self.principal,
            tool_name="protected_action",
            arguments={},
        )
        envelopes = self.evidence.read_evidence_envelopes()
        self.assertEqual(envelopes[-1]["event"]["execution_status"], "failed")
        self.assertEqual(envelopes[-1]["observations"]["execution"], "unknown")
        self.assertNotIn("downstream details", json.dumps(envelopes))

    async def test_legacy_database_is_migrated_for_execution_correlation(self) -> None:
        legacy_path = Path(self.directory.name) / "legacy.sqlite3"
        import sqlite3

        connection = sqlite3.connect(legacy_path)
        connection.execute(
            """
            CREATE TABLE runtime_events (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                timestamp_utc TEXT NOT NULL,
                event_type TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                request_sha256 TEXT NOT NULL,
                policy_version TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL,
                execution_status TEXT NOT NULL
            )
            """
        )
        connection.commit()
        connection.close()

        migrated = SQLiteEvidenceStore(legacy_path)
        try:
            event_id = migrated.append(
                event_type="decision",
                principal_id="agent-alpha",
                tool_name="protected_action",
                request_sha256="a" * 64,
                policy_version="policy-v1",
                decision="deny",
                reason="test-denial",
                execution_status="not_started",
                execution_id="execution-migrated",
            )
            event = migrated.read_events()[0]
            self.assertEqual(event["event_id"], event_id)
            self.assertEqual(event["execution_id"], "execution-migrated")
            envelope = migrated.read_evidence_envelopes()[0]
            self.assertEqual(envelope["correlation"]["id"], "execution-migrated")
        finally:
            migrated.close()

    async def test_evidence_does_not_store_raw_arguments_or_token(self) -> None:
        secret_argument = "sensitive-value-not-for-evidence"
        result = await self.gateway.execute(
            principal=self.principal,
            tool_name="protected_action",
            arguments={"payload": secret_argument},
        )
        self.assertEqual(result.status, "executed")
        serialized = json.dumps(self.evidence.read_events())
        self.assertNotIn(secret_argument, serialized)

    async def test_connector_failure_is_not_reported_as_success(self) -> None:
        async def broken(_arguments):
            raise RuntimeError("sensitive downstream details")

        failing = ExecutionGateway(
            policy=self.policy,
            connector=FunctionConnector({"protected_action": broken}),
            evidence=self.evidence,
        )
        result = await failing.execute(
            principal=self.principal, tool_name="protected_action", arguments={},
        )
        self.assertEqual(result.status, "execution_failed")
        self.assertFalse(result.executed)
        self.assertNotIn("sensitive downstream details", json.dumps(self.evidence.read_events()))


if __name__ == "__main__":
    unittest.main()
