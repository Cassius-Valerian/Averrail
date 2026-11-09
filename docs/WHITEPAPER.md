# AVERRAIL
## Permission Conformance for Agent-Authorized Actions

**Technical whitepaper · Draft v0.2 · 9 November 2026**

**Status:** Product and technical direction for an early developer-tool project. The current implementation is narrower than the long-term direction described here. Proposed integrations are labelled as future work.

---

## Abstract

AI agents increasingly interact with external tools, accounts, and services. Each connection creates a permission boundary: which action may be requested, by whom, against which target, and under what conditions.

AVERRAIL is a developer toolkit for testing permission-enforcement behavior and producing reproducible evidence. Its first test pack, AVR-001, targets MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> and runs assertions against the pinned upstream Solidity implementation in a local Foundry EVM.

The product thesis is deliberately narrow: **permission expectations should be executable tests, and test results should carry enough provenance to be independently reproduced.**

AVERRAIL is not a new agent transport protocol, a general-purpose agent benchmark, or a security certification. It intends to integrate with existing standards such as MCP and A2A where those standards provide the right communication and tool interfaces.

## 1. The problem

An agent may choose a tool, construct a request, or initiate an action through a connected account. A developer may define limits in configuration or interface code, but that intention is only meaningful if the enforcement component behaves accordingly.

A useful verification process must distinguish three layers:

1. **Permission validation:** did the enforcement component accept or reject the request according to the policy?
2. **Execution outcome:** did the requested operation actually execute?
3. **Postcondition:** did execution produce the intended resulting state?

These layers are related but not interchangeable. Permission validation can succeed while execution later fails. Execution can complete without producing the desired state.

A test report must not collapse these questions into one generic “safe” or “successful” label.

## 2. AVERRAIL's role

AVERRAIL's core job is to test a permission boundary, not to decide whether an AI agent is intelligent, trustworthy, or generally safe.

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

GitHub Actions run [#44](https://github.com/Cassius-Valerian/Averrail/actions/runs/42535808518) completed successfully in a hosted Ubuntu environment:

- 25 Python unit tests passed.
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

AVERRAIL should not create a competing agent communication standard.

### 5.1 MCP

The Model Context Protocol standardizes how AI applications connect to servers that expose tools and resources. Its authorization specification defines an authorization model for supported HTTP-based transports.

A future AVERRAIL MCP adapter could test whether a configured tool policy and its enforcement implementation behave as expected. It would not replace MCP's message format or authorization flow.

### 5.2 A2A

The Agent2Agent protocol standardizes communication between independent agent systems, including agent discovery, messages, tasks, and artifacts.

A future AVERRAIL A2A integration could examine permission and delegation boundaries around task handoffs and attach verifiable policy evidence to an existing workflow. A2A should remain responsible for agent communication and task lifecycle; AVERRAIL should focus on policy checks and evidence.

### 5.3 Boundary of responsibility

| Concern | Primary responsibility |
|---|---|
| Tool and resource interaction | MCP |
| Agent discovery and agent-to-agent task communication | A2A |
| Permission-policy test cases and conformance evidence | AVERRAIL |
| Actual runtime enforcement | The connected wallet, server, account, or agent platform |

These standards and systems are complementary. AVERRAIL's value must come from useful verification and evidence, not from renaming existing protocol features.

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

### Stage 2 — Stable adapter interface
- Define the smallest interface required for a new enforcement target.
- Keep scenario definitions independent of adapter-specific code where practical.
- Add a second target only when there is a concrete developer use case.

### Stage 3 — Agent-tool integration
- Evaluate an MCP permission-testing adapter.
- Test against a real local MCP server and its actual authorization configuration.
- Separate declared tool metadata from observed enforcement behavior.

### Stage 4 — Agent-to-agent integration
- Evaluate policy and delegation evidence around A2A task handoffs.
- Reuse A2A task and message semantics rather than creating a competing task protocol.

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
- [MCP authorization specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)

**Document history:** v0.2 · 9 November 2026 · Consolidated product scope, clarified standards boundaries, removed the experimental custom task-manifest proposal, and aligned roadmap with the implemented test kit.
