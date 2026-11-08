# AVERRAIL

**Open-source permission conformance testing for AI-agent wallet infrastructure.**

AVERRAIL makes wallet permission behavior testable, reproducible, and understandable.

> Current status: early developer tool. AVR-001 is the first runnable conformance test kit. It is not a wallet, custody service, transaction relay, security certification, or guarantee that a transaction will execute safely.

## AVR-001 — AllowedTargetsEnforcer

AVR-001 runs seven tests against the real `AllowedTargetsEnforcer` implementation from the MetaMask Delegation Framework, pinned by default to `v1.3.0`.

It checks:

| Case | Expected result |
|---|---|
| A listed target | Pass |
| A second listed target | Pass |
| A target outside the allowlist | Revert |
| Empty terms | Revert |
| Terms with an invalid byte length | Revert |
| Batch call type | Revert |
| Try execution mode | Revert |

The test suite runs the upstream Solidity contract in Foundry's local EVM. It does not connect to a wallet, use private keys, broadcast transactions, or interact with mainnet.

## Run it locally

### Requirements

- Git
- [Foundry](https://getfoundry.sh/) with `forge` available on your PATH
- macOS or Linux, or Windows with WSL / a Bash-compatible environment

### Run

From the AVERRAIL repository root:

```bash
bash scripts/run-avr-001.sh
```

The runner will:
1. Clone the pinned MetaMask Delegation Framework release into a temporary directory.
2. Fetch its required Git submodules.
3. Copy the AVERRAIL AVR-001 test into the upstream Foundry project.
4. Run the seven tests with `forge test`.
5. Remove the temporary checkout when finished.

No AVERRAIL-specific API key, paid service, wallet connection, or environment secret is required.

### Test another upstream ref

The default is deliberately pinned to `v1.3.0`. To test another tag or branch, set `AVERRAIL_UPSTREAM_REF` explicitly:

```bash
AVERRAIL_UPSTREAM_REF=v1.3.0 bash scripts/run-avr-001.sh
```

Changing the upstream ref changes the code under test. Record the ref when sharing results.

## Continuous integration

GitHub Actions runs the same script on pushes, pull requests, and manual workflow dispatch. The workflow result is a reproducible test run against the pinned upstream release.

## What a passing result means

A pass means the tested `AllowedTargetsEnforcer` behavior matched the assertions in this test suite for the selected upstream ref and local test conditions.

It does **not** prove:
- that every delegation or wallet implementation is secure;
- that a permitted action will execute successfully;
- that state changes or postconditions will be correct;
- that the broader MetaMask Delegation Framework has no vulnerabilities;
- that any live wallet, account, or transaction is safe.

AVERRAIL keeps three concepts separate as the project expands:

1. **Permission validation** — whether the permission rule accepts or rejects the requested operation.
2. **Execution outcome** — whether the operation actually executes.
3. **Postcondition outcome** — whether the expected resulting state is observed.

AVR-001 currently tests permission validation behavior only.

## Scope and principles

- Local-first, reproducible tests.
- Open-source developer tooling.
- No private-key custody.
- No real-asset transaction execution.
- No mainnet execution or transaction broadcasting.
- No unsupported security or certification claims.

## Roadmap

1. Make AVR-001 easy to download and run.
2. Expand coverage only after the first kit is reproducible and reviewed.
3. Add machine-readable reports that distinguish permission validation, execution, and postcondition outcomes.
4. Evaluate additional enforcers and wallet frameworks based on developer demand.

## Repository layout

```text
.github/workflows/avr-001.yml
scripts/run-avr-001.sh
tests/avr-001/AVERRAILAllowedTargetsEnforcer.t.sol
README.md
```

## License

License terms will be added before the first public release.
