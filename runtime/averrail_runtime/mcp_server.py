"""Loopback-only MCP Streamable HTTP ingress for the local Runtime."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import ipaddress
import json
from typing import Any, Iterable
from urllib.parse import urlsplit

from pydantic import AnyHttpUrl

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer

from .gateway import ExecutionGateway
from .models import AgentPrincipal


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


def create_mcp_app(
    *,
    gateway: ExecutionGateway,
    credentials: Iterable[LocalAgentCredential],
    resource_url: str = "http://127.0.0.1:8765/mcp",
    issuer_url: str = "https://local.averrail.invalid",
    host: str = "127.0.0.1",
):
    """Create an authenticated MCP app that exposes only the AVERRAIL gateway tool.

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
    server = MCPServer(
        name="AVERRAIL Local Runtime",
        version="0.1.0",
        instructions=(
            "Protected tool calls must be sent through averrail_execute. "
            "The Runtime applies local deterministic policy before connector dispatch."
        ),
        token_verifier=verifier,
        auth=AuthSettings(
            issuer_url=AnyHttpUrl(issuer_url),
            resource_server_url=AnyHttpUrl(resource_url),
            required_scopes=[],
            validate_token_resource=True,
        ),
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
            # The SDK authentication middleware should reject this before dispatch.
            return json.dumps({"status": "denied", "reason": "authenticated_principal_missing"})
        principal = AgentPrincipal(
            subject=access_token.subject or access_token.client_id,
            scopes=frozenset(access_token.scopes),
            credential_id=access_token.client_id,
        )
        result = await gateway.execute(
            principal=principal,
            tool_name=tool_name,
            arguments=arguments,
            approval_token=approval_token,
        )
        return json.dumps(result.to_dict(), ensure_ascii=False, default=str)

    return server.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        host=host,
    )
