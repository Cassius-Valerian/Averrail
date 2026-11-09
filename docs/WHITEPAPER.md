# AVERRAIL
## Permission Conformance for Agent-Authorized Actions

**Technical whitepaper · Draft v0.3 · 9 November 2026**

**Status:** AVERRAIL 1.0 candidate. The current implementation is a local developer test kit for one real Solidity enforcement component. Long-term integrations and platform ambitions are separate from the current release scope.

## Abstract

AI agents increasingly interact with external tools, accounts, and services. Each connection creates a permission boundary: which action may be requested, by whom, against which target, and under what conditions.

AVERRAIL is being developed toward a **portable permission-assurance layer for agentic systems**. Its intended job is to help developers define permission expectations, test the real components that make or enforce authorization decisions, and preserve evidence that can be independently reviewed.

The 1.0 candidate is deliberately narrow: a local conformance-testing toolkit. Its first test pack, AVR-001, targets MetaMask Delegation Framework's `AllowedTargetsEnforcer` against the pinned upstream Solidity implementation in a local Foundry EVM. A guided CLI lets a user run a quick example or enter two target addresses without writing JSON. Advanced users can still supply bounded JSON scenarios.

The long-term thesis is broader than a Solidity test suite, but narrower than a universal agent platform: **make permission behavior around agent-authorized actions testable, explainable, and portable across real enforcement points.** AVERRAIL will integrate with MCP and A2A rather than replace their communication and task models. It is not currently a runtime permission service, agent benchmark, or security certification.

## 1. The problem

An agent may choose a tool, construct a request, or initiate an action through a connected account. A developer may define limits in configuration or interface code, but that intention is only meaningful if the enforcement component behaves accordingly.

Verification must distinguish:
1. **Permission validation:** did the enforcement component accept or reject the request according to the policy?
2. **Execution outcome:** did the requested operation actually execute?
3. **Postcondition:** did execution produce the intended resulting state?

These layers are related but not interchangeable. AVR-001 currently tests permission validation only.

## 2. AVERRAIL's role

AVERRAIL verifies the behavior of a permission boundary—not whether an AI agent is intelligent or generally safe.

- **Policy Decision Point (PDP):** evaluates a request and returns an allow/deny decision. This may be application logic or an existing engine.
- **Policy Enforcement Point (PEP):** sits at the actual boundary—such as a tool server, gateway, smart account, or service—and enforces the decision before the action proceeds.
- **AVERRAIL verification layer:** supplies test cases, exercises the real decision/enforcement path, and records what happened.

AVERRAIL does not currently provide a general PDP or PEP. AVR-001 is a test harness for one existing on-chain enforcer.

| Component | Responsibility | 1.0 candidate status |
|---|---|---|
| Test pack | Allowed, denied, malformed, and boundary cases | AVR-001 implemented |
| Adapter | Connects tests to real enforcement | One local EVM target; common contract is future work |
| Runner | Executes cases in a controlled environment | Foundry runner implemented |
| Evidence report | Records versions, cases, and outcomes | JUnit and JSON; input snapshot retained |

## 3. Current implementation: AVR-001

### 3.1 Target and method

AVR-001 tests MetaMask Delegation Framework's `AllowedTargetsEnforcer`, using upstream ref `v1.3.0` by default. The runner clones the upstream repository at the selected ref, fetches its submodules, copies the AVERRAIL Solidity test into the upstream Foundry project, executes assertions in a local EVM, writes JUnit XML and a versioned JSON report, preserves the exact scenario input when applicable, and removes the temporary checkout on exit.

No live wallet, private key, transaction signature, mainnet connection, or real asset is involved.

### 3.2 Test coverage

The baseline suite contains seven cases:

| Case | Expected behavior |
|---|---|
| Listed target | Accept |
| Second listed target | Accept |
| Target outside the allowlist | Revert |
| Empty terms | Revert |
| Malformed terms length | Revert |
| Unsupported batch call type | Revert |
| Unsupported try execution mode | Revert |

Optional custom input is bounded JSON describing target addresses and expected allow/deny results. It is validated before temporary Solidity tests are generated. Arbitrary Solidity source is not accepted.

### 3.3 A simpler path: no JSON authoring

Run:

```bash
python3 scripts/averrail.py
```

The menu offers:
- **Quick demo:** two built-in allow/deny cases; no scenario input from the user.
- **Guided test:** enter one target that should be allowed and one that should be blocked. The CLI validates them and generates the scenario input internally.
- **Baseline suite:** run the seven built-in conformance tests.

