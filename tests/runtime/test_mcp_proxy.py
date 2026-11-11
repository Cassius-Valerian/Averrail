from __future__ import annotations

import unittest

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.server.mcpserver import MCPServer

from averrail_runtime.approval import ApprovalManager
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway
from averrail_runtime.mcp_connector import MCPRemoteConnector, MCPRoute
from averrail_runtime.mcp_server import LocalAgentCredential, create_mcp_app
from averrail_runtime.models import ToolRule
from averrail_runtime.policy import PolicyEngine


PROXY_URL = "http://127.0.0.1:8766"
PROXY_RESOURCE = f"{PROXY_URL}/mcp"
ISSUER_URL = "https://local.averrail.invalid"


class MCPToMCPProxyTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.downstream_calls: list[dict[str, str]] = []
        downstream = MCPServer(
            name="Example downstream MCP Server",
            version="1.0.0",
            instructions="Local test server for the AVERRAIL MCP-to-MCP proxy.",
        )

        @downstream.tool(name="echo")
        async def echo(message: str) -> dict[str, str]:
            self.downstream_calls.append({"message": message})
            return {"echoed": message}

        @downstream.tool(name="admin_action")
        async def admin_action(message: str) -> str:
            self.downstream_calls.append({"admin": message})
            return "admin action completed"

        connector = MCPRemoteConnector(
            routes=(
                MCPRoute(
                    route_id="local-test",
                    target=downstream,
                    exposed_tools={
                        "echo_remote": "echo",
                        "admin_remote": "admin_action",
                    },
                ),
            )
        )
        self.evidence = SQLiteEvidenceStore(":memory:")
        self.policy = PolicyEngine(
            version="proxy-policy-v1",
            rules=(
                ToolRule(
                    "echo_remote",
                    required_scopes=frozenset({"demo:echo"}),
                    allowed_principals=frozenset({"agent-alpha"}),
                ),
                ToolRule(
                    "admin_remote",
                    required_scopes=frozenset({"admin:execute"}),
                    allowed_principals=frozenset({"admin-agent"}),
                ),
            ),
        )
        gateway = ExecutionGateway(
            policy=self.policy,
            connector=connector,
            evidence=self.evidence,
            approvals=ApprovalManager(),
        )
        self.app = create_mcp_app(
            gateway=gateway,
            credentials=(
                LocalAgentCredential(
                    token="proxy-test-agent-token",
                    principal_id="agent-alpha",
                    scopes=frozenset({"demo:echo"}),
                    credential_id="proxy-agent-alpha",
                ),
                LocalAgentCredential(
                    token="proxy-test-admin-token",
                    principal_id="admin-agent",
                    scopes=frozenset({"demo:echo", "admin:execute"}),
                    credential_id="proxy-admin-agent",
                ),
            ),
            resource_url=PROXY_RESOURCE,
            issuer_url=ISSUER_URL,
        )

    async def asyncTearDown(self) -> None:
        self.evidence.close()

    async def _client(self, token: str):
        http_client = httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=self.app),
            base_url=PROXY_URL,
            headers={"Authorization": f"Bearer {token}"},
        )
        return http_client

    async def test_proxy_lists_only_operator_mapped_and_principal_allowed_tools(self) -> None:
        async with self.app.router.lifespan_context(self.app):
            async with await self._client("proxy-test-agent-token") as http_client:
                async with Client(
                    streamable_http_client(PROXY_RESOURCE, http_client=http_client)
                ) as client:
                    tools = await client.list_tools(cache_mode="refresh")
                    names = {tool.name for tool in tools.tools}
                    self.assertEqual(names, {"echo_remote"})
                    self.assertNotIn("echo", names)
                    self.assertNotIn("admin_action", names)

    async def test_admin_principal_can_discover_its_configured_tools(self) -> None:
        async with self.app.router.lifespan_context(self.app):
            async with await self._client("proxy-test-admin-token") as http_client:
                async with Client(
                    streamable_http_client(PROXY_RESOURCE, http_client=http_client)
                ) as client:
                    tools = await client.list_tools(cache_mode="refresh")
                    self.assertEqual(
                        {tool.name for tool in tools.tools},
                        {"echo_remote", "admin_remote"},
                    )

    async def test_proxy_forwards_authorized_call_and_records_evidence(self) -> None:
        async with self.app.router.lifespan_context(self.app):
            async with await self._client("proxy-test-agent-token") as http_client:
                async with Client(
                    streamable_http_client(PROXY_RESOURCE, http_client=http_client)
                ) as client:
                    tools = await client.list_tools(cache_mode="refresh")
                    self.assertIn("echo_remote", {tool.name for tool in tools.tools})
                    result = await client.call_tool(
                        "echo_remote",
                        {"message": "hello through AVERRAIL"},
                    )

                    self.assertFalse(result.is_error)
                    self.assertEqual(
                        self.downstream_calls,
                        [{"message": "hello through AVERRAIL"}],
                    )
                    events = self.evidence.read_events()
                    self.assertEqual(
                        [event["event_type"] for event in events],
                        ["decision", "execution_started", "execution_finished"],
                    )
                    self.assertEqual(events[-1]["execution_status"], "executed")

    async def test_hidden_tool_call_is_denied_before_downstream_dispatch(self) -> None:
        async with self.app.router.lifespan_context(self.app):
            async with await self._client("proxy-test-agent-token") as http_client:
                async with Client(
                    streamable_http_client(PROXY_RESOURCE, http_client=http_client),
                    mode="legacy",
                ) as client:
                    # Discovery hides the tool from this principal. The legacy
                    # handshake lets this adversarial test exercise the gateway
                    # itself without a modern tools/list header cache rejection.
                    tools = await client.list_tools()
                    self.assertEqual({tool.name for tool in tools.tools}, {"echo_remote"})
                    result = await client.call_tool(
                        "admin_remote",
                        {"message": "must not run"},
                    )
                    self.assertTrue(result.is_error)
                    self.assertEqual(self.downstream_calls, [])
                    self.assertEqual(self.evidence.read_events()[0]["decision"], "deny")

    async def test_route_rejects_untrusted_plain_http_destination(self) -> None:
        with self.assertRaises(ValueError):
            MCPRoute(
                route_id="remote",
                target="http://example.com/mcp",
                exposed_tools={"echo_remote": "echo"},
            )

    async def test_route_rejects_url_userinfo(self) -> None:
        with self.assertRaises(ValueError):
            MCPRoute(
                route_id="remote",
                target="https://user:password@example.com/mcp",
                exposed_tools={"echo_remote": "echo"},
            )

    async def test_route_rejects_agent_unsafe_transport_headers(self) -> None:
        with self.assertRaises(ValueError):
            MCPRoute(
                route_id="remote",
                target="https://example.com/mcp",
                exposed_tools={"echo_remote": "echo"},
                headers={"Mcp-Name": "spoofed"},
            )


if __name__ == "__main__":
    unittest.main()
