# AVERRAIL
## Permission Conformance and Local Execution Mediation for Agent-Connected Systems

**Technical whitepaper · Implementation snapshot · 25 November 2026**

**Status:** AVERRAIL is experimental, local-first developer tooling. The repository contains a permission conformance runner, an experimental Foundation SDK, target-specific integration Test Packs, a separate experimental local Runtime, and contribution-validation tooling. These components have different maturity levels. AVERRAIL is not a universal security product, certification, or production wallet firewall.

## Abstract

Agent-connected applications rely on permission rules to decide which actions may proceed. A policy matters only when the component controlling a protected action actually enforces it. AVERRAIL provides local tools for expressing permission expectations as executable tests, exercising named permission boundaries, and recording observable evidence.

A separate experimental Runtime mediates selected Agent tool calls through deterministic local policy and explicitly configured MCP routes. The Runtime and the conformance-testing system are distinct: running a Test Pack does not configure a live execution path, and the Runtime does not replace the Agent, downstream service, wallet, or identity provider's own security responsibilities.

## 1. The problem

An Agent may request an action through a tool, account, or service. Permission rules may exist in application configuration or a policy engine, but the protected action is only controlled when the component responsible for that action applies those rules.

A useful test distinguishes four dimensions:

1. **Decision:** did the policy or target return allow or deny?
2. **Enforcement:** did the component controlling the action allow or block it?
3. **Execution:** did the protected operation actually run?
4. **Postcondition:** did the resulting state match the expectation?

These are different observations. An unobserved execution result is unknown, not proof of denial. A connector error is also not automatically proof that no side effect occurred.

## 2. AVERRAIL's role

AVERRAIL supplies test cases, connects them to a named permission boundary through an explicitly selected Adapter, and records observations and limitations. It does not claim to provide a general policy decision point (PDP) or a universal policy enforcement point (PEP).

The repository has two related but distinct product surfaces:

- **Conformance testing:** Test Packs, Adapters, a shared Runner, and evidence reports.
- **Local execution mediation:** an experimental Runtime with deterministic local policy, request-bound approval primitives, an Execution Gateway, configured MCP routes, and local evidence.

The Foundation SDK is an experimental authoring contract. The contribution protocol is a separate mechanism for validating and exporting contribution evidence.

## 3. Test Packs, Adapters, and evidence

A Test Pack is declarative JSON. It describes test cases and expected observations; it cannot select or import executable code. A developer explicitly selects a local Python Adapter by module and class name. The Adapter exercises the named target. The Runner validates the pack, invokes the Adapter, compares asserted observations, and writes a report.

The Foundation SDK v0.1 is experimental. It is not a stable plugin ABI. Adapter discovery is not automatic, and Adapters are not sandboxed. A user must review and trust the selected executable code.

## 4. Current conformance targets

| Target | Exact boundary | Current test scope |
|---|---|---|
| MetaMask Delegation Framework | `AllowedTargetsEnforcer` / `beforeHook`, upstream ref `v1.3.0` | Seven-case Foundry AVR-001 baseline; separate two-case Foundation pack |
| Safe Allowance Module | `AllowanceModule`, upstream tag `allowances/v1.0.0` | Three local Hardhat EVM cases |
| Runtime + Safe Allowance Module | Runtime MCP request into a disposable Safe Proxy and pinned Allowance Module on an in-memory Hardhat EVM | Three ordered end-to-end cases: Runtime scope denial, permitted transfer, and mined over-limit revert with unchanged state |
| A2A | Receiving-agent HTTP authentication and required-scope checks before executor dispatch | Five local fixture cases; harmless in-memory action |
| MCP | Streamable HTTP resource-server authorization using Python SDK `mcp==2.3.0` | Five local fixture cases; static test credentials |
| ERC-7715 provider | Provider methods and response shape | Five cases against an in-memory provider fixture |
| Runtime MCP proxy | Operator-mapped tools, principal/scope policy, and downstream dispatch | Five self-conformance cases against an in-process MCP server |
| Runtime ERC-7715 bridge | Allowlisted permission read/request/revoke methods, scopes, approvals, and provider dispatch | Nine self-conformance cases against an in-memory provider fixture |

These are narrowly scoped tests. They do not amount to production integration with every implementation of a named standard, wallet, or protocol. Consult [Integration Targets](INTEGRATION_TARGETS.md) for pinned versions, cases, and the limits of each test.

## 5. AVR-001: a local Foundry test path

AVR-001 tests MetaMask Delegation Framework's `AllowedTargetsEnforcer` using upstream ref `v1.3.0`. The runner checks out the pinned source temporarily, runs the AVERRAIL Solidity tests in a local Foundry EVM, writes JUnit XML and a versioned JSON report, and removes the temporary checkout.

The seven baseline cases cover allowed and unlisted targets, empty or malformed terms, and unsupported call/execution modes. The guided CLI offers a quick demo, a two-address allow/deny test, and the baseline suite. A user does not need to author JSON to use the guided path.

