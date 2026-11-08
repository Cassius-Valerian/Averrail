# AVERRAIL
## A Testable Permission Layer for AI-Agent Wallet Infrastructure

**Technical Whitepaper · Draft v0.1 · 8 November 2026**

**Status:** Design document for an early developer-tool project. This paper describes the problem, principles, and initial test method. It does not claim that all proposed capabilities have been implemented.

---

## Abstract

AI agents can increasingly request actions through wallets and smart-account systems. Those actions are constrained by permission mechanisms: rules that determine which operations are allowed, which are rejected, and under what conditions.

A permission mechanism is only useful if its behavior can be independently tested. Configuration, documentation, and intended policy are not substitutes for executable evidence.

AVERRAIL is an open-source effort to make wallet permission behavior **testable, reproducible, and understandable**. It begins with a deliberately narrow conformance suite for MetaMask Delegation Framework's `AllowedTargetsEnforcer`. The initial kit runs tests against the upstream Solidity implementation in Foundry's local EVM.

AVERRAIL does not begin by acting as a wallet, transaction relay, or universal policy engine. Its first objective is smaller: provide repeatable evidence about the behavior of a specific permission enforcer under explicitly stated conditions.

## 1. The problem

Agentic software changes the relationship between software and authorization. A conventional application often asks a person to initiate each action. An AI agent may instead select tools, construct requests, and ask an account system to perform an operation.

This makes permission boundaries especially important. A policy may appear clear in a user interface or configuration file, while the actual enforcement behavior depends on contract logic, call types, execution modes, encoded terms, and integration details.

Developers therefore need to distinguish three questions:

1. **Permission validation:** does the rule accept or reject the requested operation?
2. **Execution outcome:** does the operation actually execute?
3. **Postcondition outcome:** does the expected resulting state occur?

These are related but not interchangeable. A permission check can pass while execution later fails. An operation can execute while failing to produce the state a developer expected.

AVERRAIL's first milestone addresses the first question only.

## 2. Design objective

AVERRAIL aims to provide small, independently reproducible conformance tests for permission-enforcement behavior.

The initial design principles are:

- **Executable evidence:** assertions run against the real upstream implementation, not a hand-written substitute.
- **Reproducibility:** record the upstream version or ref used for each run.
- **Narrow scope:** test one enforcer and clearly defined behavior before expanding.
- **Explicit boundaries:** state what a passing test proves—and what it does not prove.
- **Developer usability:** provide a runnable test kit and clear instructions.
- **No custody:** do not collect or manage private keys, seed phrases, or wallet credentials.

## 3. Initial scope: AVR-001

### 3.1 Target

AVR-001 targets MetaMask Delegation Framework's `AllowedTargetsEnforcer`, using upstream ref `v1.3.0` as its default test target.

The test suite is written in Solidity and executed with Foundry. The runner obtains the upstream repository, places the AVERRAIL test in its Foundry test tree, and invokes `forge test`.

### 3.2 Test matrix

| Case | Input condition | Expected result |
|---|---|---|
| Allowed target | Target is present in allowed terms | Accept |
| Second allowed target | Another listed target is selected | Accept |
| Disallowed target | Target is not in allowed terms | Revert |
| Empty terms | No allowed target is provided | Revert |
| Malformed terms | Terms length is not a valid packed-address length | Revert |
| Batch call type | Unsupported batch call type is supplied | Revert |
| Try execution mode | Unsupported try execution mode is supplied | Revert |

The assertions are specific to the targeted upstream implementation and selected ref. If upstream behavior changes, the test assumptions must be reviewed rather than silently carried forward.

### 3.3 Execution flow

```mermaid
flowchart TD
    A["AVERRAIL AVR-001"] --> B["Pinned upstream source"]
    B --> C["Foundry project"]
    C --> D["AVERRAIL Solidity assertions"]
    D --> E["Local EVM execution"]
    E --> F["Pass / fail result"]
    F --> G["Record upstream ref and tool versions"]
```

The test runner uses a temporary working directory and removes it on exit. The tests do not require a live wallet or transaction broadcast.

## 4. Result semantics

A conformance result must be interpreted within its test boundary.

