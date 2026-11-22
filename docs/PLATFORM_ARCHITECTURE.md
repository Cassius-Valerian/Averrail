# AVERRAIL Product Architecture

**Current implementation and technical boundaries · 22 November 2026**

## 1. Product definition

AVERRAIL is a local-first developer toolkit with two related but distinct functions:

1. **Permission conformance testing:** express expected permission behavior as Test Packs, exercise a named local implementation through an Adapter, and preserve observable results.
2. **Local execution mediation:** route selected Agent tool calls through an experimental Runtime that applies deterministic local policy and forwards only explicitly configured downstream tools.

The repository also contains an experimental Foundation SDK for authoring test extensions and an experimental contribution protocol. These parts have different maturity levels and must not be described as one stable, production-ready platform.

## 2. System overview

~~~text
CONFORMANCE TESTING
Test Pack (data)
      |
      v
Foundation Runner ---> Explicit Adapter ---> Named permission boundary
      |                                      |
      +--------------- Evidence <------------+

LOCAL EXECUTION MEDIATION
Agent
  |
  v
Runtime ingress
  |
  v
Principal + deterministic policy
  |
  +---- approval required? ----> local single-use approval primitive
  |                               (ERC-7715: trusted terminal prompt helper)
  v
Execution Gateway
  |
  v
Operator-configured connector / MCP route
  |
  v
Downstream tool
~~~

The test runner and execution Runtime are separate components. A Test Pack does not automatically configure Runtime policy, and the Runtime is not required to run AVR-001 or the integration test packs.

## 3. Conformance-testing layer

### 3.1 Test Packs

A Test Pack is declarative JSON conforming to <code>averrail.test-pack.v0.1</code>. It describes a target kind, adapter identity, test cases, expected observations, and optional evidence metadata. Test Packs are data; they do not contain executable adapter code or import paths.

### 3.2 Adapters and Runner

An Adapter is trusted local Python code that connects a Test Pack to one named permission boundary. The developer selects its <code>module:ClassName</code> explicitly when running a pack. The Foundation Runner validates the pack, invokes the selected Adapter, compares asserted dimensions with observations, and writes a JSON evidence report.

The Foundation SDK v0.1 is an experimental authoring contract. It is not yet a stable plugin ABI. Adapter discovery is not automatic, and execution is not sandboxed. The operator must review and trust every selected Adapter.

### 3.3 Current conformance targets

| Target | Exact boundary under test | Current evidence scope |
|---|---|---|
| MetaMask Delegation Framework | <code>AllowedTargetsEnforcer</code> / <code>beforeHook</code>, upstream ref <code>v1.3.0</code> | AVR-001 seven-case Foundry baseline; Foundation pack separately covers two allow/deny cases |
| Safe Allowance Module | <code>AllowanceModule</code>, upstream tag <code>allowances/v1.0.0</code> | Three local Hardhat EVM cases |
| Runtime + Safe Allowance Module | Authenticated Runtime MCP request into a temporary Safe Proxy and pinned Allowance Module on an in-memory Hardhat EVM | Three sequential E2E cases: Runtime deny, Safe-accepted transfer, and a mined Safe allowance revert with state postconditions |
| A2A | Receiving-agent HTTP authentication and required-scope check before executor dispatch | Five local fixture cases, including static test credentials and an in-memory action |
| MCP | MCP Streamable HTTP resource-server authorization boundary using <code>mcp==2.3.0</code> | Five local fixture cases with static credentials |
| ERC-7715 | Provider methods and response shape against an in-memory provider | Five provider-conformance cases; no live wallet |
| AVERRAIL Runtime | Configured MCP-to-MCP proxy, tool mapping, principal/scope policy, and downstream dispatch | Five self-conformance cases using an in-process MCP server |

A test of one module, endpoint, fixture, or method does not establish support for the entire wallet, account framework, or protocol. Each pack and report must identify the named implementation and its limits.

## 4. AVR-001 path

AVR-001 is the most direct first-run path. It runs Foundry tests against MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> at pinned upstream ref <code>v1.3.0</code>.

The guided CLI exposes:
- a quick demo using a built-in allow/deny example;
- a guided two-address allow/deny scenario;
- the seven-case baseline suite.

The guided path generates bounded scenario input internally and then uses the same validator, Solidity generator, and Foundry runner as the advanced scenario-file path. Reports include JUnit XML and versioned JSON; custom runs retain the exact scenario snapshot and its SHA-256.

AVR-001 tests permission validation. It does not execute a real external action or verify its postcondition.

The separate Runtime + Safe Allowance Module adapter exercises an actual local Safe Proxy and AllowanceModule deployment on an in-memory Hardhat EVM. It is a local integration test, not a browser-wallet or deployed-user-Safe adapter.

## 5. Local Runtime

The Runtime is a separate experimental Python package. It now includes a one-command deterministic MCP Sample Agent walkthrough and an optional OpenAI-compatible model-driven tool caller. The latter is a thin integration example restricted to harmless demo tools; it is not a production Agent framework or general-purpose model gateway.

Its current MCP-to-MCP proxy mode:
- uses operator-configured destinations and explicit public-to-upstream tool mappings;
- does not accept route URLs, route IDs, upstream names, or downstream credentials from Agent arguments;
- discovers only mapped downstream tools;
- filters tool exposure by configured principal and scope rules;
- re-evaluates each tool call using the deterministic Policy Engine before invoking the downstream MCP client.

