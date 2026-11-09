# AVERRAIL Product Architecture

**Product and technical boundaries · Draft v0.4 · 9 November 2026**

## Product definition

**AVERRAIL is being built toward a portable permission-assurance layer for agentic systems.**

Its job is to make permission behavior around agent-authorized actions testable, explainable, and reproducible.

**Today:** AVERRAIL 1.0 is a local conformance-testing toolkit. AVR-001 tests one real Solidity enforcer with built-in, guided, and advanced scenario entry points.

**Later:** adapters may test policy decisions and runtime enforcement at agent-tool and agent-to-agent boundaries. These are future capabilities, not current features.

## The problem AVERRAIL owns

When an agent asks a tool, account, or service to do something, the system needs to decide whether that action is permitted and enforce the decision at the real boundary.

Developers need evidence that the system:
- allows actions that the policy permits;
- rejects actions outside the policy;
- handles missing, expired, or insufficient authorization correctly;
- records which implementation and policy version produced the decision.

AVERRAIL verifies this behavior. It does not replace the application that owns the data, identity, policy, or action.

## The architecture: three roles

~~~text
Policy / authorization decision
   Existing app logic, OPA, Cedar, or another PDP
                    |
                    v
Actual enforcement point (PEP)
   MCP server, gateway, smart account, or service
                    |
          AVERRAIL tests this path
                    |
                    v
Test pack -> Adapter -> Runner -> Evidence report
~~~

- **Policy Decision Point (PDP):** evaluates a request and returns an allow/deny decision. This may be an application's own logic or an existing engine.
- **Policy Enforcement Point (PEP):** blocks or allows the real action. The connected server, gateway, wallet/account, or service remains responsible for enforcement.
- **AVERRAIL:** supplies test cases, exercises the actual decision/enforcement path, and records reproducible evidence.

A policy decision without enforcement is not enough. A test of a policy engine in isolation does not prove that a production tool server actually applies that decision. Future adapters must make the tested boundary explicit.

## The four modules AVERRAIL builds

| Module | Responsibility | Current status |
|---|---|---|
| **Test packs** | Allowed, denied, malformed, and boundary cases | AVR-001 implemented |
| **Adapters** | Connect test cases to real PDP/PEP implementations | Local EVM adapter implemented; common contract not yet stable |
| **Runner** | Execute in a controlled environment and clean up | Foundry runner implemented |
| **Evidence** | Record versions, inputs, test results, and limits | JUnit and JSON reports implemented; custom input snapshot retained |

## User entry points in 1.0

The first release does not require users to author JSON.

~~~text
python3 scripts/averrail.py
   |
   +-- Quick demo
   |     Uses two deterministic fixture addresses
   |
   +-- Guided test
   |     User enters one allowed and one blocked target
   |
   +-- Baseline suite
         Runs the seven built-in conformance cases
                 |
                 v
      Bounded scenario JSON (generated internally)
                 |
                 v
      Foundry against pinned upstream source
                 |
                 v
      JUnit + JSON report + scenario input snapshot
~~~

Advanced users may continue to provide a bounded JSON scenario file directly. Both entry paths use the same schema validation and Solidity test generator. Arbitrary Solidity or shell commands are not accepted as scenario input.

The guided workflow currently needs Git, Python 3, and Foundry in a local development environment. **There is no hosted browser-based test runner in 1.0.** A future web interface would need a secure execution service; a static page alone cannot execute Foundry.

## Standards and integrations

### MCP — agent to tools

MCP standardizes tool/resource interaction. Its 2026-07-28 release adds method and tool-name headers for Streamable HTTP routing and improves authorization hardening. Authorization behavior still depends on deployment and transport: AVERRAIL must test the actual server or gateway policy, not assume every MCP server shares one per-tool authorization model.

**Planned experiment:** a local MCP server with one public tool and one protected tool; test no credentials, valid credentials, insufficient scope, and malformed requests.

### A2A — agent to agent

A2A standardizes agent discovery and task/message/artifact exchange. Its server authorizes authenticated requests using implementation-specific policies. The <code>TASK_STATE_AUTH_REQUIRED</code> state requests further authorization but does not itself grant permission to perform an operation.

**Planned experiment:** a local pair of A2A agents where one delegates a bounded task; test whether the receiving agent checks the actual authorization before performing a protected action. Reuse A2A's task lifecycle—do not invent another task protocol.

### Policy engines — do not invent a DSL yet

OPA and Cedar are candidates, not decisions:
- OPA is a general-purpose policy engine that separates decision-making from enforcement.
- Cedar is an authorization-specific engine with explicit principal, action, resource, and context inputs.

Build a small comparable test set and evaluate both against a real developer use case before choosing an integration. The first goal is an adapter, not a new policy language.

## Product sequence

1. **Prove AVR-001.** Independent reproduction and careful review of the current test assumptions.
2. **Stabilize adapters.** Define a minimal interface and compare policy-engine integration options.
3. **Test a real MCP boundary.** One local server/gateway, a small set of tools, clear allow/deny cases.
4. **Test a real A2A handoff.** Reuse the existing task model and verify permission at the action boundary.
5. **Open the ecosystem.** Third-party test packs, discovery, and eventually an exchange only if real usage justifies them.

The long-term opportunity is a shared trust and evidence layer that independent developers and agent builders can extend. A directory, work-commissioning marketplace, or paid exchange is a later business hypothesis—not part of the current MVP.

## Non-goals for 1.0

- A new agent communication or task protocol.
- A custom policy language.
- A universal agent safety score.
- A general-purpose runtime firewall.
- Wallet custody, private-key handling, or transaction broadcasting.
- Hosted agent execution or browser-based testing.
- A marketplace, payment rail, token, or escrow service.

## Design rules

- **One core job:** test real permission decisions and enforcement.
- **Real targets only:** do not present a mock as upstream conformance.
- **Least privilege:** test explicit actor, action, resource, and context boundaries.
- **Evidence over badges:** show the tested conditions and limitations.
- **Reuse standards:** MCP for tool interaction; A2A for agent-to-agent tasks.
- **No premature abstraction:** stabilize one real adapter before generalizing.
- **Local-first:** core tests must remain runnable without paid APIs or hosted infrastructure.

## Success criterion

A developer unfamiliar with AVERRAIL can start with the guided CLI without writing JSON, run AVR-001, inspect the report and exact scenario snapshot, and explain exactly what the result proves. The next adapter is added only when a real developer use case and reproducible test target have been identified.
