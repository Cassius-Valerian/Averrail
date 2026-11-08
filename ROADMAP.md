# AVERRAIL Roadmap

This roadmap is milestone-based, not a promise of delivery dates.

## Current milestone — AVR-001 reproducibility

**Goal:** A reproducible test kit for MetaMask `AllowedTargetsEnforcer`.

- [x] Select the upstream target and pin the default reference to `v1.3.0`.
- [x] Write seven positive and negative baseline test cases.
- [x] Add a standalone runner.
- [x] Document scope and limitations.
- [x] Pin the Foundry CI toolchain and verify a clean run: **7/7 passed**.
- [x] Produce JUnit XML and a versioned JSON report.
- [ ] Have an independent developer reproduce the result.
- [ ] Review test assumptions against the pinned upstream source with an independent reviewer.

## Current feature — Custom AVR-001 scenarios

- [x] Define a strict JSON schema for target allow/deny scenarios.
- [x] Generate Solidity tests from validated JSON data without accepting arbitrary source code.
- [x] Add validation unit tests.
- [x] Validate generated Solidity scenarios in Foundry CI: **9/9 passed** (seven baseline + two custom).
- [x] Record scenario file name, SHA-256, schema version, count, and IDs in custom JSON reports.
- [x] Verify report provenance and test counts in CI.
- [ ] Collect independent developer feedback.

## Later — Workbench

- [ ] Design a usable test explorer and scenario editor.
- [ ] Show generated test cases, execution logs, and failure explanations.
- [ ] Export reproducible JSON and JUnit reports from user-configured runs.
- [ ] Keep local execution available without paid APIs or hosted services.

## Later — Coverage and integration

- [ ] Choose additional enforcers based on upstream relevance and developer feedback.
- [ ] Add boundary and malformed-input cases for each supported enforcer.
- [ ] Evaluate integration tests across DelegationManager and Smart Account components.
- [ ] Evaluate reusable CI workflows after the test model is independently reproduced.

## Explicit non-goals for the current stage

- Wallet or key custody.
- Transaction signing or broadcasting.
- Mainnet operations or handling real assets.
- A universal transaction proxy.
- Security certification.
