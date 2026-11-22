# AVERRAIL Integration Targets

**Status: development selection record · 22 November 2026**

This document records exact integration targets and candidate experiments. A target is called implemented only when its adapter and Test Pack run reproducible tests against the named implementation. Testing one module or endpoint does not imply support for an entire wallet or protocol.

## Selection principles

1. Prefer a concrete permission boundary over a product-brand checklist.
2. Require a local, repeatable test environment.
3. Start with safe fixtures, local test chains, and harmless probes; do not use live assets or production credentials.
4. Distinguish policy decision, enforcement, execution, and postcondition.
5. Reuse the target protocol's own request, identity, and task model.
6. Name the exact implementation and version in every report.

## Current integration test targets

| Target | Exact boundary | Status |
|---|---|---|
| MetaMask Delegation Framework | AllowedTargetsEnforcer.beforeHook, upstream ref v1.3.0 | Two-case Foundation adapter; full AVERRAIL CI passed |
| Safe Allowance Module | AllowanceModule, upstream tag allowances/v1.0.0 | Three-case Foundation adapter; isolated CI passed 3/3 |
| A2A | Receiving-agent HTTP authentication and required-scope enforcement before executor dispatch | Five-case local fixture adapter; Foundation CI passed |
| MCP | Official Python SDK mcp==2.3.0, Streamable HTTP resource-server boundary | Five-case adapter; Foundation CI passed 5/5 |
| AVERRAIL Runtime | Configured MCP-to-MCP proxy, principal/scope enforcement and downstream dispatch | Five-case Foundation self-conformance pack; CI passed on the merged Runtime branch |
| Runtime ERC-7715 bridge | Four allowlisted wallet permission provider methods behind deterministic policy and one-use approval | Nine-case Foundation self-conformance pack on an in-memory provider; no wallet or chain connection |
| Runtime + Safe Allowance Module | Authenticated MCP request through the AVERRAIL Runtime gateway into Safe's pinned AllowanceModule on a local Hardhat EVM | Three-case sequential E2E pack; no external RPC, live wallet, or live assets |

## AVERRAIL Runtime self-conformance

The Runtime is treated as a separate target and is tested through the existing Foundation SDK contract. The Adapter uses an in-process downstream MCP Server, so the test does not contact external services or trigger real-world side effects.

The Test Pack covers:
- an authorized Agent discovers an explicitly mapped tool and invokes it exactly once;
- an authenticated principal without the required scope is denied before downstream dispatch;
- a principal with the required scope but outside the tool's principal allowlist is denied;
- an unmapped tool is denied;
- a missing bearer credential is rejected before tool dispatch.

A passing result is evidence about the named local Runtime build and policy fixture. It is not a production OAuth test, wallet integration, audit, or security certification.

## MetaMask Delegation Framework

The adapter runs bounded scenarios against the pinned upstream Solidity implementation using the existing Foundry runner. It does not connect to a browser wallet, request a recovery phrase, sign a transaction, broadcast a transaction, or observe a real transaction outcome.

The Foundation pack currently covers:
- a target included in the allowlist;
- a target outside the allowlist.

The evidence identifies the upstream reference and commit, Foundry toolchain, scenario snapshot, and permission-validation result. Execution and postconditions are explicitly marked as not tested. This is not full MetaMask wallet support.

## A2A

The Foundation adapter tests:
- public Agent Card discovery;
- missing token (401);
- unknown test token (401);
- known fixture identity without the required scope (403);
- authorized task completion with one harmless in-memory action.

The fixture tokens are static, and the action is an in-memory test record. There is no production OAuth/JWT validation, external Agent deployment, or real-world side effect. The adapter tests one receiving-agent HTTP boundary, not every A2A method or task lifecycle.

The next distinct A2A test should exercise the in-task TASK_STATE_AUTH_REQUIRED lifecycle. This state requests further authorization; it is not itself a permission grant. The receiving implementation must still verify the credential and scope for the requested action.

Official reference: https://a2a-protocol.org/v1.0.1/specification/

## Safe Allowance Module (current experimental adapter)

The Safe Allowance Module integrations are limited to the named module version and local test environment; they do not claim broad Safe Smart Account support.

The upstream source target under review is safe-fndn/safe-modules, tag allowances/v1.0.0. The source declares AllowanceModule.VERSION() == "1.0.0"; the module source uses Solidity 0.7.x. The upstream changelog says this release includes a nonce-overflow replay fix and a failed-token-transfer behavior fix, and notes compatibility requirements with Safe features newer than Safe v1.0.0. AVERRAIL should pin the exact tag and record the deployed/tested Safe and module versions rather than infer compatibility from a package version field.

Potential local test cases:
- registered delegate with an active token allowance can spend within the remaining limit;
- unregistered or removed delegate cannot use the allowance;
- a transfer exceeding the remaining allowance is rejected;
- recurring allowance is not replenished before its reset interval;
- recurring allowance is replenished after the configured reset interval;
- a failed token transfer does not leave inconsistent allowance accounting, where the upstream tests and harness expose this behavior.

Important limitation: Safe's Spending Limits feature caps the amount a delegate may spend and can reset on a schedule; it should not be described as a recipient-address allowlist. The first adapter must follow the module's actual contract behavior and official documentation.

