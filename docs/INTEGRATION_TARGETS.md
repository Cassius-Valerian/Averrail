# AVERRAIL Integration Targets

**Status: planning document · 10 November 2026**

This document records candidate targets, not supported integrations. A target becomes a supported AVERRAIL integration only after its adapter runs reproducible tests against the named implementation and publishes scoped evidence.

## Selection principles

1. Prefer a concrete permission boundary over a product-brand checklist.
2. Require a local, repeatable test environment.
3. Start with safe fixtures, local test chains, and in-memory probes; do not use live assets or production credentials.
4. Distinguish policy decision, enforcement, execution, and postcondition.
5. Reuse the target protocol's own request, identity, and task model.
6. Do not claim support for an entire wallet or protocol after testing one module or endpoint.

## Proposed order

| Order | Target | Why it matters | Initial boundary | Status |
|---|---|---|---|---|
| 1 | MetaMask Delegation Framework | Existing first test target | `AllowedTargetsEnforcer` at pinned upstream ref `v1.3.0` | Implemented in AVR-001 |
| 2 | Safe Smart Account | Adds a distinct smart-account permission model | One local Allowance/Spending Limit or module/guard boundary | Candidate; not implemented |
| 3 | A2A | Existing experiment proves a receiving-agent authorization boundary can be tested | Authentication and required-scope enforcement before the protected action; then in-task authorization lifecycle | Experimental Foundation adapter runs through the shared runner; local fixture-only boundary; broader lifecycle pending |
| 4 | MCP | Tests the Agent-to-tool permission boundary | One local Streamable HTTP server with a public tool and a protected tool; authorization discovery and token/scope handling | Candidate; not implemented |
| 5 | ERC-7579 compatibility | Could reduce one-off module integrations across modular smart accounts | Conformance tests for named account/module implementations | Later standards suite; not an account adapter by itself |
| 6 | ERC-7715 compatibility | Relevant to wallet-requested execution permissions | Wallet request/response behavior and permission constraints | Exploratory only; standard is Draft |

## Wallet and smart-account direction

### Safe Smart Account

The first Safe experiment should target one permission surface, not the entire Safe product. Safe's official Spending Limits documentation describes a policy enforced onchain by its Allowance Module and identifies practical limits such as token amount and spender. That gives AVERRAIL a concrete test surface.

Candidate cases:

- a configured spender is permitted within the configured limit;
- an unconfigured spender is rejected where the selected module's policy says it should be;
- a request exceeding the remaining allowance is rejected;
- an expired or unavailable allowance is rejected where supported;
- the report identifies the Safe/module implementation, version, chain/test environment, and exact policy setup.

The exact module and cases must be confirmed against the selected source version before implementation. Do not assume Spending Limits constrain recipient addresses; the official documentation says they cap token amount but do not restrict where the spender sends it.

Official reference: https://help.safe.global/articles/3961440620-set-up-and-use-spending-limits

### ERC-7579

ERC-7579 defines minimum interfaces and behavior for modular smart accounts and modules, including module types such as validation, execution, fallback, and hooks. It is a promising compatibility-test target after AVERRAIL has at least two concrete account implementations.

It is not itself a wallet brand or a universal adapter. Tests must name the account and module implementation under test.

Official reference: https://ercs.ethereum.org/ERCS/erc-7579

### ERC-7715

ERC-7715 specifies a wallet JSON-RPC method for requesting execution permissions. The current public ERC document is marked Draft. AVERRAIL should track it as an exploratory compatibility target, not assume broad wallet support or treat it as a stable requirement.

Official reference: https://ercs.ethereum.org/ERCS/erc-7715

## Agent protocol direction

### A2A

A local A2A authorization prototype exists on `feature/a2a-authz-prototype`. It covers a public Agent Card, static test-token authentication, a required-scope check before the executor, and a harmless in-memory protected action. Its five tests pass in its own CI, but it is not a production identity integration or a Foundation SDK adapter.

The Foundation branch ports those five cases to the common Test Pack, Adapter, Runner, and Evidence contracts. CI exercises both the adapter through the shared runner and the developer-facing CLI. The current implementation still uses static fixture tokens and an in-memory action; its next work is independent reproduction followed by a separate `TASK_STATE_AUTH_REQUIRED` lifecycle test. A2A explicitly states that this task state is not itself authorization for any particular operation; the implementation must define and check the credential's scope.

Official reference: https://a2a-protocol.org/latest/specification/

### MCP

The first MCP target should be one local Streamable HTTP server with a public tool and a protected tool. The adapter should exercise the real HTTP authorization boundary, including protected-resource metadata discovery and the expected unauthorized response behavior. Test the server's actual OAuth configuration; do not substitute a mock function-level permission check.

Official reference: https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization

## Release gates for each new integration

An integration is not ready to be called supported until:

- its target implementation and version are pinned;
- the relevant permission boundary is named;
- at least one allow and one deny case are reproducible;
- denied operations are shown not to execute where execution is observable;
- test inputs and environment/tool versions are included in evidence;
- an independent developer can reproduce the run;
- limitations and untested layers are documented.

No integration should be added solely to increase the number of logos in the README.
