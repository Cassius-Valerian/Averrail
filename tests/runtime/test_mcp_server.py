from __future__ import annotations

import asyncio
import unittest

import httpx2

from averrail_runtime.approval import ApprovalManager
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway, FunctionConnector
from averrail_runtime.mcp_server import (
    LocalAgentCredential,
    _execute_with_optional_approval,
    create_mcp_app,
)
from averrail_runtime.models import AgentPrincipal, ToolRule
from averrail_runtime.policy import PolicyEngine

BASE_URL = "http://127.0.0.1:8765"
RESOURCE_URL = f"{BASE_URL}/mcp"
ISSUER_URL = "https://local.averrail.invalid"
PROTOCOL_VERSION = "2026-07-28"


class MCPGatewayIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.executed: list[dict] = []

        async def handler(arguments):
            self.executed.append(dict(arguments))
            return {"executed": True}

        self.evidence = SQLiteEvidenceStore(":memory:")
        self.approvals = ApprovalManager()
        gateway = ExecutionGateway(
            policy=PolicyEngine(
                version="test-policy-v1",
                rules=(
                    ToolRule(
                        "protected_action",
                        required_scopes=frozenset({"protected-action:execute"}),
                    ),
                    ToolRule(
                        "approval_action",
                        required_scopes=frozenset({"protected-action:execute"}),
                        approval_required=True,
                    ),
                ),
            ),
            connector=FunctionConnector({"protected_action": handler}),
            evidence=self.evidence,
            approvals=self.approvals,
        )
        self.app = create_mcp_app(
            gateway=gateway,
            credentials=(
                LocalAgentCredential(
                    token="runtime-test-allowed-token",
                    principal_id="agent-alpha",
                    scopes=frozenset({"protected-action:execute"}),
                    credential_id="credential-alpha",
                ),
                LocalAgentCredential(
                    token="runtime-test-readonly-token",
                    principal_id="agent-beta",
                    scopes=frozenset({"agent:discover"}),
                    credential_id="credential-beta",
                ),
            ),
            resource_url=RESOURCE_URL,
            issuer_url=ISSUER_URL,
        )

    async def asyncTearDown(self) -> None:
        self.evidence.close()

    async def _post_tool_call(
        self,
        token: str | None,
        *,
        app=None,
        tool_name: str = "protected_action",
    ):
        payload = {
            "jsonrpc": "2.0",
            "id": "runtime-gateway-test",
            "method": "tools/call",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": PROTOCOL_VERSION,
                    "io.modelcontextprotocol/clientInfo": {
                        "name": "AVERRAIL Runtime Test",
                        "version": "0.1.0",
                    },
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
                "name": "averrail_execute",
                "arguments": {
                    "tool_name": tool_name,
                    "arguments": {"amount": 1},
                },
            },
        }
        headers = {
            "MCP-Protocol-Version": PROTOCOL_VERSION,
            "MCP-Method": "tools/call",
            "MCP-Name": "averrail_execute",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        target_app = app or self.app
        async with target_app.router.lifespan_context(target_app):
            transport = httpx2.ASGITransport(app=target_app)
            async with httpx2.AsyncClient(transport=transport, base_url=BASE_URL, headers=headers) as client:
                return await client.post("/mcp", json=payload)

    async def test_missing_bearer_token_is_rejected_before_execution(self) -> None:
        response = await self._post_tool_call(None)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.executed, [])

    async def test_unknown_bearer_token_is_rejected_before_execution(self) -> None:
        response = await self._post_tool_call("not-a-known-token")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.executed, [])

    async def test_insufficient_scope_is_denied_by_runtime_before_connector(self) -> None:
        response = await self._post_tool_call("runtime-test-readonly-token")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.executed, [])
        self.assertEqual(
            [e["event_type"] for e in self.evidence.read_events()],
            ["decision"],
        )

    async def test_allowed_request_reaches_connector_exactly_once(self) -> None:
        response = await self._post_tool_call("runtime-test-allowed-token")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.executed, [{"amount": 1}])
        self.assertEqual(
            [e["event_type"] for e in self.evidence.read_events()],
            ["decision", "execution_started", "execution_finished"],
        )


    async def test_trusted_approval_handler_can_authorize_pending_proxy_call(self) -> None:
        def approve(principal, tool_name, arguments, policy_version):
            return self.approvals.issue_after_user_confirmation(
                principal=principal,
                tool_name=tool_name,
                arguments=arguments,
                policy_version=policy_version,
            )

        app = create_mcp_app(
            gateway=self._make_approval_gateway(),
            credentials=(
                LocalAgentCredential(
                    token="runtime-test-allowed-token",
                    principal_id="agent-alpha",
                    scopes=frozenset({"protected-action:execute"}),
                    credential_id="credential-alpha",
                ),
            ),
            resource_url=RESOURCE_URL,
            issuer_url=ISSUER_URL,
            approval_handler=approve,
        )
        response = await self._post_tool_call(
            "runtime-test-allowed-token",
            app=app,
            tool_name="approval_action",
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.executed, [{"amount": 1}])


    async def test_async_approval_keeps_original_request_snapshot(self) -> None:
        original_arguments = {"nested": {"amount": 5}}
        executed: list[dict] = []

        async def handler(arguments):
            executed.append(arguments)
            return {"accepted": True}

        gateway = ExecutionGateway(
            policy=PolicyEngine(
                version="snapshot-policy-v1",
                rules=(ToolRule("approval_action", approval_required=True),),
            ),
            connector=FunctionConnector({"approval_action": handler}),
            evidence=self.evidence,
            approvals=self.approvals,
        )
        callback_started = asyncio.Event()
        allow_callback_to_finish = asyncio.Event()

        async def approve(principal, tool_name, arguments, policy_version):
            callback_started.set()
            await allow_callback_to_finish.wait()
            return self.approvals.issue_after_user_confirmation(
                principal=principal,
                tool_name=tool_name,
                arguments=arguments,
                policy_version=policy_version,
            )

        principal = AgentPrincipal("agent-alpha", frozenset({"protected-action:execute"}))
        task = asyncio.create_task(
            _execute_with_optional_approval(
                gateway=gateway,
                principal=principal,
                tool_name="approval_action",
                arguments=original_arguments,
                approval_handler=approve,
            )
        )

        await callback_started.wait()
        original_arguments["nested"]["amount"] = 999
        allow_callback_to_finish.set()
        result = await task

        self.assertEqual(result.status, "executed")
        self.assertEqual(executed, [{"nested": {"amount": 5}}])
        self.assertEqual(
            [event["event_type"] for event in self.evidence.read_events()],
            ["approval_required", "decision", "execution_started", "execution_finished"],
        )

    async def test_approval_handler_failure_keeps_call_blocked(self) -> None:
        def broken_handler(*_args):
            raise RuntimeError("approval UI unavailable")

        app = create_mcp_app(
            gateway=self._make_approval_gateway(),
            credentials=(
                LocalAgentCredential(
                    token="runtime-test-allowed-token",
                    principal_id="agent-alpha",
                    scopes=frozenset({"protected-action:execute"}),
                    credential_id="credential-alpha",
                ),
            ),
            resource_url=RESOURCE_URL,
            issuer_url=ISSUER_URL,
            approval_handler=broken_handler,
        )
        response = await self._post_tool_call(
            "runtime-test-allowed-token",
            app=app,
            tool_name="approval_action",
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.executed, [])

    def _make_approval_gateway(self):
        async def approval_handler(arguments):
            self.executed.append(dict(arguments))
            return {"executed": True}

        return ExecutionGateway(
            policy=PolicyEngine(
                version="test-policy-v1",
                rules=(
                    ToolRule(
                        "approval_action",
                        required_scopes=frozenset({"protected-action:execute"}),
                        approval_required=True,
                    ),
                ),
            ),
            connector=FunctionConnector({"approval_action": approval_handler}),
            evidence=self.evidence,
            approvals=self.approvals,
        )

    def test_runtime_must_bind_to_loopback(self) -> None:
        with self.assertRaises(ValueError):
            create_mcp_app(
                gateway=self._make_gateway(),
                credentials=(),
                host="0.0.0.0",
            )

    def _make_gateway(self):
        return ExecutionGateway(
            policy=PolicyEngine(version="p1", rules=()),
            connector=FunctionConnector({}),
            evidence=SQLiteEvidenceStore(":memory:"),
        )


if __name__ == "__main__":
    unittest.main()
