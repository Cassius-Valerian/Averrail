"""Loopback-only MCP Streamable HTTP ingress for the local Runtime."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import inspect
import ipaddress
import json
from typing import Any, Awaitable, Callable, Iterable, Mapping
from urllib.parse import urlsplit

from pydantic import AnyHttpUrl

from mcp import types
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer

from .gateway import ExecutionGateway
from .models import AgentPrincipal

ApprovalHandler = Callable[
    [AgentPrincipal, str, Mapping[str, Any], str],
    str | None | Awaitable[str | None],
]


async def _execute_with_optional_approval(
    *,
    gateway: ExecutionGateway,
    principal: AgentPrincipal,
    tool_name: str,
    arguments: Mapping[str, Any],
    approval_handler: ApprovalHandler | None,
    approval_token: str | None = None,
):
    """Run policy first; optionally ask a trusted host to approve a pending call.

    Keep one request snapshot across the pending decision and approved retry.
    Give the callback a separate copy so callback code cannot rewrite the
    operation that will be retried after it returns an approval token.
    """
    try:
        request_snapshot = deepcopy(dict(arguments))
    except Exception:
        # ExecutionGateway will reject unsupported request values fail-closed.
        request_snapshot = arguments

    result = await gateway.execute(
        principal=principal,
        tool_name=tool_name,
        arguments=request_snapshot,
        approval_token=approval_token,
    )
    if result.status != "approval_required" or approval_handler is None or approval_token:
        return result
    try:
        callback_arguments = deepcopy(dict(request_snapshot))
        token = approval_handler(
            principal,
            tool_name,
            callback_arguments,
            gateway.policy.version,
        )
        if inspect.isawaitable(token):
            token = await token
    except Exception:
        # A failed or unavailable local approval surface must never fail open.
        return result
    if not isinstance(token, str) or not token:
        return result
    return await gateway.execute(
        principal=principal,
        tool_name=tool_name,
        arguments=request_snapshot,
        approval_token=token,
    )

@dataclass(frozen=True, slots=True)
class LocalAgentCredential:
    """Credential provisioned by the local Runtime operator."""

    token: str
    principal_id: str
    scopes: frozenset[str]
    credential_id: str

    def __post_init__(self) -> None:
        if not self.token:
            raise ValueError("credential token must be non-empty")
        if not self.principal_id:
            raise ValueError("principal_id must be non-empty")
        if not self.credential_id:
            raise ValueError("credential_id must be non-empty")


class LocalTokenVerifier(TokenVerifier):
    """Verify locally provisioned bearer tokens without retaining raw tokens."""

    def __init__(
        self,
        credentials: Iterable[LocalAgentCredential],
        *,
        resource_url: str,
    ) -> None:
        self._resource_url = resource_url
        self._credentials: dict[str, LocalAgentCredential] = {}
        for credential in credentials:
            digest = hashlib.sha256(credential.token.encode("utf-8")).hexdigest()
            if digest in self._credentials:
                raise ValueError("duplicate local credential token")
            self._credentials[digest] = credential

    async def verify_token(self, token: str) -> AccessToken | None:
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        credential = self._credentials.get(digest)
        if credential is None:
            return None
        return AccessToken(
            token=token,
            client_id=credential.credential_id,
            subject=credential.principal_id,
            scopes=sorted(credential.scopes),
            resource=self._resource_url,
        )


def _is_loopback_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        if parsed.scheme != "http" or not parsed.hostname:
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        return ipaddress.ip_address(parsed.hostname).is_loopback
    except ValueError:
        return False


def _principal_from_access_token(access_token: AccessToken) -> AgentPrincipal:
    return AgentPrincipal(
        subject=access_token.subject or access_token.client_id,
        scopes=frozenset(access_token.scopes),
        credential_id=access_token.client_id,
    )


def create_mcp_app(
    *,
    gateway: ExecutionGateway,
    credentials: Iterable[LocalAgentCredential],
    resource_url: str = "http://127.0.0.1:8765/mcp",
    issuer_url: str = "https://local.averrail.invalid",
    host: str = "127.0.0.1",
    approval_handler: ApprovalHandler | None = None,
):
    """Create an authenticated MCP app; dynamically proxy tools when configured.

    The caller is responsible for running this Starlette app with an ASGI server.
    The bind host is intentionally limited to loopback in v0.1.
    """
    try:
        bind_is_loopback = ipaddress.ip_address(host).is_loopback
    except ValueError:
        bind_is_loopback = host.lower() == "localhost"
    if not bind_is_loopback:
        raise ValueError("Runtime v0.1 only permits loopback bind hosts")
    if not _is_loopback_url(resource_url):
        raise ValueError("resource_url must be an HTTP URL with a loopback IP address")

    verifier = LocalTokenVerifier(credentials, resource_url=resource_url)
    auth_settings = AuthSettings(
        issuer_url=AnyHttpUrl(issuer_url),
        resource_server_url=AnyHttpUrl(resource_url),
        required_scopes=[],
        validate_token_resource=True,
    )

    # MCPRemoteConnector provides dynamic tools/list and transparent tools/call
    # handlers. Other connector types keep the explicit averrail_execute tool.
    if callable(getattr(gateway.connector, "list_exposed_tools", None)):
        from mcp.server.lowlevel import Server

        async def on_list_tools(_ctx, _params):
            access_token = get_access_token()
            if access_token is None:
                return types.ListToolsResult(tools=[])
            principal = _principal_from_access_token(access_token)
            discovered = await gateway.connector.list_exposed_tools()
            permitted = [
                tool
                for tool in discovered
                if gateway.policy.is_discoverable(principal, tool.name)
            ]
            return types.ListToolsResult(tools=permitted)

        async def on_call_tool(_ctx, params):
            access_token = get_access_token()
            if access_token is None:
                return types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text='{"status":"denied","reason":"principal_missing"}',
                        )
                    ],
                    is_error=True,
                )
            principal = _principal_from_access_token(access_token)
            result = await _execute_with_optional_approval(
                gateway=gateway,
                principal=principal,
                tool_name=params.name,
                arguments=dict(params.arguments or {}),
                approval_handler=approval_handler,
            )
            if result.status == "executed" and isinstance(
                result.output,
                types.CallToolResult,
            ):
                # Preserve downstream content, structured output, and tool-level error state.
                return result.output
            payload = json.dumps(
                {
                    "status": result.status,
                    "decision": result.decision,
                    "reason": result.reason,
                    "executed": result.executed,
                    "request_sha256": result.request_sha256,
                },
                ensure_ascii=False,
            )
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=payload)],
                is_error=result.status != "executed",
            )

        proxy_server = Server(
            "AVERRAIL Local MCP Proxy",
            version="0.2.0",
            instructions=(
                "This server exposes only operator-configured downstream MCP tools. "
                "Every tools/call request is evaluated by AVERRAIL policy before forwarding."
            ),
            on_list_tools=on_list_tools,
            on_call_tool=on_call_tool,
        )
        return proxy_server.streamable_http_app(
            streamable_http_path="/mcp",
            json_response=True,
            stateless_http=True,
            host=host,
            auth=auth_settings,
            token_verifier=verifier,
        )

    server = MCPServer(
        name="AVERRAIL Local Runtime",
        version="0.2.0",
        instructions=(
            "Protected tool calls must be sent through averrail_execute. "
            "The Runtime applies local deterministic policy before connector dispatch."
        ),
        token_verifier=verifier,
        auth=auth_settings,
    )

    @server.tool(name="averrail_execute")
    async def averrail_execute(
        tool_name: str,
        arguments: dict[str, Any],
        approval_token: str | None = None,
    ) -> str:
        """Execute one registered tool only after AVERRAIL policy authorization."""
        access_token = get_access_token()
        if access_token is None:
            return json.dumps(
                {"status": "denied", "reason": "authenticated_principal_missing"}
            )
        result = await _execute_with_optional_approval(
            gateway=gateway,
            principal=_principal_from_access_token(access_token),
            tool_name=tool_name,
            arguments=arguments,
            approval_handler=approval_handler,
            approval_token=approval_token,
        )
        return json.dumps(result.to_dict(), ensure_ascii=False, default=str)

    return server.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        host=host,
    )
