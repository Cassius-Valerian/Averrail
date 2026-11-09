# AVERRAIL
## Permission Conformance for Agent-Authorized Actions

**Technical whitepaper · Draft v0.2 · 9 November 2026**

**Status:** Product and technical direction for an early developer-tool project. The current implementation is narrower than the long-term direction described here. Proposed integrations are labelled as future work.

---

## Abstract

AI agents increasingly interact with external tools, accounts, and services. Each connection creates a permission boundary: which action may be requested, by whom, against which target, and under what conditions.

AVERRAIL is being developed toward a **portable permission-assurance layer for agentic systems**. Its intended job is to help developers define permission expectations, test the real components that make or enforce authorization decisions, and preserve evidence that can be independently reviewed.

The current product is the first, deliberately narrow part of that vision: a local conformance-testing toolkit. Its first test pack, AVR-001, targets MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> against the pinned upstream Solidity implementation in a local Foundry EVM.

The long-term thesis is broader than a Solidity test suite, but narrower than a universal agent platform: **make permission behavior around agent-authorized actions testable, explainable, and portable across real enforcement points.** AVERRAIL will integrate with MCP and A2A rather than replace their communication and task models. It is not currently a runtime permission service, agent benchmark, or security certification.

## 1. The problem

An agent may choose a tool, construct a request, or initiate an action through a connected account. A developer may define limits in configuration or interface code, but that intention is only meaningful if the enforcement component behaves accordingly.

A useful verification process must distinguish three layers:

1. **Permission validation:** did the enforcement component accept or reject the request according to the policy?
2. **Execution outcome:** did the requested operation actually execute?
3. **Postcondition:** did execution produce the intended resulting state?

These layers are related but not interchangeable. Permission validation can succeed while execution later fails. Execution can complete without producing the desired state.

A test report must not collapse these questions into one generic “safe” or “successful” label.

## 2. AVERRAIL's role

AVERRAIL's core job is to verify the behavior of a permission boundary—not to decide whether an AI agent is intelligent or generally safe.

Keep three roles separate:

1. **Policy Decision Point (PDP):** evaluates a request and returns an allow/deny decision. This may be an application's own logic or an existing engine.
2. **Policy Enforcement Point (PEP):** sits at the actual boundary—such as a tool server, gateway, smart account, or service—and must enforce the decision before the action proceeds.
3. **AVERRAIL verification layer:** supplies test cases, exercises the real decision/enforcement path, and records what happened.

AVERRAIL does not currently provide a general PDP or PEP. AVR-001 is a test harness for one existing on-chain enforcer.

The product is organized around four simple components:

| Component | Responsibility |
|---|---|
| **Test pack** | Defines allowed, denied, malformed, and boundary cases |
| **Adapter** | Connects the test pack to the real enforcement implementation |
| **Runner** | Executes the cases in a controlled environment |
| **Evidence report** | Records the implementation version, toolchain, cases, and outcomes |

The current adapter is a local EVM integration for one MetaMask enforcer. Additional adapters should be added only when their behavior can be tested against a real implementation and their limits can be explained.

## 3. Current implementation: AVR-001

### 3.1 Target and method

AVR-001 tests MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code>, using upstream ref <code>v1.3.0</code> by default.

The runner:
1. clones the upstream repository at the selected ref;
2. fetches its required submodules;
3. copies the AVERRAIL test into the upstream Foundry project;
4. executes the assertions using Foundry's local EVM;
5. writes JUnit XML and a versioned JSON report;
6. deletes the temporary upstream checkout on exit.

No live wallet, private key, transaction signature, mainnet connection, or real asset is involved.

### 3.2 Current test coverage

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

The custom scenario input is bounded JSON describing target addresses and expected allow/deny results. It is validated before a temporary Solidity test is generated. It does not accept arbitrary Solidity source.

### 3.3 Verified cloud run

