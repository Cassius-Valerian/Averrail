# AVERRAIL Runtime v0.2

**Status: experimental local execution-gateway and MCP proxy preview.**

Runtime v0.2 adds two ingress modes:

1. A single explicit gateway tool for local FunctionConnector integrations.
2. A transparent MCP-to-MCP proxy mode that discovers only operator-mapped downstream tools and forwards calls over the official MCP Python SDK.

The Runtime remains a separate package from the Foundation SDK.

## MCP-to-MCP proxy

Configure each downstream server in code using MCPRoute:

- route ID;
- target URL or an in-process MCP server object for tests;
- explicit mapping from AVERRAIL-visible tool names to upstream MCP tool names;
- optional server-side HTTP headers for downstream authentication.

The Agent sends only the AVERRAIL-visible tool name and arguments. It cannot supply a destination URL, route ID, upstream tool name, or downstream authentication header.

For each authenticated tools/list request, AVERRAIL discovers the configured upstream tools, includes only the explicit route allowlist, and filters the result by the principal's configured policy scopes and principal allowlist. Every tools/call request is independently evaluated again by the deterministic Policy Engine before the downstream MCP client is invoked.

Tool descriptions and schemas are retrieved from the upstream server. AVERRAIL rewrites the visible tool name to the configured public alias and labels the description as upstream documentation, not an authorization policy.

## Route configuration example

    from averrail_runtime.mcp_connector import MCPRemoteConnector, MCPRoute

    # For production, use a fixed HTTPS MCP endpoint and keep auth headers
    # in local secret configuration. Never accept route URLs from an Agent.
    connector = MCPRemoteConnector(
        routes=(
            MCPRoute(
                route_id="research",
                target="https://mcp.example.org/mcp",
                exposed_tools={
                    "research_search": "search",
                    "research_fetch": "fetch",
                },
                headers={"Authorization": "<locally-provisioned-secret>"},
            ),
        )
    )

Pass this connector to ExecutionGateway. Configure ToolRule entries using the public aliases (research_search and research_fetch), not upstream tool names.

## Destination restrictions

- HTTPS is required for non-local URL targets.
- Plain HTTP is accepted only for loopback addresses during local development.
- URLs cannot contain userinfo, query strings, or fragments.
- Downstream routes and tool mappings are operator configuration, never request parameters.
- The connector exposes only the explicitly mapped upstream tools.
- Custom downstream headers are stored in memory and excluded from route repr; do not log them or commit credentials.
- Downstream MCP servers and their tool descriptions are untrusted inputs. Policy decisions are made locally by AVERRAIL.

## Foundation self-conformance

AVERRAIL now has a dedicated Foundation Test Pack at integrations/runtime_mcp_proxy/test-pack.json. Its Adapter uses an in-process downstream MCP Server and tests:
- authorized tool discovery and exactly one downstream execution;
- insufficient scope;
- principal allowlist mismatch;
- unmapped tool;
- missing bearer credential.

Run the pack through the same Foundation Runner used for the other integrations:

    PYTHONPATH=runtime:sdk:. python -m averrail_foundation validate integrations/runtime_mcp_proxy/test-pack.json
    PYTHONPATH=runtime:sdk:. python -m averrail_foundation run \
      integrations/runtime_mcp_proxy/test-pack.json \
      --adapter integrations.runtime_mcp_proxy.adapter:RuntimeMCPProxyConformanceAdapter \
      --output reports/runtime-mcp-proxy.json

The pack is data-only. The Adapter is trusted executable local Python code selected explicitly on the command line.

## Existing local gateway mode

When using FunctionConnector, the Runtime continues to expose one MCP tool named averrail_execute. This mode is useful for tightly controlled local handlers and demonstrations.

## Unified evidence export

Runtime audit events can be exported in memory using the shared v0.1 envelope contract:

~~~python
envelopes = evidence_store.read_evidence_envelopes()
~~~

Each lifecycle event is a separate `runtime_event` record. Events written for one gateway call share the same `correlation.execution_id`, while each event keeps its own event ID and sequence number. Older SQLite databases are migrated automatically; legacy rows without correlation data are treated as independent one-event groups.

The export includes normalized decision, enforcement, execution, and postcondition fields, plus source, policy, request-hash, and event provenance. It does not include raw tool arguments, bearer tokens, or connector outputs. A failed connector call is represented as execution `unknown`, not `not_executed`, because the downstream operation may have caused a side effect before raising an exception or losing its response.

The shared schema is `schemas/evidence-envelope-v0.1.schema.json`. SHA-256 values are integrity references only; the envelopes are not signed attestations or security certifications.

## Current security limits

- The Runtime ingress is loopback-only.
- Local Agent credentials are supplied by the embedding process; there is no OAuth login or production JWT verifier.
- The proxy uses fixed operator-configured destinations. It is not a general arbitrary-URL proxy.
- Approval grants are local and single-use, but Runtime v0.2 does not yet include a user-facing approval interface.
- Approval-required proxy calls fail closed until a complete user approval interaction is connected.
- The downstream MCP server remains responsible for its own identity and authentication requirements; AVERRAIL's policy does not replace downstream authentication.
- If an Agent can call the downstream server directly with its own credentials, it may bypass AVERRAIL. A production deployment must keep downstream credentials inside the Runtime and route protected calls through the proxy.
- This is not a wallet signer, transaction broadcaster, mainnet execution service, A2A trust network, hosted service, Hub, or commercial license system.

A successful conformance test proves only the named Runtime build and configuration under the tested conditions. It is not a security audit or universal certification.
