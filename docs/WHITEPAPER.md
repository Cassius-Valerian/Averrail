# AVERRAIL
## Permission Conformance and Local Execution Mediation for Agent-Connected Systems

**Technical whitepaper · Implementation snapshot · 12 November 2026**

**Status:** AVERRAIL is an actively developed local-first developer toolkit. The repository contains an experimental conformance-testing SDK, target-specific test packs, a separate experimental local Runtime, and contribution-validation tooling. These components have different maturity levels and are not a universal security product.

## Abstract

Agent-connected applications rely on permission rules to decide which actions may proceed. A policy matters only when the component controlling the protected action actually enforces it. AVERRAIL provides local tools for expressing permission expectations as executable tests, exercising named permission boundaries, and recording observable evidence.

The repository also contains an experimental local Runtime that mediates selected Agent tool calls through deterministic policy and explicitly configured MCP routes. The Runtime and the conformance-testing system are separate: running a test pack does not configure a live execution path, and the Runtime does not replace the Agent, downstream server, wallet, or identity provider's own security responsibilities.

## 1. The problem

An Agent may request an action through a tool, account, or service. Permission rules may exist in application configuration or a policy engine, but the protected action is only controlled when the enforcement component applies those rules.

A useful test must distinguish four dimensions:

1. **Decision:** did the policy or target return allow or deny?
2. **Enforcement:** did the component controlling the action allow or block it?
3. **Execution:** did the protected operation actually run?
4. **Postcondition:** did the resulting state match the expectation?

These are different observations. An unobserved execution result is unknown, not proof of a denial.

## 2. AVERRAIL's role

AVERRAIL supplies test cases, connects them to a named local permission boundary through an Adapter, and records observations and limitations. It does not claim to provide a general policy decision point (PDP) or a universal policy enforcement point (PEP).

The repository has two related but distinct product surfaces:

- **Conformance testing:** Test Packs, Adapters, a shared Runner, and evidence reports.
- **Local execution mediation:** an experimental Runtime with deterministic local policy, approval primitives, an Execution Gateway, and configured MCP routes.

The Foundation SDK is an experimental authoring contract. The contribution protocol is a separate mechanism for validating and exporting contribution evidence.

## 3. Test Packs, Adapters, and evidence

A Test Pack is declarative JSON. It describes test cases and expected observations; it cannot select or import executable code. A developer explicitly selects a local Python Adapter by module and class name. The Adapter exercises the named target. The Runner validates the pack, invokes the Adapter, compares asserted observations, and writes a report.

The Foundation SDK v0.1 is experimental. It is not a stable plugin ABI. Adapter discovery is not automatic, and Adapters are not sandboxed. A user must review and trust the selected executable code.

## 4. Current conformance targets

| Target | Exact boundary | Current test scope |
|---|---|---|
| MetaMask Delegation Framework | <code>AllowedTargetsEnforcer</code> / <code>beforeHook</code>, upstream ref <code>v1.3.0</code> | Seven-case Foundry baseline; separate two-case Foundation pack |
| Safe Allowance Module | <code>AllowanceModule</code>, upstream tag <code>allowances/v1.0.0</code> | Three local Hardhat EVM cases |
| A2A | Receiving-agent HTTP authentication and required-scope check before executor dispatch | Five local fixture cases; static test credentials and harmless in-memory action |
| MCP | Streamable HTTP resource-server authorization using official Python SDK <code>mcp==2.3.0</code> | Five local fixture cases; static credentials |
| ERC-7715 | Provider-method and response-shape conformance | Five cases against an in-memory provider, not a live wallet |
| AVERRAIL Runtime | Configured MCP-to-MCP proxy and downstream tool dispatch | Five self-conformance cases against an in-process MCP server |

These are narrowly scoped tests. They do not amount to production integration with every implementation of a named standard, wallet, or protocol.

## 5. AVR-001: a local Foundry test path

AVR-001 tests MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> using upstream ref <code>v1.3.0</code>. The runner checks out the pinned source temporarily, runs the AVERRAIL Solidity tests in a local Foundry EVM, writes JUnit XML and a versioned JSON report, and removes the temporary checkout.

The seven baseline cases cover listed targets, an unlisted target, empty or malformed terms, and unsupported call/execution modes. The guided CLI offers a quick demo, a two-address allow/deny test, and the baseline suite. A user does not need to author JSON to use the guided path.

AVR-001 tests permission validation. It does not execute a real external action, connect to a live wallet, sign or broadcast a transaction, or verify a postcondition.

## 6. Experimental local Runtime

The Runtime is a separate Python package. Its MCP-to-MCP proxy uses operator-configured destinations and explicit tool mappings. An Agent supplies the AVERRAIL-visible tool name and arguments; it cannot choose a destination URL, route identifier, upstream tool name, or downstream authentication header.

For an authenticated request, the Runtime discovers only mapped downstream tools and filters exposure according to configured principal and scope rules. Each call is evaluated again by the deterministic local Policy Engine before the downstream MCP client is invoked. The Runtime also contains an Execution Gateway, Approval Manager, and local evidence storage.

The Runtime is experimental and loopback-only. Local credentials are supplied by the embedding process; production OAuth/JWT verification is not included. Approval grants are local and single-use, but there is no user-facing approval interface in the current Runtime; approval-required calls fail closed until a trusted local confirmation path is connected.

The proxy does not secure a downstream service if an Agent can call that service directly with its own credentials. Downstream routes and credentials must remain under operator control inside the Runtime. This is not a universal firewall for every path available to an Agent.

## 7. Reproducibility and evidence

AVERRAIL aims to preserve enough context to inspect a result. Depending on the target, a report may include the Test Pack or scenario snapshot, source and version identifiers, adapter identity, toolchain details, test counts, observations, and known limitations.

A pass means the asserted checks matched the observed behavior under the recorded conditions. It does not establish the correctness of untested inputs, deployments, identity providers, wallets, or downstream services. Independent reproduction and human review remain important.

## 8. Contribution evidence

The repository includes an experimental contribution protocol with versioned attestation schemas, self-issued portable contributor identifiers, passport export, and SHA-256 manifest checks.

The contributor identifier is not a real-world identity. Optional external account references are claims, not verified ownership. SHA-256 digests detect changes relative to a manifest; they are not signatures and do not authenticate authorship or reviewer identity. The protocol creates no token, payment, financial reward, or security certification.

## 9. Security model and limitations

- Test Packs are data-only, but selected Adapters are executable Python and must be reviewed.
- Use isolated local environments, test chains, and harmless fixtures.
- Do not put seed phrases, private keys, production tokens, or customer data into packs, adapters, reports, or contribution records.
- Wallet-related tests in this repository do not sign or broadcast live transactions or move real assets.
- A passing test does not audit or certify an entire Agent, wallet, account, framework, or protocol.
- No hosted execution service, automatic Adapter sandbox, production identity service, or universal Agent firewall is provided.

AVERRAIL's claims should remain tied to the exact test target, version, configuration, and observable dimensions in each report.