GitHub Actions run [#47](https://github.com/Cassius-Valerian/Averrail/actions/runs/42597042265) completed successfully in a hosted Ubuntu environment:

- 16 Python unit tests passed.
- 7 baseline Foundry tests passed.
- 9 Foundry tests passed in the custom-scenario run (7 inherited baseline tests plus 2 generated scenarios).
- The custom report's scenario filename, SHA-256, schema version, scenario count, and IDs were checked in CI.

This is evidence that the current test workflow executes successfully in that environment. It is not independent security review or proof of complete coverage.

## 4. Architecture

The current architecture is intentionally small:

~~~text
Developer test expectations
            |
            v
         Test pack
            |
            v
         Adapter  <---- real target implementation
            |
            v
       Local runner
            |
            v
    JUnit + JSON evidence
~~~

Each result should be traceable to:
- the AVERRAIL commit;
- the upstream repository and ref, including the resolved commit;
- the test pack and scenario input;
- the test toolchain version;
- the individual test outcomes.

The evidence report is an account of what the runner observed. It is not a security certificate and must preserve the difference between permission validation, execution, and postcondition results.

## 5. Interoperability: use existing standards

AVERRAIL should not create a competing agent communication, discovery, or task protocol.

### 5.1 MCP: test the actual tool boundary

MCP standardizes how AI applications interact with servers that expose tools and resources. The 2026-07-28 specification adds <code>Mcp-Method</code> and <code>Mcp-Name</code> headers for Streamable HTTP requests, allowing gateways to route and meter requests using method and tool names. It also hardens authorization-server and credential handling.

MCP authorization is transport-specific. Its standard authorization flow applies to supported HTTP deployments; STDIO deployments use a different credential model. A future AVERRAIL MCP adapter must test the server or gateway's actual configured enforcement point. It must not assume that every MCP server has the same per-tool authorization behavior.

A practical first experiment is a local server with two tools: one public/read-only tool and one protected tool. Test anonymous access, an authorized caller, an insufficient-scope caller, and a malformed request. Record the exact server configuration and decision. Do not connect a live external account.

### 5.2 A2A: test delegated authority around existing tasks

A2A standardizes communication between independent agents, including Agent Cards, messages, tasks, and artifacts. Its specification requires servers to authenticate requests and authorize them using their own policies. A2A also defines <code>TASK_STATE_AUTH_REQUIRED</code> for an agent that needs further authorization during a task.

That task state is not itself an authorization grant. The meaning, scope, validity, and revocation behavior of any resulting credential or decision remain defined by the implementation, issuer, or extension. This is a concrete area where AVERRAIL could eventually test whether delegated authority is checked at the actual action boundary.

AVERRAIL should reuse A2A's Agent Cards, task lifecycle, and messages. It should not create another task manifest or transport protocol.

### 5.3 Policy engines: evaluate before choosing

AVERRAIL should not invent a policy language in the MVP. Two candidates deserve a small, evidence-based comparison:

- **OPA** is a general-purpose policy engine. It separates policy decision-making from enforcement and accepts structured input from the calling application.
- **Cedar** is an authorization-specific policy language and engine. Its request model explicitly considers principal, action, resource, and context (PARC), and returns an allow/deny decision with determining policies.

These tools solve adjacent but not identical problems. AVERRAIL should first build comparable allow/deny test cases for one real use case, then evaluate developer experience, integration effort, explainability, performance, and operational complexity. No engine has been selected.

### 5.4 Boundary of responsibility

| Concern | Primary responsibility |
|---|---|
| Agent tool and resource interaction | MCP |
| Agent discovery and agent-to-agent task communication | A2A |
| Policy decision | Application or chosen PDP, potentially OPA/Cedar |
| Action enforcement | Actual tool server, gateway, smart account, or service (PEP) |
| Conformance tests and reproducible evidence | AVERRAIL |

AVERRAIL's value must come from verifying the real decision/enforcement path—not renaming existing protocol features.

## 6. Security model and limitations

AVR-001 currently tests permission validation for one upstream enforcer and a small set of cases. It does not test:
- every possible input or encoding;
- every enforcer or delegation configuration;
- every smart-account implementation;
- live network state or transaction settlement;
- the behavior of arbitrary AI agents or MCP servers;
- every execution outcome or postcondition;
- interactions among multiple policy components beyond the selected tests.

A passing result means only that the stated assertions matched the targeted implementation under the recorded conditions.

AVERRAIL must not:
- request or store wallet secrets;
- sign or broadcast transactions;
- run untrusted user-supplied source code;
- claim universal agent safety or security certification;
- label a capability as “verified” without disclosing the exact checks, versions, and limitations.

Future runtime integrations must enforce least privilege, explicit authorization, safe defaults, and clear human approval boundaries for sensitive actions.

## 7. Product roadmap

The roadmap is staged so each layer depends on evidence from the previous one.

### Stage 1 — Reproducible test kit (current)
- Keep AVR-001 stable and independently reproducible.
- Review its test assumptions against the pinned upstream source.
- Improve negative and boundary coverage.
- Keep reports versioned and traceable.

### Stage 2 — Stable adapter and policy-engine evaluation
- Define the smallest adapter contract needed to test a real decision/enforcement point.
- Build one comparable allow/deny scenario set.
- Evaluate OPA and Cedar without selecting or wrapping both into a new AVERRAIL policy language.
- Standardize the evidence fields required across adapters.

### Stage 3 — One real MCP integration
- Build a local MCP server/gateway fixture with a public tool and a protected tool.
- Exercise the actual authorization boundary with allowed, denied, insufficient-scope, and malformed requests.
- Test HTTP and STDIO separately where relevant; do not treat their authorization models as interchangeable.

### Stage 4 — One real A2A handoff integration
- Use A2A Agent Cards, tasks, and messages as defined by the protocol.
- Test whether application-specific authorization is checked before a delegated action.
- Test the meaning and limits of an <code>AUTH_REQUIRED</code> transition without treating it as permission by itself.

### Stage 5 — Extension ecosystem (long-term hypothesis)
- Allow developers to publish and maintain additional test packs and adapters.
- Consider discovery, team tooling, or a service exchange only after the verification layer has real adoption and reliable evidence.
- Treat paid task fulfilment and an agent marketplace as business hypotheses, not current product capabilities.

## 8. What AVERRAIL is not

At this stage, AVERRAIL is not:
- a wallet or custody service;
- a transaction relay or signing system;
- a general-purpose runtime firewall;
- an agent intelligence benchmark;
- a universal identity or reputation network;
- an agent-to-agent transport protocol;
- a marketplace or payment processor;
- an audit firm or security certification.

## 9. Conclusion

The first milestone is intentionally modest: let a developer run a known test pack against a known permission implementation and reproduce the result.

If AVERRAIL can make that workflow reliable, it can earn the right to expand into additional agent-tool and agent-to-agent integrations. The platform should grow from verified use cases—not from a large protocol drafted before real users need it.

**AVERRAIL — Test the permission boundary. Keep the evidence.**

---

## References

- [MetaMask Delegation Framework — AllowedTargetsEnforcer at v1.3.0](https://github.com/MetaMask/delegation-framework/blob/v1.3.0/src/enforcers/AllowedTargetsEnforcer.sol)
- [Foundry documentation](https://book.getfoundry.sh/)
- [A2A Protocol specification v1.0.0](https://a2a-protocol.org/v1.0.0/specification/)
- [MCP 2026-07-28 specification release notes](https://blog.modelcontextprotocol.io/posts/2026-07-28/)
- [MCP authorization specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- [OPA documentation](https://www.openpolicyagent.org/docs)
- [Cedar authorization model](https://docs.cedarpolicy.com/auth/authorization.html)

**Document history:** v0.3 · 9 November 2026 · Clarified the long-term permission-assurance vision, separated policy decision from enforcement, added a standards-based MCP/A2A boundary, and added an evidence-led OPA/Cedar evaluation without committing to a custom policy language.
