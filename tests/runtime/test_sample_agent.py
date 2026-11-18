from __future__ import annotations

import json
import unittest

import httpx2

from averrail_runtime.approval import ApprovalManager
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway, FunctionConnector
from averrail_runtime.mcp_server import LocalAgentCredential, create_mcp_app
from averrail_runtime.models import ToolRule
from averrail_runtime.policy import PolicyEngine


BASE_URL = "http://127.0.0.1:8765"
PROTOCOL_VERSION = "2026-07-28"


class SampleAgentMCPFlowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.dispatched: list[str] = []
        self.evidence = SQLiteEvidenceStore(":memory:")

        def echo(arguments):
            self.dispatched.append("demo_echo")
            return {"received": dict(arguments)}

        def admin_preview(arguments):
            self.dispatched.append("demo_admin_preview")
            return {"preview": dict(arguments)}

        gateway = ExecutionGateway(
            policy=PolicyEngine(
                version="demo-policy-v2",
                rules=(
                    ToolRule(
                        "demo_echo",
                        required_scopes=frozenset({"demo:echo"}),
                        allowed_principals=frozenset({"demo-agent"}),
                    ),
                    ToolRule(
                        "demo_admin_preview",
                        required_scopes=frozenset({"demo:admin"}),
                        allowed_principals=frozenset({"demo-agent"}),
                    ),
                ),
            ),
            connector=FunctionConnector(
                {
                    "demo_echo": echo,
                    "demo_admin_preview": admin_preview,
                }
            ),
            evidence=self.evidence,
            approvals=ApprovalManager(),
        )
        self.app = create_mcp_app(
            gateway=gateway,
            credentials=(
                LocalAgentCredential(
                    token="sample-agent-test-token",
                    principal_id="demo-agent",
                    scopes=frozenset({"demo:echo"}),
                    credential_id="sample-agent-test-credential",
                ),
            ),
        )
        # StreamableHTTPSessionManager has a one-shot lifespan. Keep this app
        # running for both calls in the test instead of restarting it per call.
        self._lifespan = self.app.router.lifespan_context(self.app)
        await self._lifespan.__aenter__()
        transport = httpx2.ASGITransport(app=self.app)
        self.client = httpx2.AsyncClient(
            transport=transport,
            base_url=BASE_URL,
            headers={
                "Authorization": "Bearer sample-agent-test-token",
                "MCP-Protocol-Version": PROTOCOL_VERSION,
                "MCP-Method": "tools/call",
                "MCP-Name": "averrail_execute",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )

    async def asyncTearDown(self) -> None:
        await self.client.aclose()
        await self._lifespan.__aexit__(None, None, None)
        self.evidence.close()

    async def _call(self, tool_name: str) -> dict:
        request = {
            "jsonrpc": "2.0",
            "id": f"sample-agent-{tool_name}",
            "method": "tools/call",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": PROTOCOL_VERSION,
                    "io.modelcontextprotocol/clientInfo": {
                        "name": "AVERRAIL Sample Agent Test",
                        "version": "0.1.0",
                    },
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
                "name": "averrail_execute",
                "arguments": {
                    "tool_name": tool_name,
                    "arguments": {"message": "test"},
                },
            },
        }
        response = await self.client.post("/mcp", json=request)
        self.assertEqual(response.status_code, 200, response.text)
        rpc_result = response.json()["result"]
        tool_text = rpc_result["content"][0]["text"]
        return json.loads(tool_text)

    async def test_mcp_agent_allow_and_scope_denial_are_enforced_before_dispatch(self) -> None:
        allowed = await self._call("demo_echo")
        self.assertEqual(allowed["status"], "executed")
        self.assertEqual(self.dispatched, ["demo_echo"])

        denied = await self._call("demo_admin_preview")
        self.assertEqual(denied["status"], "denied")
        self.assertFalse(denied["executed"])
        self.assertEqual(self.dispatched, ["demo_echo"])

        events = self.evidence.read_events()
        denied_events = [event for event in events if event["tool_name"] == "demo_admin_preview"]
        self.assertEqual(len(denied_events), 1)
        self.assertEqual(denied_events[0]["event_type"], "decision")
        self.assertEqual(denied_events[0]["decision"], "deny")
        self.assertEqual(denied_events[0]["reason"], "required_scope_missing")
        self.assertEqual(denied_events[0]["execution_status"], "not_started")


if __name__ == "__main__":
    unittest.main()
