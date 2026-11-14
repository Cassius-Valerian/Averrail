"""ERC-7715 provider bridge guarded by AVERRAIL's local ExecutionGateway.

Only four ERC-7715 provider methods are exposed. Policy evaluation and any
request-bound one-use approval happen before the provider is invoked.
"""
from __future__ import annotations

import inspect
from typing import Any, Mapping, Protocol

from .gateway import ExecutionGateway
from .models import AgentPrincipal, GatewayResult, ToolRule


ERC7715_PROVIDER_METHODS = frozenset({
    "wallet_getSupportedExecutionPermissions",
    "wallet_requestExecutionPermissions",
    "wallet_getGrantedExecutionPermissions",
    "wallet_revokeExecutionPermission",
})


class ERC7715Provider(Protocol):
    def request(self, method: str, params: Any = None) -> Any:
        """Send one allowlisted provider request."""


def erc7715_provider_rules() -> tuple[ToolRule, ...]:
    """Return least-surprise starter rules for the four ERC-7715 methods.

    Callers should bind these scopes to principals only after establishing
    identity through a trusted local authentication boundary.
    """
    return (
        ToolRule(
            "wallet_getSupportedExecutionPermissions",
            required_scopes=frozenset({"wallet:permissions:read"}),
        ),
        ToolRule(
            "wallet_getGrantedExecutionPermissions",
            required_scopes=frozenset({"wallet:permissions:read"}),
        ),
        ToolRule(
            "wallet_requestExecutionPermissions",
            required_scopes=frozenset({"wallet:permissions:request"}),
            approval_required=True,
        ),
        ToolRule(
            "wallet_revokeExecutionPermission",
            required_scopes=frozenset({"wallet:permissions:revoke"}),
        ),
    )


class ERC7715ProviderConnector:
    """Explicit connector from Runtime tool names to an injected provider."""

    def __init__(self, provider: ERC7715Provider) -> None:
        self.provider = provider

    async def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Any:
        if tool_name not in ERC7715_PROVIDER_METHODS:
            raise KeyError(f"unsupported ERC-7715 provider method: {tool_name}")
        if not isinstance(arguments, Mapping) or set(arguments) != {"params"}:
            raise ValueError("provider connector expects exactly one 'params' field")
        result = self.provider.request(tool_name, arguments["params"])
        if inspect.isawaitable(result):
            return await result
        return result


class ERC7715PermissionBridge:
    """Bind an authenticated principal to an ERC-7715 provider gateway.

    The caller must establish the AgentPrincipal out-of-band. The Agent cannot
    choose or replace the principal through the request parameters.
    """

    def __init__(
        self,
        *,
        gateway: ExecutionGateway,
        principal: AgentPrincipal,
    ) -> None:
        self.gateway = gateway
        self.principal = principal

    async def request(
        self,
        method: str,
        params: Any = None,
        *,
        approval_token: str | None = None,
    ) -> GatewayResult:
        """Return a GatewayResult; denied or pending calls never reach provider."""
        return await self.gateway.execute(
            principal=self.principal,
            tool_name=method,
            arguments={"params": params},
            approval_token=approval_token,
        )
