"""Configured MCP-to-MCP connector for the AVERRAIL Runtime.

Targets and tool mappings are provisioned by the Runtime operator. Agent
requests may select a public tool alias, but never a downstream URL or route.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import ipaddress
import re
from types import MappingProxyType
from typing import Any, AsyncIterator, Mapping
from urllib.parse import urlsplit

import httpx2
from mcp import Client, types
from mcp.client.streamable_http import streamable_http_client


_ROUTE_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}$")
_TOOL_NAME = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}$")
_BLOCKED_HEADERS = {
    "host",
    "content-length",
    "connection",
    "transfer-encoding",
    "content-type",
    "accept",
    "mcp-session-id",
    "mcp-protocol-version",
    "mcp-method",
    "mcp-name",
}


def _validate_target(target: Any) -> None:
    """Validate URL-based targets; in-process SDK server objects are trusted config."""
    if not isinstance(target, str):
        return
    parsed = urlsplit(target)
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("MCP route URLs must not contain user information")
    if parsed.query or parsed.fragment:
        raise ValueError("MCP route URLs must not contain a query or fragment")
    if not parsed.hostname or not parsed.path:
        raise ValueError("MCP route target must be an absolute MCP endpoint URL")
    if parsed.scheme == "https":
        return
    if parsed.scheme != "http":
        raise ValueError("MCP route URLs must use HTTPS (or loopback HTTP for local development)")
    host = parsed.hostname.lower()
    if host == "localhost":
        return
    try:
        if ipaddress.ip_address(host).is_loopback:
            return
    except ValueError:
        pass
    raise ValueError("Plain HTTP MCP routes are restricted to loopback addresses")


@dataclass(frozen=True, slots=True)
class MCPRoute:
    """Operator-configured downstream MCP server and explicit public tool map.

    exposed_tools maps an AVERRAIL-visible tool name to its upstream MCP tool
    name. Headers are held only in memory and excluded from repr; do not log
    them or place secrets in source control.
    """

    route_id: str
    target: Any
    exposed_tools: Mapping[str, str]
    headers: Mapping[str, str] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not _ROUTE_ID.fullmatch(self.route_id):
            raise ValueError("route_id must use 1-32 letters, digits, underscores, or hyphens")
        _validate_target(self.target)

        tools = dict(self.exposed_tools)
        if not tools or len(tools) > 64:
            raise ValueError("each MCP route must expose between 1 and 64 explicitly mapped tools")
        for public_name, upstream_name in tools.items():
            if not _TOOL_NAME.fullmatch(public_name):
                raise ValueError(f"invalid AVERRAIL public tool name: {public_name!r}")
            if not _TOOL_NAME.fullmatch(upstream_name):
                raise ValueError(f"invalid upstream MCP tool name: {upstream_name!r}")

        safe_headers: dict[str, str] = {}
        for name, value in dict(self.headers).items():
            lowered = name.lower()
            if not name or lowered in _BLOCKED_HEADERS:
                raise ValueError(f"header {name!r} is managed by the MCP transport and cannot be overridden")
            if not re.fullmatch(r"[A-Za-z0-9-]{1,64}", name):
                raise ValueError("invalid downstream HTTP header name")
            if not isinstance(value, str) or "\r" in value or "\n" in value:
                raise ValueError("downstream HTTP header values must be single-line strings")
            safe_headers[name] = value

        object.__setattr__(self, "exposed_tools", MappingProxyType(tools))
        object.__setattr__(self, "headers", MappingProxyType(safe_headers))


@asynccontextmanager
async def _connected_client(route: MCPRoute) -> AsyncIterator[Client]:
    """Connect using official MCP SDK transports and close owned HTTP resources."""
    if isinstance(route.target, str):
        async with httpx2.AsyncClient(
            headers=dict(route.headers),
            timeout=httpx2.Timeout(30.0, connect=5.0),
        ) as http_client:
            transport = streamable_http_client(route.target, http_client=http_client)
            async with Client(transport) as client:
                yield client
    else:
        if route.headers:
            raise ValueError("custom HTTP headers are supported only for URL-based MCP routes")
        async with Client(route.target) as client:
            yield client


class MCPRemoteConnector:
    """MCP ExecutionConnector that forwards only operator-mapped downstream tools."""

    def __init__(self, routes: tuple[MCPRoute, ...] | list[MCPRoute]) -> None:
        if not routes or len(routes) > 16:
            raise ValueError("configure between 1 and 16 downstream MCP routes")
        route_map: dict[str, MCPRoute] = {}
        tool_map: dict[str, tuple[MCPRoute, str]] = {}
        for route in routes:
            if route.route_id in route_map:
                raise ValueError(f"duplicate MCP route_id: {route.route_id}")
            route_map[route.route_id] = route
            for public_name, upstream_name in route.exposed_tools.items():
                if public_name in tool_map:
                    raise ValueError(f"duplicate AVERRAIL exposed tool name: {public_name}")
                tool_map[public_name] = (route, upstream_name)
        if len(tool_map) > 128:
            raise ValueError("Runtime supports at most 128 exposed MCP tools in v0.1")
        self._routes = MappingProxyType(route_map)
        self._tool_map = MappingProxyType(tool_map)

    @property
    def exposed_tool_names(self) -> frozenset[str]:
        return frozenset(self._tool_map)

    async def list_exposed_tools(self) -> list[types.Tool]:
        """Discover schemas upstream, but expose only the explicit operator allowlist."""
        exposed: list[types.Tool] = []
        for route in self._routes.values():
            async with _connected_client(route) as client:
                upstream_by_name: dict[str, types.Tool] = {}
                cursor: str | None = None
                for _ in range(16):
                    page = await client.list_tools(cursor=cursor, cache_mode="refresh")
                    upstream_by_name.update({tool.name: tool for tool in page.tools})
                    cursor = page.next_cursor
                    if cursor is None:
                        break
                else:
                    raise RuntimeError("downstream MCP tool listing exceeded the page limit")

                for public_name, upstream_name in route.exposed_tools.items():
                    upstream_tool = upstream_by_name.get(upstream_name)
                    if upstream_tool is None:
                        continue
                    upstream_description = upstream_tool.description or "No upstream description supplied."
                    description = (
                        f"Forwarded by AVERRAIL route '{route.route_id}'. "
                        "Upstream tool documentation follows and is not an authorization policy.\n\n"
                        f"{upstream_description}"
                    )
                    exposed.append(
                        upstream_tool.model_copy(
                            update={
                                "name": public_name,
                                "description": description,
                            }
                        )
                    )
        return exposed

    async def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> types.CallToolResult:
        """Forward a single call to its statically configured downstream MCP tool."""
        mapping = self._tool_map.get(tool_name)
        if mapping is None:
            raise KeyError("tool is not in the AVERRAIL downstream route allowlist")
        route, upstream_name = mapping
        async with _connected_client(route) as client:
            return await client.call_tool(upstream_name, dict(arguments))
