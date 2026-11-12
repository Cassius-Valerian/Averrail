from __future__ import annotations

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
