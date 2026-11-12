# Safe Allowance Module adapter (experimental)

**Status: experimental Foundation adapter.** This is not full Safe wallet support.

## Exact target

- Upstream: [safe-fndn/safe-modules](https://github.com/safe-fndn/safe-modules)
- Pinned source ref: `allowances/v1.0.0`
- Contract: `AllowanceModule`
- Expected contract version: `AllowanceModule.VERSION() == "1.0.0"`
- Upstream source license: LGPL-3.0-only

The adapter clones the exact upstream tag into a temporary directory, verifies the contract version, installs only the selected workspace package, and runs two named upstream Hardhat regression tests on a fresh local EVM. It does not copy Safe's LGPL contract source into AVERRAIL.

## What the pack checks

1. A registered delegate transfers within a one-time allowance.
2. A transfer exceeding the remaining recurring allowance reverts.
3. After the recurring reset interval, the allowance is replenished and a later transfer succeeds.

The over-limit and reset cases are assertions within the same upstream recurring-allowance test. They are reported separately because the pack describes the individual permission behaviors being verified.

## Run locally

Requirements: Git, Node.js 22, pnpm 9, Python 3, and network access to clone the pinned source and install dependencies.

```bash
PYTHONPATH=sdk:. python -m averrail_foundation validate integrations/safe_allowance/test-pack.json

PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/safe_allowance/test-pack.json \
  --adapter integrations.safe_allowance:SafeAllowanceModuleAdapter \
  --output reports/safe-allowance-foundation.json
```

The test environment is a temporary local Hardhat EVM using upstream test fixtures. No deployed Safe, external RPC, wallet connection, production credential, or live asset is used.

## Limitations

- Tests the named Allowance Module source and selected upstream regression cases only.
- Does not test every Safe module, every Safe version, or the Safe web application.
- Does not restrict or test recipient-address allowlists. Spending limits cap token amounts; recipient control is a separate policy concern.
- Does not verify production deployments or any user's Safe configuration.
- Does not certify the Safe Allowance Module or AVERRAIL.