The 22 November 2026 CI run on AVERRAIL commit `6fa89bb5b7241f34c15755e48aad6665ea1ddf03` installed Foundry v1.9.0, cloned the pinned MetaMask ref, and recorded 7/7 baseline cases passing. The same run recorded 9/9 custom scenarios, 9/9 guided-demo scenarios, and 9/9 guided-interactive scenarios. These are CI observations for that commit and toolchain, not a claim that every possible input has been tested.

AVR-001 tests permission validation. It does not connect to a live wallet, sign or broadcast a transaction, or verify an external execution postcondition.

## 6. Experimental local Runtime

The Runtime is a separate Python package. Its MCP-to-MCP proxy uses operator-configured destinations and explicit tool mappings. An Agent supplies the AVERRAIL-visible tool name and arguments; it cannot choose a destination URL, route identifier, upstream tool name, or downstream authentication header. The Runtime discovers only mapped downstream tools and evaluates each call using the deterministic local Policy Engine before the configured downstream client is invoked.

The Runtime includes a local Execution Gateway, Approval Manager, and SQLite evidence storage. Approval-required MCP calls remain blocked unless the trusted embedding process supplies an approval handler. That callback receives the authenticated principal and exact request; only a valid request-bound, single-use approval token permits the gateway to retry dispatch. If the handler is absent, declines, fails, or returns no valid token, the call remains blocked. The optional terminal approval helper for ERC-7715 permission requests displays the exact request and asks a trusted local operator to enter a digest-bound challenge. These are local integration primitives, not identity verification or a browser/GUI wallet approval interface.

The Runtime remains experimental and loopback-only. Local Agent credentials are supplied by the embedding process; production OAuth/OIDC/JWT identity-provider integration is not included. The proxy does not secure a downstream service if an Agent can call that service directly with its own credentials. Downstream routes and credentials must remain under operator control inside the Runtime. This is not a universal firewall for every path available to an Agent.

### 6.1 Runtime + Safe local-EVM integration

A separate integration Test Pack connects authenticated MCP requests through the Runtime to a disposable Safe Proxy and pinned Safe Allowance Module on an in-memory Hardhat EVM. Its three ordered cases verify that a missing Runtime scope prevents connector dispatch, a permitted delegate transfer changes the expected local state, and an over-limit transfer produces a mined failed receipt while Safe/token/allowance state remains unchanged.

This is an isolated local contract test. It does not connect to a deployed user Safe, browser wallet, external RPC, or live asset.

### 6.2 ERC-7715 provider bridge

The Runtime bridge exposes four allowlisted permission methods with separate scopes:

- `wallet_getSupportedExecutionPermissions` and `wallet_getGrantedExecutionPermissions` require `wallet:permissions:read`;
- `wallet_requestExecutionPermissions` requires `wallet:permissions:request` and a request-bound, single-use approval;
- `wallet_revokeExecutionPermission` requires `wallet:permissions:revoke`.

The authenticated principal is supplied by the embedding Runtime, not by Agent-controlled provider parameters. The provider handle must remain behind the Runtime connector; exposing a parallel direct provider path would bypass this policy boundary.

The bridge is tested against an in-memory provider fixture. It does not implement browser-wallet connection, provider discovery, wallet-side enforcement, live RPC access, signing, or transaction broadcasting. ERC-7715 remains a Draft specification; this bridge is experimental.

## 7. Reproducibility and evidence

AVERRAIL aims to preserve enough context to inspect a result. Depending on the target, a report may include the Test Pack or scenario snapshot, source and version identifiers, Adapter identity, toolchain details, test counts, observations, and known limitations.

A pass means the asserted checks matched the observed behavior under the recorded conditions. It does not establish the correctness of untested inputs, deployments, identity providers, wallets, or downstream services. Independent reproduction and human review remain important.

Evidence is local audit metadata. A SHA-256 digest can identify changes relative to a known snapshot, but it is not a digital signature, proof of identity, or tamper-proof attestation.

## 8. Contribution evidence

The repository includes an experimental contribution protocol with versioned attestation schemas, self-issued portable contributor identifiers, passport export, and SHA-256 manifest checks.

A portable contributor identifier is not a real-world identity. Optional external account references are claims, not verified ownership. SHA-256 digests detect changes relative to a manifest; they do not authenticate authors or reviewers. The protocol does not create tokens, payments, financial rewards, or security certification.

## 9. Security model and limitations

- Test Packs are data-only, but selected Adapters are executable Python and must be reviewed before use.
- The Runtime is experimental and loopback-only. It does not provide a production identity provider or protect paths that bypass its configured proxy.
- Approval callbacks and terminal challenges are trusted local integration points, not identity verification or a production consent interface.
- Wallet-related tests use local or in-memory fixtures. They do not connect to a user's wallet, custody assets, manage private keys, or sign/broadcast live transactions.
- Evidence is local audit metadata, not a signed or tamper-proof attestation.
- A passing test does not audit or certify an entire Agent, wallet, account, framework, or protocol.
- No hosted execution service, automatic Adapter sandbox, production identity service, or universal Agent firewall is provided.

Never submit seed phrases, private keys, production credentials, or customer data to AVERRAIL examples or test packs. AVERRAIL's claims should remain tied to the exact test target, version, configuration, and observable dimensions in each report.
