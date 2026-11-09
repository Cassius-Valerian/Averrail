# AVERRAIL Roadmap

The roadmap is evidence-led. A stage is complete only when its output runs and can be independently checked.

## Stage 1 — Make AVR-001 reproducible (current)

**Goal:** A dependable local conformance test kit for MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> at upstream ref <code>v1.3.0</code>.

- [x] Pin the initial upstream target.
- [x] Add seven baseline Solidity cases.
- [x] Add a standalone Foundry runner.
- [x] Generate bounded custom scenarios from JSON.
- [x] Produce JUnit XML and a versioned JSON report.
- [x] Verify Python, baseline, and custom-scenario tests in GitHub Actions.
- [ ] Independently reproduce AVR-001 outside the maintainer's workflow.
- [ ] Obtain an independent review of test assumptions against the pinned upstream implementation.
- [ ] Expand negative and boundary coverage where evidence supports it.

## Stage 2 — Stabilize the adapter interface

- [ ] Define a small, documented adapter contract.
- [ ] Separate portable test-case intent from target-specific execution details.
- [ ] Standardize evidence fields across adapters.
- [ ] Add compatibility and regression tests for the adapter interface.

## Stage 3 — First agent-tool integration

- [ ] Select one concrete MCP permission use case.
- [ ] Build a local test fixture using a real MCP server and its configured tools.
- [ ] Test allowed, denied, missing-scope, and malformed requests.
- [ ] Keep MCP transport and authorization semantics intact; AVERRAIL adds test coverage and evidence.

## Stage 4 — Agent-to-agent integration

- [ ] Select one concrete A2A task-handoff use case.
- [ ] Test permission scope and delegation evidence around the handoff.
- [ ] Reuse A2A discovery, message, task, and artifact semantics.
- [ ] Avoid introducing a competing A2A task protocol.

## Stage 5 — Extension ecosystem (long-term)

- [ ] Document how independent developers can contribute test packs and adapters.
- [ ] Consider a registry or directory only after there are useful third-party extensions.
- [ ] Consider a service exchange only after there is evidence of demand and trustworthy task-result evidence.

## Explicit non-goals for the current MVP

- Wallet or key custody.
- Transaction signing or broadcasting.
- Mainnet operations or handling real assets.
- Arbitrary user-supplied code execution.
- A universal agent safety score or security certification.
- A replacement for MCP or A2A.
- A hosted agent runtime, payment rail, token, escrow, or marketplace.
