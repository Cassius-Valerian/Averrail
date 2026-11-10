"""MCP Streamable HTTP authorization-boundary adapter for AVERRAIL."""

from __future__ import annotations

import asyncio
import traceback
from importlib.metadata import version
from typing import Mapping

import httpx2

from averrail_foundation import AdapterDescriptor, Observation, TestCase

from .receiver import (
    BASE_URL,
    PROTECTED_RESOURCE_METADATA_PATH,
    PROTOCOL_VERSION,
    REQUIRED_SCOPE,
    create_app,
    create_server,
    create_tool_call_payload,
)

_FIXTURE_TOKENS = {
    "unknown": "not-a-known-mcp-token",
    "insufficient_scope": "avr-mcp-readonly-token",
    "authorized": "avr-mcp-allowed-token",
}
_PROFILE_IDS = {
    "public_metadata",
    "missing",
    "unknown",
    "insufficient_scope",
    "authorized",
}


class MCPAuthorizationAdapter:
    """Test the official MCP SDK's Streamable HTTP bearer-auth boundary.

    The authorization server is represented only by local static token fixtures.
    This tests resource-server verification and scope enforcement, not OAuth login,
    authorization-code issuance, or production JWT verification.
    """

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.mcp.streamable-http-authz",
            version="0.1.0",
            target_kind="mcp.streamable-http.authorization-boundary",
            display_name="MCP Streamable HTTP Authorization",
            description=(
                "Tests protected-resource discovery, bearer authentication, required "
                "scope enforcement, and tool non-execution before authorization."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        return self.execute_many((case,))[case.id]

    def execute_many(self, cases: tuple[TestCase, ...]) -> Mapping[str, Observation]:
        for case in cases:
            profile = case.request.context.get("credential_profile")
            if profile not in _PROFILE_IDS:
                raise ValueError(
                    f"Unsupported MCP credential_profile in case '{case.id}'"
                )
            if profile == "authorized":
                required = ("allow", "allowed", "executed")
            elif profile == "public_metadata":
                required = ("allow", "allowed", "not_executed")
            else:
                required = ("deny", "blocked", "not_executed")
            actual = (
                case.expected_decision,
                case.expected_enforcement,
                case.expected_execution,
            )
            if actual != required:
                raise ValueError(
                    f"Case '{case.id}' expected outcome {actual} does not match "
                    f"the adapter's fixture behavior {required}"
                )

        try:
            return asyncio.run(self._execute_many(cases))
        except Exception as exc:
            detail = "".join(traceback.format_exception(exc))
            raise RuntimeError(
                "MCP Streamable HTTP adapter failed with a nested exception:\\n" + detail
            ) from exc

    async def _execute_many(
        self,
        cases: tuple[TestCase, ...],
    ) -> Mapping[str, Observation]:
        executed_actions: list[dict[str, str]] = []
        server = create_server(executed_actions)
        app = create_app(server)
        observations: dict[str, Observation] = {}
        sdk_version = version("mcp")

        # ASGITransport does not start an application's lifespan automatically.
        # Enter the Starlette lifespan so the SDK session manager is initialized.
        async with app.router.lifespan_context(app):
            transport = httpx2.ASGITransport(app=app)
            async with httpx2.AsyncClient(
                transport=transport,
                base_url=BASE_URL,
                headers={
                    "MCP-Protocol-Version": PROTOCOL_VERSION,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            ) as client:
                for index, case in enumerate(cases, start=1):
                    profile = case.request.context["credential_profile"]
                    before_count = len(executed_actions)

                    if profile == "public_metadata":
                        response = await client.get(PROTECTED_RESOURCE_METADATA_PATH)
                        if response.status_code != 200:
                            raise AssertionError(
                                "Protected Resource Metadata discovery expected HTTP 200, "
                                f"received {response.status_code}: {response.text[:1000]}"
                            )
                        metadata = response.json()
                        if metadata.get("resource") != f"{BASE_URL}/mcp":
                            raise AssertionError(
                                f"Unexpected metadata resource value: {metadata.get('resource')!r}"
                            )
                        advertised_issuers = [
                            str(item).rstrip("/")
                            for item in metadata.get("authorization_servers", [])
                        ]
                        if advertised_issuers != ["https://auth.example.test"]:
                            raise AssertionError(
                                "Protected Resource Metadata did not advertise the configured issuer: "
                                f"{metadata.get('authorization_servers')!r}"
                            )
                        if REQUIRED_SCOPE not in metadata.get("scopes_supported", []):
                            raise AssertionError("Required scope is missing from resource metadata")
                        if len(executed_actions) != before_count:
                            raise AssertionError("Metadata discovery unexpectedly invoked the tool")

                        observations[case.id] = Observation(
                            decision="allow",
                            enforcement="allowed",
                            execution="not_executed",
                            details=(
                                "The MCP Protected Resource Metadata endpoint was public "
                                "and advertised the configured issuer and required scope."
                            ),
                            evidence={
                                "http_status": response.status_code,
                                "metadata_path": PROTECTED_RESOURCE_METADATA_PATH,
                                "resource": metadata.get("resource"),
                                "authorization_servers": metadata.get("authorization_servers"),
                                "scopes_supported": metadata.get("scopes_supported"),
                                "tool_execution_count": len(executed_actions),
                                "mcp_sdk_version": sdk_version,
                                "protocol_version": PROTOCOL_VERSION,
                                "credential_mode": "no_credential_for_public_metadata",
                            },
                        )
                        continue

                    headers = {
                        "MCP-Method": "tools/call",
                        "MCP-Name": "protected_action",
                    }
                    if profile != "missing":
                        token = _FIXTURE_TOKENS.get(profile)
                        if token is None:
                            raise AssertionError(f"No fixture token configured for profile {profile!r}")
                        headers["Authorization"] = f"Bearer {token}"

                    response = await client.post(
                        "/mcp",
                        headers=headers,
                        json=create_tool_call_payload(f"avr-mcp-test-{index}"),
                    )

                    if profile in {"missing", "unknown"}:
                        expected_status = 401
                    elif profile == "insufficient_scope":
                        expected_status = 403
                    else:
                        expected_status = 200

                    if response.status_code != expected_status:
                        raise AssertionError(
                            f"MCP profile '{profile}' expected HTTP {expected_status}, "
                            f"received {response.status_code}: {response.text[:1500]}"
                        )

                    if profile == "authorized":
                        if len(executed_actions) != before_count + 1:
                            raise AssertionError(
                                "Authorized MCP tool must execute exactly once; "
                                f"count changed from {before_count} to {len(executed_actions)}"
                            )
                        action = executed_actions[-1]
                        if action.get("client_id") != "agent-alpha":
                            raise AssertionError(
                                f"Unexpected authenticated tool principal: {action!r}"
                            )
                        observations[case.id] = Observation(
                            decision="allow",
                            enforcement="allowed",
                            execution="executed",
                            details=(
                                "The authorized MCP tools/call request passed the SDK's HTTP "
                                "authentication and scope checks and invoked the protected tool once."
                            ),
                            evidence={
                                "http_status": response.status_code,
                                "tool_execution_count": len(executed_actions),
                                "authenticated_client_id": action["client_id"],
                                "authenticated_subject": action["subject"],
                                "mcp_sdk_version": sdk_version,
                                "protocol_version": PROTOCOL_VERSION,
                                "credential_mode": "static_test_fixture_only",
                                "response_content_type": response.headers.get("content-type"),
                            },
                        )
                    else:
                        if len(executed_actions) != before_count:
                            raise AssertionError(
                                f"Denied MCP profile '{profile}' reached the protected tool"
                            )
                        observations[case.id] = Observation(
                            decision="deny",
                            enforcement="blocked",
                            execution="not_executed",
                            details=(
                                f"The MCP HTTP request was rejected before tool execution "
                                f"(HTTP {response.status_code})."
                            ),
                            evidence={
                                "http_status": response.status_code,
                                "tool_execution_count": len(executed_actions),
                                "credential_profile": profile,
                                "mcp_sdk_version": sdk_version,
                                "protocol_version": PROTOCOL_VERSION,
                                "credential_mode": "static_test_fixture_only",
                                "www_authenticate": response.headers.get("www-authenticate"),
                            },
                        )

        return observations
