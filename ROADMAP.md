# AVERRAIL Roadmap

This roadmap is milestone-based, not a promise of delivery dates.

## Current milestone — AVR-001

**Goal:** A reproducible test kit for MetaMask `AllowedTargetsEnforcer`.

- [x] Select a narrow upstream target.
- [x] Draft seven positive and negative test cases.
- [x] Add a standalone runner.
- [x] Document scope and limitations.
- [ ] Obtain a clean successful CI run using the standalone runner.
- [ ] Have an independent developer reproduce the result.
- [ ] Review test assumptions against the pinned upstream source.

## Next — Machine-readable reports

- [x] Define a versioned JSON schema.
- [x] Include test ID, upstream ref, toolchain versions, counts, and outcomes.
- [x] Preserve separate permission, execution, and postcondition categories.
- [x] Add JUnit XML and JSON output suitable for CI artifacts.\n- [ ] Validate reports against successful and failing runs.

## Later — Coverage expansion

- [ ] Choose additional enforcers based on evidence and developer feedback.
- [ ] Add boundary and malformed-input cases.
- [ ] Document coverage gaps for every test module.

## Later — Integration

- [ ] Evaluate reusable CI workflows.
- [ ] Evaluate a small command-line interface only if it materially improves usability.
- [ ] Evaluate additional wallet frameworks after the first test model is independently reproduced.

## Explicit non-goals for the current stage

- Wallet or key custody.
- Transaction signing or broadcasting.
- Mainnet operations.
- A universal transaction proxy.
- Security certification.
