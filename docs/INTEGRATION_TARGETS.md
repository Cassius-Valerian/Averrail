# AVERRAIL Integration Targets

**Status: development selection record · 10 November 2026**

This document records exact integration targets and candidate experiments. A target is called implemented only when its adapter and Test Pack run reproducible tests against the named implementation. Testing one module or endpoint does not imply support for an entire wallet or protocol.

## Selection principles

1. Prefer a concrete permission boundary over a product-brand checklist.
2. Require a local, repeatable test environment.
3. Start with safe fixtures, local test chains, and harmless probes; do not use live assets or production credentials.
4. Distinguish policy decision, enforcement, execution, and postcondition.
5. Reuse the target protocol's own request, identity, and task model.
6. Name the exact implementation and version in every report.

## Current Foundation adapters

| Target | Exact boundary | Status |
|---|---|---|
| MetaMask Delegation Framework | `AllowedTargetsEnforcer.beforeHook`, upstream ref `v1.3.0` | Adapter and two-case Test Pack added; CI verification pending |
| A2A | Receiving-agent HTTP authentication and required-scope enforcement before executor dispatch | Five-case local fixture adapter added; CI discovery fix pending |

### MetaMask Delegation Framework

The adapter runs bounded scenarios against the pinned upstream Solidity implementation using the existing Foundry runner. It does not connect to a browser wallet, request a recovery phrase, sign a transaction, broadcast a transaction, or observe a real transaction outcome.

The Foundation pack currently covers:

- a target included in the allowlist;
- a target outside the allowlist.

The evidence identifies the upstream reference and commit, Foundry toolchain, scenario snapshot, and permission-validation result. Execution and postconditions are explicitly marked as not tested. This is not full MetaMask wallet support.

### A2A

The Foundation adapter tests:

- public Agent Card discovery;
- missing token (401);
- unknown test token (401);
- known fixture identity without the required scope (403);
- authorized task completion with one harmless in-memory action.

The fixture tokens are static, and the action is an in-memory test record. There is no production OAuth/JWT validation, external Agent deployment, or real-world side effect. The adapter tests one receiving-agent HTTP boundary, not every A2A method or task lifecycle.

The next distinct A2A test should exercise the in-task `TASK_STATE_AUTH_REQUIRED` lifecycle. This state requests further authorization; it is not itself a permission grant. The receiving implementation must still verify the credential and scope for the requested action.

Official reference: https://a2a-protocol.org/v1.0.1/specification/

## Next wallet target: Safe Allowance Module

The next wallet experiment should be limited to Safe's Allowance Module rather than claiming broad Safe Smart Account support.

The upstream source target under review is `safe-fndn/safe-modules`, tag `allowances/v1.0.0`. The source declares `AllowanceModule.VERSION() == "1.0.0"`; the module source uses Solidity 0.7.x. The upstream changelog says this release includes a nonce-overflow replay fix and a failed-token-transfer behavior fix, and notes compatibility requirements with Safe features newer than Safe v1.0.0. AVERRAIL should pin the exact tag and record the deployed/tested Safe and module versions rather than infer compatibility from a package version field.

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

## Standards and future wallet compatibility

### ERC-7579

ERC-7579 defines minimum interfaces and behavior for modular smart accounts and modules, including validation, execution, fallback, and hook module types. It is a compatibility-test target only when paired with named account and module implementations; it is not itself a wallet adapter.

Official reference: https://ercs.ethereum.org/ERCS/erc-7579

### ERC-7715

ERC-7715 specifies a wallet JSON-RPC method for requesting execution permissions. The public ERC is marked Draft, so it remains exploratory and must not be presented as broad wallet support.

Official reference: https://ercs.ethereum.org/ERCS/erc-7715

## Next Agent protocol target: MCP

The first MCP target should be one local Streamable HTTP server with a public tool and a protected tool. The adapter should exercise the actual HTTP authorization boundary, including protected-resource metadata discovery, missing or invalid credentials, insufficient scope, and confirmation that rejected calls never reach the protected tool.

Test the server's actual authorization configuration; do not substitute a mock function-level permission check.

Official reference: https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization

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
