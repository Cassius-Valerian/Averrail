# AVERRAIL
## Permission Conformance for Agent-Authorized Actions

**Technical whitepaper · Draft v0.4 · 10 November 2026**

**Status:** AVERRAIL 1.0 candidate. The current implementation is a local developer test kit for one Solidity enforcement component. The A2A integration described below is planned work, not an existing feature.

## Abstract

Agent-connected applications rely on permission rules to decide which actions may proceed. Those rules need to be tested against the component that actually enforces them.

AVERRAIL is a local conformance-testing toolkit. Its first test pack, AVR-001, targets MetaMask Delegation Framework's `AllowedTargetsEnforcer` against the pinned upstream Solidity implementation in a local Foundry EVM. A guided CLI lets a user run a quick example or enter two target addresses without writing JSON. Advanced users can still supply bounded JSON scenarios.

The current scope is intentionally narrow: one target implementation, a defined set of permission checks, and reports that retain the input and environment information needed to inspect a result. A future A2A experiment is planned to test authorization at the receiving-agent boundary during a local two-agent task handoff. It is not implemented in this candidate.

## 1. The problem

An agent may request an action through a connected tool, account, or service. A developer may define limits in configuration or application code, but those limits are meaningful only when the enforcement component behaves accordingly.

Verification should distinguish:

1. **Permission validation:** did the enforcement component accept or reject the request according to the configured policy?
2. **Execution outcome:** did the requested operation actually execute?
3. **Postcondition:** did execution produce the intended resulting state?

These layers are related but not interchangeable. AVR-001 currently tests permission validation only.

## 2. AVERRAIL's role

AVERRAIL tests the behavior of a selected permission boundary. It does not evaluate whether an AI agent is intelligent or generally safe.

- **Policy Decision Point (PDP):** evaluates a request and returns an allow/deny decision. This may be application logic or an existing engine.
- **Policy Enforcement Point (PEP):** applies the decision at the boundary controlling the action.
- **AVERRAIL:** supplies test cases, exercises the selected implementation, and records what happened.

AVERRAIL does not currently provide a general PDP or PEP. AVR-001 is a test harness for one existing on-chain enforcer.

| Component | Responsibility | 1.0 candidate status |
|---|---|---|
| Test pack | Allowed, denied, malformed, and boundary cases | AVR-001 implemented |
| Target adapter | Connects tests to the selected implementation | One local EVM target; general contract is future work |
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

### 3.5 CI status

The repository includes a GitHub Actions workflow for the Python tests, baseline Foundry suite, custom scenarios, and guided CLI paths. The exact result of the current candidate workflow should be checked in GitHub before describing the candidate as fully green. CI is not an independent review and does not prove complete coverage.

## 4. Architecture

~~~text
User entry: Quick demo / Guided CLI / Advanced JSON
                    |
                    v
             Bounded scenarios
                    |
                    v
               AVR-001 test pack
                    |
                    v
        Local EVM adapter + Foundry
                    |
                    v
       JUnit + JSON + input snapshot
~~~

Each result should be traceable to the AVERRAIL commit, upstream repository and resolved commit, test pack and scenario input, toolchain version, and individual outcomes. A report is an account of what the runner observed—not a security certificate.

## 5. Planned A2A test experiment

A2A defines an existing model for agent discovery, messages, and tasks. The receiving A2A server authenticates incoming requests and authorizes them according to its own implementation and policies. AVERRAIL should test that real authorization boundary rather than define another task or transport protocol.

A first local experiment should:

1. Set up two local agents and one bounded task handoff.
2. Identify a protected action performed by the receiving agent.
3. Exercise the receiver's configured authentication and authorization checks before the protected action.
4. Test permitted and rejected requests, plus missing or insufficient authorization where supported by the chosen implementation.
5. Preserve the implementation version, inputs, policy assumptions, decisions, and observed results.

The A2A <code>TASK_STATE_AUTH_REQUIRED</code> state indicates that additional authorization is required during task processing. The state itself does not define or grant permission for a particular operation; the agent implementation remains responsible for the authorization scope and its enforcement. See the [A2A v1.0.1 specification](https://a2a-protocol.org/v1.0.1/specification/).

This experiment is planned only. No A2A adapter or A2A test pack is included in the current candidate.

## 6. Other protocol targets

An MCP integration may be considered if a concrete local server or gateway provides a reproducible permission boundary. Any future test must exercise the actual enforcement point and account for its transport and authorization configuration. No MCP integration is included in this candidate.

## 7. Security model and limitations

AVR-001 tests permission validation for one upstream enforcer and a small set of cases. It does not test every input, delegation configuration, smart-account implementation, live network state, arbitrary agents or tool servers, execution outcomes, or postconditions.

A passing result means only that the stated assertions matched the targeted implementation under the recorded conditions. AVERRAIL must not request wallet secrets, sign or broadcast transactions, run untrusted user-supplied source code, claim universal agent safety, or describe a result as certification.

## 8. Release boundary and next steps

AVERRAIL 1.0 is a local developer test kit. It is not a hosted web testing service, general-purpose runtime firewall or PDP/PEP, MCP/A2A integration, universal agent safety score, security certification, wallet custody service, or transaction signing service.

The next steps are independent reproduction and review of AVR-001, followed by a small adapter design and a reproducible local A2A authorization experiment. Each step should be completed and reviewed before the scope expands.