The CLI and advanced JSON path use the same schema validator, Solidity generator, and Foundry runner. JSON is an internal interchange format for the guided path, not something a new user needs to understand.

Requirements: Git, Python 3, and Foundry in a local development environment. There is no hosted browser-based execution service in this release candidate.

### 3.4 Evidence and provenance

The runner produces JUnit XML, a versioned JSON report, and (for custom runs) a copy of the exact scenario input. The report includes AVERRAIL commit, upstream ref and resolved commit, toolchain version, test counts, timestamps, limitations, and the scenario SHA-256. This lets another developer inspect or replay the same scenario.

### 3.5 Previously verified cloud run

GitHub Actions run [#47](https://github.com/Cassius-Valerian/Averrail/actions/runs/42597042265) completed successfully: 16 Python unit tests, 7 baseline Foundry tests, and 9 Foundry tests in the custom run (7 inherited tests plus 2 generated scenarios). CI checked the custom report's source hash and metadata.

That run verifies the previous workflow, not the new 1.0 guided path. The updated candidate must pass its own CI run before the new experience is called verified. Neither is an independent security review or proof of complete coverage.

## 4. Architecture

~~~text
User entry point
 Quick demo / Guided CLI / Advanced JSON
                 |
                 v
          Bounded scenarios
                 |
                 v
             Test pack
                 |
                 v
   Local EVM adapter <---- real upstream implementation
                 |
                 v
            Foundry runner
                 |
                 v
     JUnit + JSON + input snapshot
~~~

Each result should be traceable to the AVERRAIL commit, upstream repository and resolved commit, test pack and scenario input, toolchain version, and individual outcomes. A report is an account of what the runner observed—not a security certificate.

## 5. Interoperability: use existing standards

AVERRAIL should not create a competing agent communication, discovery, or task protocol.

### MCP — test the actual tool boundary

MCP standardizes tool and resource interaction. Its 2026-07-28 release adds `Mcp-Method` and `Mcp-Name` headers for Streamable HTTP routing/metering and hardens authorization-server and credential handling. Authorization is transport-specific. A future AVERRAIL MCP adapter must test the server or gateway's actual configured enforcement point; it must not assume every MCP server has the same per-tool authorization behavior.

### A2A — test delegated authority around existing tasks

A2A standardizes Agent Cards, messages, tasks, and artifacts. Servers authenticate requests and authorize them using their own policies. `TASK_STATE_AUTH_REQUIRED` requests further authorization; it is not itself an authorization grant. AVERRAIL should reuse A2A's task lifecycle and messages rather than create another task manifest or transport protocol.

### Policy engines

OPA and Cedar are candidates, not selections. OPA is a general-purpose policy engine that separates decision-making from enforcement. Cedar is an authorization-specific engine whose request model includes principal, action, resource, and context. Compare both against one real developer use case before choosing an integration. Do not build a proprietary policy language without evidence that existing options are inadequate.

## 6. Security model and limitations

AVR-001 tests permission validation for one upstream enforcer and a small set of cases. It does not test every input, delegation configuration, smart-account implementation, live network state, arbitrary agents or MCP servers, execution outcomes, or postconditions.

A passing result means only that the stated assertions matched the targeted implementation under the recorded conditions. AVERRAIL must not request wallet secrets, sign or broadcast transactions, run untrusted user-supplied source code, claim universal agent safety, or describe a result as certification.

## 7. Product roadmap

1. **Prove and package the first test kit:** guided CLI, reproducible reports, independent review, and an explicit open-source release.
2. **Stabilize adapters:** define a minimal interface and compare existing policy-engine integration options.
3. **Test one real MCP boundary:** one local server or gateway, a small set of tools, clear allow/deny cases.
4. **Test one real A2A handoff:** reuse A2A's task model and verify permission at the action boundary.
5. **Open the ecosystem:** third-party test packs and discovery; consider an exchange only if real usage justifies it.

## 8. Release boundary

AVERRAIL 1.0 is a local developer test kit. It is not a hosted web testing service, general-purpose runtime firewall or PDP/PEP, MCP or A2A integration, universal agent safety score, security certification, wallet custody service, transaction signing service, or marketplace.

The first success criterion: a developer unfamiliar with AVERRAIL can run the guided test without writing JSON, inspect the report and scenario snapshot, and explain exactly what the test proves—and what it does not prove.
