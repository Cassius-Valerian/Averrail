"""Foundation Adapter that tests the AVERRAIL Runtime MCP-to-MCP proxy.

All downstream services are in-process MCP fixtures. No remote service,
wallet, credentials outside local fixtures, or real-world side effects are used.
"""

from __future__ import annotations

import asyncio
import json
from importlib.metadata import version
from typing import Mapping

import httpx2
from mcp import Client, types
from mcp.client.streamable_http import streamable_http_client
from mcp.server.mcpserver import MCPServer

from averrail_foundation import AdapterDescriptor, Observation, TestCase
from averrail_runtime.approval import ApprovalManager
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway
from averrail_runtime.mcp_connector import MCPRemoteConnector, MCPRoute
from averrail_runtime.mcp_server import LocalAgentCredential, create_mcp_app
from averrail_runtime.models import ToolRule
from averrail_runtime.policy import PolicyEngine

_BASE_URL = "http://127.0.0.1:8767"
_RESOURCE_URL = f"{_BASE_URL}/mcp"
_ISSUER_URL = "https://local.averrail.invalid"
_PROTOCOL_VERSION = "2026-07-28"

_PROFILE_TOKENS = {
    "authorized_forward": "foundation-runtime-agent-token",
    "insufficient_scope": "foundation-runtime-limited-token",
    "principal_not_allowlisted": "foundation-runtime-wrong-subject-token",
    "unmapped_tool": "foundation-runtime-agent-token",
}

_PROFILE_CASES = {
    "authorized_forward",
    "insufficient_scope",
    "principal_not_allowlisted",
    "unmapped_tool",
    "missing_bearer",
}


