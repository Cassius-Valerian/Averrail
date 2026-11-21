# AVERRAIL Runtime v0.2

**Status: experimental local execution-gateway and MCP proxy preview.**

Runtime v0.2 adds two ingress modes:

1. A single explicit gateway tool for local FunctionConnector integrations.
2. A transparent MCP-to-MCP proxy mode that discovers only operator-mapped downstream tools and forwards calls over the official MCP Python SDK.

The Runtime remains a separate package from the Foundation SDK.

### Trusted host approval integration

`create_mcp_app` accepts an optional local `approval_handler` callback. It is invoked only after the Policy Engine returns `approval_required`, and receives the authenticated principal, exact tool name, request arguments, and current policy version. The callback may be synchronous or asynchronous and must be supplied by the trusted embedding process (for example, by wrapping `request_terminal_approval` or a local desktop consent UI). If the callback is absent, raises an exception, or returns no token, the call remains blocked. The callback is never exposed as an MCP tool or remote endpoint. A returned token is still checked by the ApprovalManager against the exact request and can be consumed only once. This hook does not create a browser approval UI or identity verification.

## Strict local TOML policy configuration

The Runtime now includes a strict TOML policy loader, `load_policy_config(path)`. It accepts an explicit `[runtime]` table and one or more `[[tools]]` entries. Each rule can define exact tool name, required scopes, optional principal allowlist, approval requirement, and enabled state.

```toml
[runtime]
version = "local-policy-v1"
max_argument_bytes = 65536

[[tools]]
tool_name = "records.read"
required_scopes = ["records:read"]
allowed_principals = ["agent-one"]
enabled = true

[[tools]]
tool_name = "records.delete"
required_scopes = ["records:delete"]
allowed_principals = ["agent-one"]
approval_required = true
enabled = true
```

Unknown keys, wrong types, duplicate tool names, empty allowlists, malformed scopes, missing files, and invalid TOML are rejected. Unlisted tools remain denied by the Policy Engine. This is a local configuration contract, not a remote policy control plane or policy-signing system.

## One-command end-to-end walkthrough

Install the Python dependencies and run:

```bash
python -m pip install -r runtime/requirements.txt
python scripts/averrail_dev.py demo
```

The launcher chooses an available loopback port, provisions an ephemeral local bearer token, starts the Runtime, invokes the deterministic Sample Agent over MCP, verifies SQLite event evidence, and renders a standalone HTML viewer. It checks that denied and approval-pending requests did not reach connector dispatch. Existing report files are not overwritten.

To include a trusted local approval prompt:

```bash
python scripts/averrail_dev.py demo --interactive-approval
```

The Runtime asks for an exact, digest-bound typed challenge before the harmless in-memory preview handler can execute. Declining or entering the wrong challenge leaves the operation blocked. The challenge is not identity verification, and this remains a developer demonstration rather than a production approval UI.

This default Sample Agent is deterministic, not an LLM Agent. It requires no API key, paid model provider, wallet, seed phrase, private key, RPC endpoint, or real asset. An optional model-driven MCP client is documented below; it is a thin OpenAI-compatible tool-calling example, not a production Agent framework.

## Optional model-driven MCP Agent

The examples include an optional model-driven tool caller at runtime/examples/llm_mcp_agent.py. It uses an OpenAI Chat Completions-compatible HTTP endpoint and routes tool calls through the same authenticated MCP Runtime:

~~~bash
export AVERRAIL_LLM_BASE_URL=http://127.0.0.1:11434/v1
export AVERRAIL_LLM_MODEL=your-local-model-name
python scripts/averrail_dev.py demo --llm
~~~

The configured model endpoint is loopback-only by default. A remote endpoint requires both HTTPS and an explicit AVERRAIL_LLM_ALLOW_REMOTE=1 opt-in. A remote provider receives prompts and tool-call content and may incur charges; review its data handling and pricing before enabling it. The Runtime bearer token is not included in model requests.

Model responses are untrusted input. The example accepts only the three harmless demo tool names, validates the exact argument envelope and size, and rejects model endpoint redirects so a local endpoint cannot forward requests to another host. This is demo-level input hardening, not a general-purpose model gateway.

To use the model-driven client with the trusted local approval prompt, combine the flags:

~~~bash
python scripts/averrail_dev.py demo --llm --interactive-approval
~~~

A confirmed request is retried through the same Runtime with an exact-request, single-use approval token. A declined or incomplete challenge remains blocked. The evidence verifier distinguishes the initial approval-required record from the later execution result.

The default deterministic Sample Agent remains the best zero-provider smoke test. The optional model-driven example is a thin protocol demonstration, not a production Agent framework or a claim of compatibility with every local model server.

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

## ERC-7715 permission requests through Runtime