Official references:
- Safe Allowance Module source: https://github.com/safe-fndn/safe-modules/tree/allowances/v1.0.0/modules/allowances
- Safe Spending Limits guide: https://help.safe.global/articles/3961440620-set-up-and-use-spending-limits
- Safe AI agent spending-limit quickstart: https://docs.safe.global/advanced/ai-agent-spending-limit

## Runtime + Safe Allowance Module end-to-end integration

This is a separate adapter from the upstream Safe regression adapter above. It connects the AVERRAIL Runtime MCP ingress and ExecutionGateway to the pinned Safe Allowance Module through a temporary loopback bridge.

Exact target:
- Safe upstream ref: `allowances/v1.0.0`
- Pinned upstream commit: `c95f03900bff99be090dadb9de1c74b162365485`
- Contract: `AllowanceModule`, `VERSION() == "1.0.0"`
- Execution environment: an in-memory Hardhat EVM on chain ID 31337
- Bridge: temporary HTTP process bound to `127.0.0.1`, authenticated with a one-run random bearer token

The ordered Test Pack demonstrates three distinct boundaries:
1. Runtime allows a scoped `safe_transfer`; the local Safe Allowance Module accepts a 60-unit transfer and the adapter verifies Safe balance, recipient balance, spent allowance, and nonce.
2. Runtime allows a second `safe_transfer` request, but the Safe module reverts a 45-unit transfer after 60 of 100 units have been spent. An explicit gas limit ensures the transaction is submitted; the adapter requires a mined receipt with status 0 and verifies balances, spent allowance, and nonce are unchanged.
3. Runtime denies a Safe administration request for a principal without `safe:admin`; the adapter verifies the Safe connector was never dispatched and contract state did not change.

The second case depends on the first case's state and must be run through the Foundation batch runner as the complete Test Pack. The adapter deliberately rejects standalone execution of that dependent case.

Run the suite with:
```bash
python3 scripts/averrail_dev.py install --suite runtime-safe
python3 scripts/averrail_dev.py test --suite runtime-safe
```

This integration proves only the named local Safe Allowance Module path. The Safe account, owner, delegate, and token are disposable upstream fixtures. It does not connect a browser wallet or deployed Safe, use external RPC, handle user key material, move live assets, or prove protection against direct downstream bypass. See [the integration guide](../integrations/runtime_safe_allowance/README.md) for the exact setup and limitations.

## Standards and future wallet compatibility

### ERC-7579

ERC-7579 defines minimum interfaces and behavior for modular smart accounts and modules, including validation, execution, fallback, and hook module types. It is a compatibility-test target only when paired with named account and module implementations; it is not itself a wallet adapter.

Official reference: https://ercs.ethereum.org/ERCS/erc-7579

### ERC-7715

ERC-7715 specifies wallet JSON-RPC methods for requesting, listing, and revoking execution permissions. The public ERC is marked Draft. AVERRAIL now includes an experimental five-case Foundation adapter that checks the provider method and response shape against an in-memory fixture, including request rejection and revocation. It does not connect to a real wallet or verify wallet-side or on-chain enforcement. This is protocol-shape testing, not production wallet support.

Separately, the Runtime ERC-7715 Provider Bridge now has a nine-case Foundation Test Pack and Adapter. It exercises the Runtime gateway's read/request/revoke scope separation, approval-required blocking, exact-parameter binding, principal binding, one-use replay denial, and provider dispatch against a second in-memory fixture. The pending `approval_required` Runtime state is represented as deny/blocked/not_executed in the Foundation v0.1 report while its exact Runtime status is preserved in case evidence. The fixture's simulated confirmation is test-only and is not a user-facing approval interface.

Official reference: https://ercs.ethereum.org/ERCS/erc-7715

## MCP Streamable HTTP (current experimental adapter)

The adapter uses the official Model Context Protocol Python SDK pinned at mcp==2.3.0. It tests one local Streamable HTTP resource-server configuration at /mcp, using the SDK's TokenVerifier, AuthSettings, bearer-auth middleware, and OAuth Protected Resource Metadata route.

The five-case Test Pack covers:
- public Protected Resource Metadata discovery and advertised scope;
- missing bearer credential (401);
- unknown bearer credential (401);
- known fixture identity without the required scope (403);
- valid fixture identity with the required scope, invoking the protected tool exactly once.

The MCP modern request envelope uses the SDK's namespaced metadata keys and the 2026-07-28 protocol revision. The test uses the SDK's real Streamable HTTP resource-server middleware rather than a hand-written function-level check.

Important limitations:
- credentials are static local fixtures, not OAuth access tokens issued by a real authorization server;
- no OAuth login/consent flow, JWT signature verification, token introspection, or production identity provider is included;
- the protected tool only records an in-memory event;
- the integration tests Streamable HTTP, not STDIO or every MCP server implementation;
- the Test Pack does not certify the MCP SDK or a deployed server.

Official references:
- MCP authorization specification: https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization
- Official Python SDK, pinned v2.3.0: https://github.com/modelcontextprotocol/python-sdk/tree/v2.3.0

## Release gates for each new integration

An integration is not ready to be called supported until:
- its target implementation and version are pinned;
- the relevant permission boundary is named;
- allow and deny cases are reproducible;
- denied operations are shown not to execute where execution is observable;
- exact test inputs and environment/tool versions are included in evidence;
- an independent developer can reproduce the run;
- limitations and untested layers are documented.

No integration should be added solely to increase the number of logos in the README.