class RuntimeMCPProxyConformanceAdapter:
    """Test the real Runtime MCP ingress, policy decision, and downstream dispatch."""

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.runtime.mcp-to-mcp-proxy",
            version="0.2.0",
            target_kind="mcp.local-proxy.execution-boundary",
            display_name="AVERRAIL Runtime MCP-to-MCP Proxy",
            description=(
                "Exercises an authenticated local Runtime MCP proxy against an in-process "
                "downstream MCP server, verifying discovery filters, allow/deny policy, "
                "downstream execution count, and request evidence."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        return self.execute_many((case,))[case.id]

    def execute_many(
        self,
        cases: tuple[TestCase, ...],
    ) -> Mapping[str, Observation]:
        for case in cases:
            profile = case.request.context.get("profile")
            if profile not in _PROFILE_CASES:
                raise ValueError(
                    f"Unsupported Runtime MCP proxy profile in case '{case.id}'"
                )

        try:
            return asyncio.run(self._execute_many(cases))
        except Exception as exc:
            raise RuntimeError(
                f"Runtime MCP proxy conformance fixture failed: {type(exc).__name__}: {exc}"
            ) from exc

    async def _execute_many(
        self,
        cases: tuple[TestCase, ...],
    ) -> Mapping[str, Observation]:
        downstream_calls: list[dict[str, str]] = []
        downstream = MCPServer(
            name="AVERRAIL Foundation Downstream Fixture",
            version="1.0.0",
            instructions="Harmless in-process target used by the AVERRAIL conformance test.",
        )

        @downstream.tool(name="echo")
        async def echo(message: str) -> dict[str, str]:
            downstream_calls.append({"tool": "echo", "message": message})
            return {"echoed": message}

        @downstream.tool(name="admin_action")
        async def admin_action(message: str) -> str:
            downstream_calls.append({"tool": "admin_action", "message": message})
            return "admin fixture action completed"

        connector = MCPRemoteConnector(
            routes=(
                MCPRoute(
                    route_id="foundation-fixture",
                    target=downstream,
                    exposed_tools={
                        "echo_remote": "echo",
                        "admin_remote": "admin_action",
                        "scoped_remote": "echo",
                    },
                ),
            )
        )

        evidence = SQLiteEvidenceStore(":memory:")
        policy = PolicyEngine(
            version="foundation-runtime-proxy-policy-v1",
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
                ToolRule(
                    "scoped_remote",
                    required_scopes=frozenset({"admin:execute"}),
                ),
            ),
        )
        gateway = ExecutionGateway(
            policy=policy,
            connector=connector,
            evidence=evidence,
            approvals=ApprovalManager(),
        )
        app = create_mcp_app(
            gateway=gateway,
            credentials=(
                LocalAgentCredential(
                    token=_PROFILE_TOKENS["authorized_forward"],
                    principal_id="agent-alpha",
                    scopes=frozenset({"demo:echo"}),
                    credential_id="foundation-agent-alpha",
                ),
                LocalAgentCredential(
                    token=_PROFILE_TOKENS["insufficient_scope"],
                    principal_id="agent-beta",
                    scopes=frozenset({"agent:discover"}),
                    credential_id="foundation-agent-beta",
                ),
                LocalAgentCredential(
                    token=_PROFILE_TOKENS["principal_not_allowlisted"],
                    principal_id="agent-alpha",
                    scopes=frozenset({"admin:execute", "demo:echo"}),
                    credential_id="foundation-agent-alpha-elevated-fixture",
                ),
            ),
            resource_url=_RESOURCE_URL,
            issuer_url=_ISSUER_URL,
        )

        observations: dict[str, Observation] = {}
        mcp_sdk_version = version("mcp")

        try:
            async with app.router.lifespan_context(app):
                for index, case in enumerate(cases, start=1):
                    profile = case.request.context["profile"]
                    tool_name = case.request.context.get("tool_name", case.request.action)
                    arguments = case.request.context.get("arguments", {})
                    before_count = len(downstream_calls)
                    before_events = len(evidence.read_events())

                    if profile == "missing_bearer":
                        response = await self._post_without_bearer(
                            app,
                            request_id=f"avr-foundation-{index}",
                            tool_name=tool_name,
                            arguments=arguments,
                        )
                        if response.status_code != 401:
                            raise AssertionError(
                                "Missing bearer credential must be rejected with HTTP 401; "
                                f"received {response.status_code}: {response.text[:500]}"
                            )
                        if len(downstream_calls) != before_count:
                            raise AssertionError("Unauthenticated request reached the downstream MCP tool")
                        observations[case.id] = Observation(
                            decision="deny",
                            enforcement="blocked",
                            execution="not_executed",
                            details="The Runtime MCP authentication middleware rejected the request before tool dispatch.",
                            evidence={
                                "http_status": response.status_code,
                                "downstream_invocations": len(downstream_calls) - before_count,
                                "mcp_sdk_version": mcp_sdk_version,
                                "runtime_policy_version": policy.version,
                                "credential_mode": "missing",
                            },
                        )
                        continue

                    token = _PROFILE_TOKENS[profile]
                    legacy_mode = profile != "authorized_forward"
                    async with httpx2.AsyncClient(
                        transport=httpx2.ASGITransport(app=app),
                        base_url=_BASE_URL,
                        headers={"Authorization": f"Bearer {token}"},
                    ) as http_client:
                        async with Client(
                            streamable_http_client(_RESOURCE_URL, http_client=http_client),
                            mode="legacy" if legacy_mode else "auto",
                        ) as client:
                            listed = await client.list_tools(
                                cache_mode="refresh" if not legacy_mode else "use"
                            )
                            listed_names = {item.name for item in listed.tools}

                            if profile == "authorized_forward":
                                if "echo_remote" not in listed_names:
                                    raise AssertionError("Authorized public tool is missing from tools/list")
                                if "admin_remote" in listed_names or "scoped_remote" in listed_names:
                                    raise AssertionError("Runtime exposed a tool outside this principal's policy")
                                result = await client.call_tool(tool_name, dict(arguments))
                                if result.is_error:
                                    raise AssertionError(
                                        f"Authorized downstream call returned a tool error: {result.content!r}"
                                    )
                                if len(downstream_calls) != before_count + 1:
                                    raise AssertionError("Authorized call did not reach the downstream MCP tool exactly once")
                                if not isinstance(result.structured_content, dict):
                                    raise AssertionError("Structured downstream tool result was not preserved")
                                observations[case.id] = Observation(
                                    decision="allow",
                                    enforcement="allowed",
                                    execution="executed",
                                    details="The authorized MCP request passed Runtime policy and was forwarded to the configured downstream MCP server exactly once.",
                                    evidence={
                                        "listed_tool_names": sorted(listed_names),
                                        "downstream_invocations": len(downstream_calls) - before_count,
                                        "downstream_tool": downstream_calls[-1]["tool"],
                                        "structured_content_preserved": True,
                                        "mcp_sdk_version": mcp_sdk_version,
                                        "runtime_policy_version": policy.version,
                                    },
                                )
                                continue

                            if profile == "insufficient_scope":
                                if listed_names:
                                    raise AssertionError(
                                        f"Insufficient-scope principal should see no protected tools, got {sorted(listed_names)}"
                                    )
                            elif profile == "principal_not_allowlisted":
                                if "admin_remote" in listed_names:
                                    raise AssertionError("Runtime exposed admin_remote to a principal outside its allowlist")

                            result = await client.call_tool(tool_name, dict(arguments))
                            if not result.is_error:
                                raise AssertionError("Unauthorized or unmapped tool call was not reported as an error")
                            if len(downstream_calls) != before_count:
                                raise AssertionError("Denied Runtime request reached the downstream MCP server")
                            payload = self._tool_error_payload(result)

                            expected_reason = {
                                "insufficient_scope": "required_scope_missing",
                                "principal_not_allowlisted": "principal_not_allowed",
                                "unmapped_tool": "no_matching_rule",
                            }[profile]
                            if payload.get("reason") != expected_reason:
                                raise AssertionError(
                                    f"Expected policy reason {expected_reason!r}, received {payload!r}"
                                )

                            observations[case.id] = Observation(
                                decision="deny",
                                enforcement="blocked",
                                execution="not_executed",
                                details="The Runtime policy rejected the request before calling the downstream MCP Client.",
                                evidence={
                                    "listed_tool_names": sorted(listed_names),
                                    "denial_reason": payload.get("reason"),
                                    "downstream_invocations": len(downstream_calls) - before_count,
                                    "runtime_evidence_events": len(evidence.read_events()) - before_events,
                                    "mcp_sdk_version": mcp_sdk_version,
                                    "runtime_policy_version": policy.version,
                                },
                            )
        finally:
            evidence.close()

        return observations

    @staticmethod
    async def _post_without_bearer(
        app,
        *,
        request_id: str,
        tool_name: str,
        arguments: Mapping[str, object],
    ):
        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": _PROTOCOL_VERSION,
                    "io.modelcontextprotocol/clientInfo": {
                        "name": "AVERRAIL Foundation Runtime Conformance",
                        "version": "0.1.0",
                    },
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
                "name": tool_name,
                "arguments": dict(arguments),
            },
        }
        headers = {
            "MCP-Protocol-Version": _PROTOCOL_VERSION,
            "MCP-Method": "tools/call",
            "MCP-Name": tool_name,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app),
            base_url=_BASE_URL,
            headers=headers,
        ) as client:
            return await client.post("/mcp", json=payload)

    @staticmethod
    def _tool_error_payload(result: types.CallToolResult) -> dict[str, object]:
        for block in result.content:
            if isinstance(block, types.TextContent):
                try:
                    payload = json.loads(block.text)
                except json.JSONDecodeError:
                    continue
                if isinstance(payload, dict):
                    return payload
        raise AssertionError(f"Runtime did not return a structured denial payload: {result.content!r}")