The Runtime also contains a local Execution Gateway, Approval Manager, and evidence storage. Approval grants are local and single-use. For ERC-7715 permission requests, an opt-in `request_terminal_approval` helper displays the exact request and asks a trusted embedding-process operator to type a digest-bound challenge. It is not an Agent-callable endpoint or identity verification. For MCP calls, `create_mcp_app` supports an optional trusted local `approval_handler` callback supplied by the embedding process. It receives the authenticated principal and exact request; only a valid request-bound, single-use token allows the gateway to retry dispatch. If the callback is absent, declines, fails, or returns no valid token, the call remains blocked. The optional terminal prompt is a simple local confirmation surface, not identity verification or a browser/GUI wallet approval interface.

### Runtime trust boundaries

- Ingress is loopback-only.
- Local Agent credentials are supplied by the embedding process; a production OAuth/JWT verifier is not included.
- Non-local downstream URL targets require HTTPS; plain HTTP is limited to loopback development.
- Routes and downstream credentials must remain operator-controlled and inside the Runtime.
- If an Agent can directly reach a downstream server using its own credentials, that path can bypass AVERRAIL's proxy and policy checks.
- The Runtime is not a wallet signer, transaction broadcaster, or universal firewall for every path an Agent can access.


### ERC-7715 Provider Bridge (experimental)

The Runtime includes an experimental bridge for four allowlisted ERC-7715 provider methods:
- `wallet_getSupportedExecutionPermissions` and `wallet_getGrantedExecutionPermissions` require the `wallet:permissions:read` scope;
- `wallet_requestExecutionPermissions` requires `wallet:permissions:request` and a request-bound, single-use approval;
- `wallet_revokeExecutionPermission` requires the separate `wallet:permissions:revoke` scope.

The authenticated `AgentPrincipal` is supplied by the embedding Runtime, not by Agent-controlled provider parameters. The provider handle must remain behind the Runtime connector; exposing a parallel direct provider path would bypass this policy boundary. The bridge reuses the deterministic Policy Engine, Approval Manager, and Execution Gateway.

The bridge is tested with an in-memory provider fixture. It does not implement browser-wallet connection, provider discovery, a browser/GUI wallet approval interface, live RPC access, signing, transaction broadcasting, or wallet-side/on-chain enforcement. The opt-in terminal helper can display the exact permission request and obtain a typed confirmation challenge inside the trusted embedding process before issuing the one-use approval. ERC-7715 is a Draft specification, so this bridge must remain labelled experimental.

See [Runtime documentation](../runtime/README.md) for the current method and integration boundaries. The [official ERC-7715 specification](https://ercs.ethereum.org/ERCS/erc-7715) is currently in Draft status.

## 6. Contribution protocol

The contribution tooling validates versioned contribution attestations and supports self-issued portable contributor IDs, passport export, and SHA-256 bundle-integrity manifests.

A portable ID does not establish real-world identity. Optional external account references are claims and are not verified through provider OAuth, signatures, or challenge-response. SHA-256 digests detect changes relative to a manifest; they do not authenticate authors or reviewers. The protocol does not create tokens, payments, financial rewards, or security certification.

## 7. Evidence model

AVERRAIL distinguishes four kinds of observation:

| Dimension | Meaning |
|---|---|
| Decision | The policy or target returned allow, deny, not evaluated, or error |
| Enforcement | The component controlling the action allowed, blocked, or did not expose an observation |
| Execution | The operation executed, did not execute, or is unknown |
| Postcondition | The resulting state passed, failed, or was not checked |

Only dimensions explicitly asserted by a Test Pack are compared. A missing observation is not equivalent to a successful denial. Reports should preserve the pack snapshot, target/version identity, adapter identity, toolchain/environment facts, results, and limitations where available.

### 7.1 Unified evidence envelope v0.1

Foundation conformance cases and Runtime lifecycle events can be exported using the shared schema at `schemas/evidence-envelope-v0.1.schema.json`. The two record types retain their different granularity:

- `conformance_case`: one record per Test Pack case, with expected and observed dimensions plus a pass/fail/error assessment;
- `runtime_event`: one record per Runtime lifecycle event, linked to other events from the same gateway call by an execution correlation ID.

Both use the same normalized observation fields: decision, enforcement, execution, and postcondition. `approval_required` remains distinct from allow and deny. The Runtime records enforcement as blocked while dispatch is withheld pending confirmation.

The Foundation CLI can export the additional envelope alongside its existing run report:

~~~bash
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/erc7715_wallet/test-pack.json \
  --adapter integrations.erc7715_wallet:ERC7715WalletAdapter \
  --output reports/erc7715-provider.json \
  --evidence-output reports/erc7715-provider.evidence.json
~~~

The Runtime SQLite store exposes `read_evidence_envelopes()`. Existing databases are migrated by adding an execution correlation column without deleting prior events. Legacy rows without that value are exported as one-event correlation groups.

The envelope intentionally omits raw tool arguments, bearer tokens, and arbitrary request context. Source-specific evidence is preserved separately. A SHA-256 digest is an integrity reference, not a digital signature, proof of identity, or security certification. Failed downstream calls map to execution `unknown`, because a side effect may occur before an error or lost response.

## 8. Security and release boundaries

AVERRAIL is experimental developer tooling. It is not a security audit, certification, or guarantee that an Agent or wallet is safe. Test Packs are data-only, but Adapters are executable code and must be reviewed before use. Use isolated local environments and harmless fixtures.

The repository does not provide wallet custody, seed phrase or private-key handling, live transaction signing or broadcasting, a production identity service, hosted execution, automatic Adapter sandboxing, or a stable third-party plugin ABI. No single test result should be generalized beyond the exact target and conditions it records.
