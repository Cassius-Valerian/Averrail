"""Local MCP Streamable HTTP receiver for AVERRAIL adapter tests.

Static credentials and the in-memory action are test fixtures only. This
receiver is intentionally not suitable for deployment.
"""

from __future__ import annotations

from pydantic import AnyHttpUrl

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer

REQUIRED_SCOPE = "protected-action:execute"
PROTOCOL_VERSION = "2026-07-28"
BASE_URL = "http://127.0.0.1:8000"
RESOURCE_SERVER_URL = f"{BASE_URL}/mcp"
ISSUER_URL = "https://auth.example.test"
PROTECTED_RESOURCE_METADATA_PATH = "/.well-known/oauth-protected-resource/mcp"

TOKEN_FIXTURES: dict[str, AccessToken] = {
    "avr-mcp-allowed-token": AccessToken(
        token="avr-mcp-allowed-token",
        client_id="agent-alpha",
        subject="agent-alpha",
        scopes=[REQUIRED_SCOPE, "agent:discover"],
        resource=RESOURCE_SERVER_URL,
    ),
    "avr-mcp-readonly-token": AccessToken(
        token="avr-mcp-readonly-token",
        client_id="agent-beta",
        subject="agent-beta",
        scopes=["agent:discover"],
        resource=RESOURCE_SERVER_URL,
    ),
}


class FixtureTokenVerifier(TokenVerifier):
    """Recognize only the fixed credentials used by local test cases."""

    async def verify_token(self, token: str) -> AccessToken | None:
        return TOKEN_FIXTURES.get(token)


def create_server(executed_actions: list[dict[str, str]]) -> MCPServer:
    """Create a real MCP SDK HTTP resource server with fixture token validation."""

    server = MCPServer(
        name="AVERRAIL MCP Authorization Receiver",
        version="0.1.0",
        instructions="Local fixture server for permission-boundary conformance tests.",
        token_verifier=FixtureTokenVerifier(),
        auth=AuthSettings(
            issuer_url=AnyHttpUrl(ISSUER_URL),
            resource_server_url=AnyHttpUrl(RESOURCE_SERVER_URL),
            required_scopes=[REQUIRED_SCOPE],
            validate_token_resource=True,
        ),
    )

    @server.tool(name="protected_action")
    async def protected_action() -> str:
        """Record one harmless in-memory event after the HTTP auth boundary passes."""
        access_token = get_access_token()
        if access_token is None:
            return "No authenticated principal was available to the tool."
        executed_actions.append(
            {
                "tool": "protected_action",
                "client_id": access_token.client_id,
                "subject": access_token.subject or "",
            }
        )
        return "Protected MCP test action executed."

    return server


def create_app(server: MCPServer):
    """Build the official SDK's Streamable HTTP ASGI application."""
    return server.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        host="127.0.0.1",
    )


def create_tool_call_payload(request_id: str = "avr-mcp-test-1") -> dict:
    """Build a valid 2026-07-28 tools/call JSON-RPC request."""
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {
            "_meta": {
                "io.modelcontextprotocol/protocolVersion": PROTOCOL_VERSION,
                "io.modelcontextprotocol/clientInfo": {
                    "name": "AVERRAIL Foundation Test",
                    "version": "0.1.0",
                },
                "io.modelcontextprotocol/clientCapabilities": {},
            },
            "name": "protected_action",
            "arguments": {},
        },
    }
