# AVERRAIL Runtime + Safe Allowance Module E2E

**Status: experimental local integration test. This is not a production Safe wallet connector.**

This integration connects the AVERRAIL Python Runtime to a temporary Safe deployment and the pinned Safe Allowance Module on an in-memory Hardhat EVM.

## Exact target

- Upstream repository: [safe-fndn/safe-modules](https://github.com/safe-fndn/safe-modules)
- Upstream ref: `allowances/v1.0.0`
- Pinned upstream commit: `c95f03900bff99be090dadb9de1c74b162365485`
- Contract: `AllowanceModule`
- Expected `AllowanceModule.VERSION()`: `1.0.0`
- Upstream source license: LGPL-3.0-only

AVERRAIL checks out the pinned upstream workspace into a temporary directory and writes a temporary bridge test script into that checkout. The upstream contract source is not copied into the AVERRAIL repository.

## What the end-to-end test exercises

The adapter starts the upstream Hardhat workspace using its default in-memory network (chain ID 31337), then reuses the upstream test setup to:

1. Deploy a local Safe Proxy, Safe Allowance Module, and test ERC-20 token.
2. Enable the Allowance Module on the temporary Safe and configure a local delegate with a 100-unit allowance.
3. Send authenticated MCP calls through AVERRAIL's actual `ExecutionGateway`.

The Test Pack runs these cases in order because the second case depends on state created by the first:

| Case | Runtime decision | Contract result | Postcondition |
|---|---|---|---|
| Transfer 60 units | Allow | Safe transfer mined successfully | Safe balance 940, recipient 60, allowance spent 60, nonce 2 |
| Attempt another 45 units | Allow | Safe Allowance Module transaction is mined with receipt status 0 | Balances, spent amount, and nonce remain unchanged |
| Request Safe admin preview without scope | Deny | Safe connector is never called | Safe contract state remains unchanged |

The adapter changes only the temporary upstream Hardhat test workspace setting `throwOnTransactionFailures` to `false`. Hardhat still mines the reverting transaction but returns its transaction hash instead of throwing before the adapter can observe it. The adapter keeps an explicit gas limit, requires a mined receipt with status `0`, records the transaction hash, and independently reads Safe/token/allowance state before and after the attempt. The pinned Safe Solidity source and upstream tests are not modified.

## Run locally

Requirements: Python 3, Git, Node.js 22, pnpm 9, and network access to clone the pinned Safe source and install its test dependencies.

From the repository root:

~~~bash
python3 scripts/averrail_dev.py install --suite runtime-safe
python3 scripts/averrail_dev.py test --suite runtime-safe
~~~

Reports are written under `reports/dev/`.

## Isolation and limitations

- The Hardhat EVM is in-memory and uses chain ID 31337.
- The Safe Proxy, delegate, owner, token, and balances are disposable test fixtures created by the upstream Safe test setup.
- A temporary bridge listens only on `127.0.0.1` and requires a one-run random bearer token.
- AVERRAIL Runtime ingress is also loopback-only and uses an ephemeral local credential.
- No external RPC, deployed Safe, browser wallet, production account, private key from a user, seed phrase, live asset, or transaction broadcast is used.
- This proves one exact Safe Allowance Module version and selected call paths. It does not establish support for every Safe account, wallet UI, module version, token behavior, or production deployment.
- The Runtime's proxy-only boundary can still be bypassed in a deployment where an Agent retains direct access to downstream credentials or endpoints.
- A local test pass is not a security audit or certification.