### Permission validation

This is the current AVR-001 layer. It checks whether the enforcer accepts or rejects the tested operation according to the assertions.

### Execution outcome

This is a separate layer. A permission rule accepting an operation does not establish that the operation will execute successfully. Runtime state, account behavior, gas, other contracts, and other conditions may affect execution.

### Postcondition outcome

This is also separate. Even successful execution does not automatically establish that the intended state change occurred. A future AVERRAIL design may test explicit postconditions, but AVR-001 does not currently do so.

AVERRAIL reports and documentation must not collapse these layers into one generic “safe” or “successful” label.

## 5. Threat model and limitations

AVR-001 is a conformance test kit, not a complete security model.

It can help reveal mismatches between expected and observed behavior for the test cases it contains. It cannot establish the absence of vulnerabilities, prove all possible inputs safe, or certify an entire wallet or delegation framework.

The current test scope does not cover:
- every possible encoding or malformed input;
- every enforcer or delegation configuration;
- every smart-account implementation;
- live chain state or network conditions;
- transaction signing, submission, or settlement;
- all execution outcomes or postconditions;
- interactions among multiple enforcers beyond the tested cases.

A passing result should always be accompanied by the tested upstream ref and relevant toolchain information. Independent review and broader testing remain necessary.

## 6. What AVERRAIL is—and is not

**AVERRAIL is:**
- a developer-oriented conformance-testing project;
- an effort to make permission behavior reproducible;
- a place to publish explicit test cases and their boundaries;
- initially focused on a narrow, real upstream contract implementation.

**AVERRAIL is not currently:**
- a wallet or smart account;
- a key-management or custody system;
- a transaction relay or signing service;
- a universal runtime enforcement proxy;
- an audit firm or security certification;
- proof that an AI agent or transaction is safe.

This distinction is a core product constraint, not a temporary disclaimer.

## 7. Roadmap

The roadmap is organized around evidence rather than speculative feature breadth.

### Phase 1 — Reproducible first test kit
- Complete AVR-001 test coverage and review its assumptions.
- Ensure a clean environment can run the standalone script.
- Record upstream ref and toolchain versions.
- Publish clear limitations and reproduction instructions.

### Phase 2 — Machine-readable evidence
- Design a stable JSON result format.
- Include test identifier, upstream repository/ref, tool versions, test counts, and pass/fail outcomes.
- Keep permission validation separate from execution and postcondition reporting.

### Phase 3 — Additional enforcers
- Select additional enforcers based on developer demand and review.
- Add positive, negative, malformed-input, and boundary cases where appropriate.
- Avoid claiming broad coverage from a small test matrix.

### Phase 4 — Developer integration
- Evaluate CI-friendly output and reusable test interfaces.
- Consider broader framework coverage only when the test model remains clear and independently reproducible.

No phase is considered complete solely because a feature has been proposed or documented.

## 8. Open questions

The following questions require implementation evidence and external feedback:

1. Which permission behaviors are most difficult for developers to test today?
2. Which result fields are essential for comparing runs across versions?
3. Which additional enforcers have stable, testable interfaces?
4. How should AVERRAIL represent unsupported or not-yet-tested behavior?
5. What is the smallest useful integration format for existing developer workflows?

## 9. Conclusion

Permission systems are meaningful only when their behavior can be examined. AVERRAIL begins with a small, falsifiable proposition: a developer should be able to run a known set of tests against a known permission enforcer and independently reproduce the result.

The first milestone is intentionally narrow. Its value depends on correctness, transparency, and reproducibility—not on the number of features claimed.

**AVERRAIL — Permission rules should be testable.**

---

### References

- MetaMask Delegation Framework — `AllowedTargetsEnforcer.sol`: https://github.com/MetaMask/delegation-framework/blob/v1.3.0/src/enforcers/AllowedTargetsEnforcer.sol
- MetaMask Delegation Framework repository: https://github.com/MetaMask/delegation-framework
- Foundry documentation: https://book.getfoundry.sh/

### Version history

- **Draft v0.1 — 8 November 2026:** Initial problem statement, design principles, AVR-001 scope, result semantics, limitations, and roadmap.
