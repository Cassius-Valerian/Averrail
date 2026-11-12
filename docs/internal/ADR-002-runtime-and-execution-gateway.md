# ADR-002: Local Runtime and MCP Execution Gateway

- **Status:** Accepted for implementation; v0.2 proxy scope
- **Date:** 2026-11-11
- **Parent baseline:** Foundation SDK v0.1

## Context

AVERRAIL has an experimental Conformance Foundation: declarative Test Packs, explicit local Adapters, a shared Runner and evidence report, and test integrations for MetaMask AllowedTargetsEnforcer, Safe AllowanceModule, MCP Streamable HTTP authorization, and A2A receiver authorization.

These components test permission behavior. They do not provide a live policy decision point (PDP) or policy enforcement point (PEP). The Foundation Runner must not be repurposed as a request-time execution engine.

## Decision

Build a local-first Runtime as a separate package and release surface.

Runtime v0.1 introduced:
- a local MCP Streamable HTTP gateway;
- deterministic deny-by-default policy;
- local identity mapping;
- request-bound one-use approvals;
- SQLite evidence;
- an explicit ExecutionConnector interface.

Runtime v0.2 adds a real MCP-to-MCP proxy:
- downstream MCP targets are configured by the Runtime operator;
- each route has an explicit public-tool-to-upstream-tool allowlist;
- downstream tool schemas are discovered through the official MCP Python SDK Client;
- the proxy rewrites upstream tool names to operator-chosen public aliases;
- only tools that match the caller's configured principal and scope policy are returned by tools/list;
- every tools/call still passes through PolicyEngine and ExecutionGateway before the downstream MCP Client is invoked;
- downstream CallToolResult content and structured results are preserved for the calling Agent.

The Agent never supplies a URL, route, upstream tool name, or downstream authentication header.

The Runtime is also tested by the existing Foundation SDK through a dedicated Adapter and Test Pack. The Foundation contract itself is unchanged. This keeps test authoring/execution separate from production request handling while allowing AVERRAIL to test its own PEP through the same evidence pipeline used for external integrations.

Runtime also includes an experimental ERC-7715 provider bridge. It exposes only
four wallet permission JSON-RPC methods through the same ExecutionGateway. Read,
request, and revoke permissions have separate scopes; permission requests require
a request-bound one-use approval token. The injected provider is called only after
the policy and approval path succeeds. The bridge is tested with an in-memory
provider fixture and is not a browser-wallet connector or transaction executor.

## Security invariants

- **PEP before side effect:** downstream MCP Client calls happen only after policy evaluation and any required approval.
- **Fail closed:** missing rules, malformed requests, unknown credentials, missing scopes, invalid approvals, or policy errors do not invoke the connector.
- **Fixed destinations:** MCP route destinations and public/upstream tool mappings are operator configuration, not Agent input.
- **Provider isolation:** ERC-7715 provider handles stay inside the Runtime connector; exposing a parallel direct path to an Agent bypasses the gateway.
- **Destination transport:** HTTPS is required for non-loopback URL routes. HTTP is restricted to loopback for local development. URLs containing userinfo, queries, or fragments are rejected.
- **Tool allowlist:** tools not explicitly mapped by an MCPRoute are never listed or called by the proxy.
- **Per-principal discovery:** tools/list filters against the principal's allowlist and required scopes. This is a presentation filter only; calls are always re-authorized.
- **Approval binding:** approval is bound to exact principal, tool, canonical arguments, and policy version; one use only.
- **Evidence before execution:** decision and dispatch-start events are committed before a downstream call.
- **No credential or argument logging:** evidence stores request digests and bounded metadata, not raw bearer tokens, downstream headers, or raw tool arguments.
- **Trusted connector configuration:** route configuration and downstream credentials are local operator-controlled inputs.

## Component ownership

| Boundary | Responsibility |
|---|---|
| Foundation Test Pack / Test Adapter | Exercise a real permission boundary reproducibly |
| Runtime Policy Engine | Deterministic allow/deny/approval decision |
| MCP authentication middleware | Establish the authenticated local Agent principal |
| Approval Manager | Validate and consume a local one-use approval |
| Execution Gateway | Enforce the decision before any connector dispatch |
| MCPRemoteConnector | Discover and forward only operator-mapped downstream MCP tools |
| ERC7715PermissionBridge | Route four ERC-7715 provider calls through policy and request-bound approval |
| SQLite Evidence Store | Record decisions and observed dispatch outcomes |

## Explicit non-goals

- production OAuth authorization server, JWT issuer, remote token introspection, or multi-tenant identity registry;
- arbitrary-URL proxying or Agent-controlled routing;
- untrusted adapter sandboxing;
- wallet custody, private-key management, transaction signing or broadcasting;
- browser-wallet connection, wallet UI, or production provider discovery;
- A2A delegation protocol or cross-Agent trust network;
- hosted service, Hub, or commercial licensing service;
- transparent proxying of MCP resources or prompts in v0.2.

## Validation gates

- only configured upstream tools are discoverable;
- tools/list returns only tools permitted for the authenticated principal;
- direct calls to hidden tools are denied before downstream dispatch;
- allowed calls preserve downstream tool content and execute through the configured MCP target;
- missing/unknown credentials are rejected before tool handlers;
- non-loopback plain HTTP and URL userinfo are rejected at route construction;
- connector failure is recorded as a failure, and raw credentials/arguments are excluded from evidence;
- the Runtime's own Test Pack passes through Foundation SDK, asserting one authorized downstream execution and zero downstream executions for the denial cases;
- the ERC-7715 bridge denies missing scope, unknown methods, missing/replayed approvals, and altered approval parameters before provider dispatch;
- the ERC-7715 bridge allows a request only once after the trusted local approval path, and evidence stores no raw permission parameters.

Runtime v0.2 is an experimental local MCP proxy and execution gateway, not a general-purpose Runtime certification. Independent reproduction and review remain required.
