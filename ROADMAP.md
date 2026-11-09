# AVERRAIL Roadmap

This roadmap covers the current test kit and the next concrete integration experiment. Items marked as planned are not implemented features.

## Stage 1 — Verify and package AVR-001 (1.0 candidate)

**Target:** MetaMask Delegation Framework <code>AllowedTargetsEnforcer</code>, upstream ref <code>v1.3.0</code>.

- [x] Pin the initial upstream target.
- [x] Add seven baseline Solidity cases.
- [x] Add a standalone Foundry runner.
- [x] Generate bounded custom scenarios without executing user-supplied Solidity.
- [x] Add a guided CLI for the demo and two-address allow/deny test.
- [x] Produce JUnit XML and versioned JSON reports.
- [x] Preserve the exact scenario input beside custom-run reports.
- [x] Add GitHub Actions coverage for Python, Foundry, and guided-run paths.
- [x] Include Apache License 2.0 for AVERRAIL-owned material on the candidate branch.
- [ ] Obtain an independent reproduction from a clean environment.
- [ ] Review the test assumptions against the pinned upstream source.
- [ ] Expand boundary coverage based on review findings.
- [ ] Complete a secret scan of the full Git history before changing repository visibility.

**1.0 boundary:** a local developer test kit for one Solidity enforcement component. It is not a hosted service, general-purpose runtime firewall, general PDP/PEP, MCP/A2A integration, audit, or certification.

## Stage 2 — Specify one additional test target

- [ ] Select a concrete local A2A implementation and a protected action that can be tested reproducibly.
- [ ] Map the actual receiving-agent authorization boundary before designing an adapter.
- [ ] Define the smallest adapter interface required by that target; avoid a universal schema until a second real implementation requires it.
- [ ] Keep permission validation distinct from execution outcome and postcondition evidence.

## Stage 3 — Prototype an A2A authorization test

- [ ] Build a local two-agent task handoff using the existing A2A task model.
- [ ] Test that the receiving agent authenticates the caller as configured and checks authorization before the protected action.
- [ ] Cover permitted, denied, missing-authorization, and insufficient-authorization cases where supported by the chosen implementation.
- [ ] Treat <code>TASK_STATE_AUTH_REQUIRED</code> as an indication that more authorization is required, not as permission to perform an operation.
- [ ] Record the implementation version, test inputs, policy assumptions, decisions, and observed results.
- [ ] Document exactly what the test does and does not prove.

## Stage 4 — Reassess further integrations

- [ ] Consider an MCP test only after identifying a concrete server or gateway enforcement boundary.
- [ ] Reuse the selected protocol's existing identity, message, and task models.
- [ ] Add another target only when its behavior can be tested locally and reproduced by another developer.

## Current scope boundaries

- No replacement for A2A, MCP, or another communication protocol.
- No proprietary policy language.
- No universal agent safety score.
- No general-purpose runtime firewall.
- No wallet custody, private-key handling, or transaction broadcasting.
- No hosted agent execution in the 1.0 candidate.

The next release decision should be based on reproducible tests against a real second target, not on the number of planned integrations.
