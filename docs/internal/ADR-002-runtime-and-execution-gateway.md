# ADR-002: Local Runtime and MCP Execution Gateway

- **Status:** Accepted for implementation; v0.1 scope
- **Date:** 2026-11-11
- **Parent baseline:** feature/foundation-sdk-v0.1 at 33a531780cbf1681a6d92a9069bbf6c11c55734e

## Context

AVERRAIL already has an experimental Conformance Foundation: declarative Test Packs and a JSON Schema; explicit local Adapter selection; a shared Runner and evidence report; and tested local integrations for MetaMask AllowedTargetsEnforcer, Safe AllowanceModule, MCP Streamable HTTP authorization, and A2A receiver authorization.

These components test permission behavior. They do not provide a live policy decision point (PDP), a live policy enforcement point (PEP), or a general-purpose Runtime. The Foundation Runner must not be repurposed as a request-time execution engine.

The product direction is an open integration ecosystem with AVERRAIL-maintained standards, official implementations, and trust services. The immediate prerequisite is a small, real execution boundary that can be tested by the existing Foundation.

## Decision

Build a local-first Runtime as a separate package and release surface. Its first vertical slice is a loopback-only MCP Streamable HTTP server exposing one gateway tool, averrail_execute. An Agent calls this tool with a downstream tool name and JSON arguments. The Runtime:

1. validates a locally provisioned bearer credential using the official MCP Python SDK resource-server authentication hook;
2. maps the verified token subject and scopes to an AgentPrincipal;
3. normalizes the tool request and evaluates a deterministic, deny-by-default policy;
4. returns an approval-required result without dispatching when a policy requires approval and no valid approval is supplied;
5. atomically consumes a request-bound, expiring, single-use local approval token when required;
6. records the decision before invoking the connector;
7. invokes an explicitly registered ExecutionConnector only after authorization succeeds;
8. records the observed execution outcome in a local SQLite evidence store.

The Runtime is deliberately separate from averrail_foundation. Foundation Adapter implementations test real targets; Runtime ExecutionConnector implementations perform operations after authorization. The two interfaces must not be conflated.

## v0.1 implementation boundary

Included:

- deterministic rules keyed by exact tool name;
- principal allowlists and required scopes;
- deny-by-default behavior for unconfigured tools;
- bounded JSON arguments and canonical request fingerprints;
- explicit user-approved grant issuance through a trusted local call to issue_after_user_confirmation;
- in-memory, single-use approvals bound to subject, tool, arguments, and policy version;
- SQLite append-only evidence events which exclude raw arguments and bearer credentials;
- MCP Streamable HTTP ingress bound to loopback;
- local credentials provided by the embedding process, hashed in memory by the verifier;
- harmless in-process connector support for tests and local demonstrations;
- tests proving that denied and unauthenticated calls do not reach a downstream handler.

## Explicit non-goals

This implementation is not:

- a transparent proxy that automatically discovers or mirrors every downstream MCP tool;
- a production OAuth authorization server, JWT issuer, remote token introspector, or multi-tenant identity registry;
- a wallet, private-key manager, transaction signer, transaction broadcaster, or mainnet execution service;
- an A2A delegation protocol or cross-Agent trust network;
- a sandbox for untrusted Python adapters;
- a remote hosted service;
- a licensing system or Hub.

The v0.1 MCP server exposes one gateway tool. The downstream connector is an explicit application-supplied interface. The included function connector is for controlled local targets and tests; it is not an arbitrary remote MCP connector.

## Security invariants

- **PEP before side effect:** the connector is called only after a successful policy decision and any required approval consumption.
- **Fail closed:** missing rules, malformed requests, unknown credentials, missing scopes, invalid/expired/replayed approvals, or policy errors cannot invoke the connector.
- **Approval binding:** approval is bound to the exact principal, tool, canonical arguments, and policy version.
- **One use:** a grant can authorize no more than one dispatch.
- **Evidence before execution:** the allow decision and execution-start event are committed before connector invocation.
- **No credential or argument logging:** evidence stores only a digest and bounded metadata, not bearer tokens or raw tool arguments.
- **Local-only listener:** the MCP app rejects non-loopback bind hosts in v0.1.
- **Trusted connector code:** connectors are executable local code and must be reviewed by the Runtime operator.

## Architecture and ownership

| Boundary | Owner | Responsibility |
|---|---|---|
| Test Pack / Test Adapter | Foundation SDK | Reproducibly exercise a permission boundary |
| Policy Engine | Runtime | Deterministic allow/deny/approval decision |
| MCP authentication | Official MCP SDK + local verifier | Establish the authenticated principal |
| Approval Manager | Runtime | Validate and consume one-use approval |
| Execution Gateway | Runtime | Enforce decision before connector dispatch |
| Execution Connector | Integrator | Perform one explicitly registered downstream operation |
| Evidence Store | Runtime | Append decision and observed execution events |

## Versioning and compatibility

The Runtime package is versioned independently from the experimental Foundation SDK. Runtime v0.1 imports no internal Foundation modules. A later ADR may define shared, versioned Protocol objects after Runtime behavior has been reproduced and reviewed.

MCP remains the transport and tool-interaction protocol. AVERRAIL adds operation-level policy and evidence at its gateway; it does not replace MCP.

## Validation gates

A release candidate must demonstrate:

- unknown tool: denied, connector count remains zero;
- missing/unknown bearer credential: HTTP 401, connector count remains zero;
- authenticated principal without required scope: denied, connector count remains zero;
- authorized principal: connector called exactly once;
- approval-required operation without approval: no connector call;
- matching approval: one connector call;
- wrong-request, expired, and replayed approvals: no connector call;
- connector exception: recorded as execution failure, never reported as success;
- evidence contains no raw bearer token or raw arguments.

The current implementation is a local v0.1 execution boundary, not a general Runtime security certification. Independent reproduction and review remain required before a stable release.
