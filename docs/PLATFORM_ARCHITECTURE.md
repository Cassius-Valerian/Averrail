# AVERRAIL Product Architecture

**Product and technical boundaries · Draft v0.5 · 10 November 2026**

## Product definition

AVERRAIL is a local developer toolkit for testing permission-enforcement behavior.

**Current implementation:** the 1.0 candidate runs AVR-001 against MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code>. It includes a guided CLI, a bounded advanced scenario path, a local Foundry runner, and reproducible reports.

**Planned experiment:** a local A2A two-agent handoff that tests the receiving agent's authorization decision before a protected action. This integration has not been implemented.

## The problem being tested

A system may define an authorization policy, but the action is protected only when the real enforcement point applies that policy.

It is important to distinguish:

- **Policy decision:** whether a request is allowed or denied.
- **Enforcement:** whether the component controlling the action actually applies that decision.
- **Execution outcome:** whether the operation ran.
- **Postcondition:** whether the resulting state is correct.

AVR-001 currently tests permission validation for one on-chain enforcer. It does not test execution outcomes or postconditions.

## The roles

~~~text
Policy decision
   Application logic or an existing policy engine
                    |
                    v
Actual enforcement point
   The component that allows or blocks the action
                    |
          AVERRAIL tests this behavior
                    |
                    v
Test cases -> Local runner -> Evidence report
~~~

- **Policy Decision Point (PDP):** evaluates a request and returns an allow/deny decision. This may be application logic or an existing policy engine.
- **Policy Enforcement Point (PEP):** applies the decision at the boundary that controls the action.
- **AVERRAIL:** supplies test cases, exercises the selected target, and records the observed results and limitations.

AVERRAIL does not currently provide a general PDP or PEP. The application, agent server, gateway, wallet/account, or service remains responsible for its own policy and enforcement.

## Current components

| Component | Responsibility | Candidate status |
|---|---|---|
| Test pack | Allowed, denied, malformed, and boundary cases | AVR-001 implemented |
| Target adapter | Connects a test to the selected implementation | Local EVM/Foundry path implemented; general interface not yet stable |
| Runner | Executes cases in a controlled environment | Foundry runner implemented |
| Evidence | Records versions, inputs, test results, and limits | JUnit and JSON reports; custom input snapshot retained |

## User entry points

Run:

~~~bash
python3 scripts/averrail.py
~~~

The menu provides:

- **Quick demo:** runs a built-in example with an allowed and a blocked target.
- **Guided test:** accepts one target to allow and one to block.
- **Baseline suite:** runs the seven built-in conformance cases.

The guided workflow generates bounded JSON internally, validates it, and passes it through the same scenario generator and Foundry runner used by the advanced path. Users do not need to author JSON.

Advanced users may provide a bounded JSON scenario file directly. Arbitrary Solidity source and shell commands are not accepted as scenario input.

The workflow requires Git, Python 3, and Foundry in a local development environment. There is no hosted browser-based test runner in the 1.0 candidate.

## A2A integration experiment

A2A provides an existing model for agent discovery, messages, and tasks. AVERRAIL should test the authorization behavior of a real receiving agent rather than define another task or transport protocol.

The first experiment should remain small:

1. Run two local agents and establish one task handoff.
2. Identify one protected action on the receiving agent.
3. Exercise the receiver's configured authentication and authorization checks before that action.
4. Test permitted and rejected requests, plus missing or insufficient authorization where the chosen implementation supports those cases.
5. Record the A2A implementation version, policy assumptions, test inputs, decision, and observed outcome.

The A2A <code>TASK_STATE_AUTH_REQUIRED</code> state indicates that further authorization is required during a task. The state alone does not grant permission for a particular operation. The receiving implementation remains responsible for defining and checking the scope of any authorization. See the [A2A v1.0.1 specification](https://a2a-protocol.org/v1.0.1/specification/).

This is a planned experiment only. AVERRAIL does not currently include an A2A adapter or test pack.

## MCP

MCP is a possible later target if a concrete local server or gateway exposes a reproducible permission boundary. Any test must exercise the actual enforcement point and account for the deployment's transport and authorization configuration. No MCP integration is included in this candidate.

## Design rules

- **Test the real target:** do not present a mock as upstream conformance.
- **Name the boundary:** state which component makes or enforces the decision.
- **Least privilege:** test explicit identities, actions, resources, and scopes where the target exposes them.
- **Evidence over claims:** report the tested conditions and limitations.
- **Reuse standards:** use A2A's task model for A2A tests; do not create a competing protocol.
- **Avoid premature abstraction:** stabilize an adapter only after a second real target is selected.
- **Local-first:** keep the initial tests runnable without paid APIs or hosted infrastructure.

## Success criteria

A developer unfamiliar with AVERRAIL can run the guided CLI without writing JSON, inspect the report and exact scenario snapshot, and explain exactly what AVR-001 proves and does not prove.

The A2A experiment should proceed only when another developer can run the same local test and reproduce its evidence.