The [official ERC-7715 specification](https://ercs.ethereum.org/ERCS/erc-7715) is currently in Draft status. This bridge should therefore be treated as an experimental provider interface, not a stable wallet compatibility guarantee.

Runtime can wrap an injected ERC-7715-compatible provider with its deterministic
ExecutionGateway. The bridge exposes only four methods:

- wallet_getSupportedExecutionPermissions and wallet_getGrantedExecutionPermissions
  require the wallet:permissions:read scope.
- wallet_requestExecutionPermissions requires wallet:permissions:request and a
  request-bound, one-use approval token.
- wallet_revokeExecutionPermission requires wallet:permissions:revoke.

The authenticated AgentPrincipal is supplied by the embedding Runtime; it is not
accepted from provider parameters.
The raw provider object must remain inside the Runtime connector and must not be
exposed to the Agent by a second direct path. If the Agent can call the provider
directly, it can bypass this gateway and the policy boundary does not protect that path. The provider connector has a fixed method
allowlist. Unknown methods, missing scopes, and missing/invalid/replayed approvals
are denied before the provider is invoked.

The Runtime exports an opt-in `request_terminal_approval` helper for a trusted
embedding process. It snapshots and displays the full canonical arguments, principal,
scopes, policy version, and SHA-256 request digest. The operator must type the
displayed `APPROVE <digest-prefix>` challenge before the helper issues a token.
A mismatch or end-of-input issues no token. The helper returns the token to the
calling process and does not print it.

Call the helper inside the same trusted Runtime process; never expose it as an
Agent-callable tool or remote endpoint. The displayed challenge is an
accidental-action barrier, not identity verification or proof of human identity.
The resulting token remains bound to the principal, method, exact snapshotted
arguments, and policy version, and can be consumed once.

Example for an embedding application:

    from averrail_runtime import request_terminal_approval

    token = request_terminal_approval(
        manager=approval_manager,
        principal=principal,
        tool_name=method,
        arguments={"params": params},
        policy_version=policy.version,
    )
    if token is not None:
        result = await bridge.request(method, params, approval_token=token)

The bridge returns GatewayResult so the caller can distinguish executed,
approval_required, denied, and execution_failed. The downstream provider is injected
by the embedding application; this package does not implement browser-wallet
connection, a wallet UI, or production provider discovery.

The Runtime tests use an in-memory provider fixture only. No real wallet, private
key, signature, external RPC, delegation redemption, or transaction broadcast is
involved. The bridge gates provider RPC calls; it does not itself verify that a
wallet enforces a granted permission on-chain.

## Foundation conformance for the Runtime ERC-7715 bridge

The Runtime bridge has a dedicated nine-case Foundation Test Pack at `integrations/runtime_erc7715/test-pack.json`. Its Adapter uses only an in-memory provider fixture and exercises:
- read scope allowed and missing read scope denied;
- permission requests blocked as `approval_required` until a test-only confirmation token is issued;
- exact-parameter and principal binding for approval tokens;
- single-use approval replay denial;
- read and revoke scope separation; and
- one permitted revoke dispatch.

Run the pack through the shared Foundation Runner:

    python scripts/averrail_dev.py install --suite runtime
    python -m averrail_foundation validate integrations/runtime_erc7715/test-pack.json
    python -m averrail_foundation run integrations/runtime_erc7715/test-pack.json \
      --adapter integrations.runtime_erc7715.adapter:RuntimeERC7715BridgeConformanceAdapter \
      --output reports/runtime-erc7715-bridge.json \
      --evidence-output reports/runtime-erc7715-bridge.evidence.json

The adapter's `issue_after_user_confirmation` call is a test fixture used to verify the gateway's one-use approval primitive. It is not a human approval, approval UI, or a production consent flow. Foundation Test Pack v0.1 has no `approval_required` decision value, so the pending Runtime result is reported as deny/blocked/not_executed; the exact Runtime status is retained in evidence.

No live wallet, network, RPC endpoint, private key, signature, delegation redemption, or transaction broadcast is used.

## End-to-end Sample Agent

Run the [local MCP Sample Agent demo](examples/README.md) to see the Runtime boundary end to end. It starts a loopback MCP server, authenticates a deterministic sample Agent, permits a `demo:echo` call, and denies a registered `demo:admin` operation before connector dispatch. The demo also writes local SQLite audit events.

The sample uses only harmless in-process handlers. It is not an LLM agent, wallet integration, or production identity setup.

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

## Local HTML Evidence Viewer

After running the [Sample Agent demo](examples/README.md), render its SQLite audit events as a self-contained HTML file:

    PYTHONPATH=runtime python runtime/examples/render_evidence_viewer.py \
      --database averrail-runtime-demo.sqlite3 \
      --output reports/runtime-evidence.html

Open the generated file locally. It supports text search, decision and execution filters, event expansion, and inspection of the complete evidence envelope. The page has no external assets, network requests, hosted service, or JavaScript dependencies. Dynamic evidence values are inserted as text rather than interpreted as HTML.

The HTML is a local inspection aid, not a signed attestation or security certification. It displays the recorded observations and their limitations without treating unknown execution as proof of non-execution.

## Current security limits

- The Runtime ingress is loopback-only.
- Local Agent credentials are supplied by the embedding process; there is no OAuth login or production JWT verifier.
- The proxy uses fixed operator-configured destinations. It is not a general arbitrary-URL proxy.
- Approval grants are local and single-use. MCP ingress accepts an optional trusted local `approval_handler` callback for an embedding application's confirmation surface; without a successful callback, approval-required calls remain blocked. Runtime also exports an opt-in terminal confirmation helper for embedding applications. Neither feature is a browser/GUI wallet approval interface, production consent flow, or identity verification.
- Approval-required proxy calls are blocked by default. An embedding process may opt in to the trusted `approval_handler`; if it is absent or does not return a valid request-bound token, the gateway does not dispatch the call. The embedding process is responsible for implementing an appropriate local confirmation surface.
- The downstream MCP server remains responsible for its own identity and authentication requirements; AVERRAIL's policy does not replace downstream authentication.
- If an Agent can call the downstream server directly with its own credentials, it may bypass AVERRAIL. A production deployment must keep downstream credentials inside the Runtime and route protected calls through the proxy.
- This is not a wallet signer, transaction broadcaster, mainnet execution service, A2A trust network, hosted service, Hub, or commercial license system.

A successful conformance test proves only the named Runtime build and configuration under the tested conditions. It is not a security audit or universal certification.
