<div align="center">

# AVERRAIL

### Permission boundaries for agent-connected systems.

**Test permission behavior. Enforce local policy. Preserve evidence.**

[![CI](https://github.com/Cassius-Valerian/Averrail/actions/workflows/avr-001.yml/badge.svg?branch=main)](https://github.com/Cassius-Valerian/Averrail/actions/workflows/avr-001.yml)
[![Preview Gate](https://github.com/Cassius-Valerian/Averrail/actions/workflows/preview-release-gate.yml/badge.svg?branch=main)](https://github.com/Cassius-Valerian/Averrail/actions/workflows/preview-release-gate.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Status](https://img.shields.io/badge/status-experimental-orange.svg)

</div>

---

AVERRAIL is a local-first developer toolkit for testing permission behavior and experimenting with controlled execution paths around agent-connected systems.

It contains two related, deliberately separate surfaces:

- **Conformance testing** — define expected behavior in Test Packs, exercise a named implementation through an Adapter, and record what was observed.
- **Local execution mediation** — route selected Agent calls through an experimental Runtime that evaluates deterministic local policy before dispatch.

A result applies only to the implementation, version, configuration, and observations recorded by that test. AVERRAIL is not a universal security product or certification.

> **Experimental Preview · `v0.1.0-preview`**
> This is an early developer release for local testing and feedback. The Runtime is experimental and loopback-only; wallet/provider tests use local or in-memory fixtures. AVERRAIL is not a production wallet firewall, security audit, or certification. See the [preview release notes](docs/releases/v0.1.0-preview.md) for supported scope and known risks.

**New to AVERRAIL?** Start with the [First Run guide](docs/FIRST_RUN.md) for a guided setup, your first permission test, and an overview of the available test coverage.

## How it fits together

```text
CONFORMANCE TESTING

Test Pack  ->  Explicit Adapter  ->  Named permission boundary
    |                                      |
    +--------------- Evidence <------------+


LOCAL EXECUTION MEDIATION

Agent  ->  Runtime ingress  ->  Principal + policy
                                  |
                            Approval when required
                                  |
                           Execution Gateway
                                  |
                    Operator-configured connector
                                  |
                           Downstream tool
```

The Test Pack Runner and the execution Runtime are independent components. Running a test does not configure a live execution path.

## What is implemented

| Component | Current capability | Status and boundary |
|---|---|---|
| **AVR-001** | Foundry conformance tests for MetaMask Delegation Framework's `AllowedTargetsEnforcer` at upstream ref `v1.3.0` | Seven baseline Solidity cases; tests permission validation, not transaction execution |
| **Guided CLI** | Quick demo, guided two-address allow/deny test, and baseline suite | Builds bounded scenario input locally; no JSON authoring required for the guided path |
| **Foundation SDK** | Declarative Test Packs, explicit Python Adapter contract, schema validation, shared runner, and JSON evidence | Experimental v0.1 authoring contract; not a stable plugin ABI or an Adapter sandbox |
| **Local Runtime** | Deterministic policy, strict TOML configuration, principal/scope checks, request-bound one-use approvals, MCP proxy, and local evidence | Experimental v0.2; loopback-only; no production identity provider or live wallet connection |
| **Provider bridge** | Experimental ERC-7715 permission-method bridge with scope checks and approval binding | Tested against an in-memory provider fixture; no browser wallet, wallet-side enforcement, or on-chain transaction execution |
| **Integration Test Packs** | MetaMask, Safe Allowance Module, Runtime + Safe end-to-end, A2A, MCP, ERC-7715, Runtime ERC-7715, and Runtime MCP proxy | Each pack tests only its documented boundary; several use local fixtures |
| **Contribution tooling** | Attestation schemas, portable contributor IDs, passport export, validation, and SHA-256 manifest checks | Structural validation and integrity checks; not identity verification or signed authorship |

## Tested boundaries

| Target | What the tests exercise | What they do not establish |
|---|---|---|
| MetaMask Delegation Framework | `AllowedTargetsEnforcer` / `beforeHook` at `v1.3.0` | Whole-wallet security, live wallet behavior, or transaction execution |
| Safe Allowance Module | `AllowanceModule` at `allowances/v1.0.0` in a local Hardhat EVM | Every Safe account or Spending Limits behavior |
| A2A | Receiving-agent HTTP authentication and required-scope checks before a harmless in-memory action | Production OAuth/JWT identity or a cross-Agent trust network |
| MCP | Streamable HTTP resource-server authorization using the pinned Python SDK | A production authorization server or deployed MCP service |
| ERC-7715 | Permission-provider method and response behavior against local fixtures | A real wallet connection, wallet-side enforcement, or on-chain permission enforcement |
| Runtime MCP proxy | Operator-mapped tools, Runtime policy checks, and dispatch to an in-process MCP server | Protection when an Agent can bypass AVERRAIL and call the downstream service directly |
| Runtime + Safe Allowance Module | Authenticated MCP request through Runtime policy into a pinned Safe Allowance Module on an in-memory Hardhat EVM | A production Safe deployment, browser wallet connection, or protection of every path an Agent can access |

See [Integration Targets](docs/INTEGRATION_TARGETS.md) for versions, scenarios, and limitations.

## Automated test coverage

The repository includes component-specific unit and conformance suites. The current integration packs define the following focused case coverage:

| Test area | Cases | Focus |
|---|---:|---|
| AVR-001 baseline | 7 | Solidity permission-validation scenarios against the pinned MetaMask enforcer |
| MetaMask Foundation adapter | 2 | Allowlisted and non-allowlisted target behavior |
| Safe Allowance Module | 3 | Allowance enforcement in a local Hardhat EVM |
| A2A receiver | 5 | Agent discovery, authentication, scope checks, and authorized dispatch |
| MCP Streamable HTTP | 5 | Protected-resource metadata, bearer authentication, scope checks, and tool dispatch |
| ERC-7715 provider adapter | 5 | Provider-method and response conformance against a local fixture |
| Runtime MCP proxy | 5 | Mapped-tool dispatch, principal/scope enforcement, and blocked calls |
| Runtime ERC-7715 bridge | 9 | Scope separation, request-bound approval, replay protection, and provider dispatch |
| Runtime + Safe Allowance Module | 3 | Runtime scope denial, successful delegate transfer, and a mined contract-level allowance revert with unchanged state |

The suites run in their respective GitHub Actions workflows and use pinned implementations or isolated local fixtures. The CI badge above tracks the main AVR-001 workflow; see [Integration Targets](docs/INTEGRATION_TARGETS.md) for exact versions and test boundaries.

## Get started

### Requirements

- Python 3
- Git
- Foundry (`forge`) for AVR-001 Solidity tests
- Node.js 22 and pnpm 9 for the relevant integration suites

### Run the guided first test

From the repository root:

```bash
python3 scripts/averrail.py
```

Choose **Quick demo**, **Guided test**, or **Baseline suite**. The guided test asks for one target address to allow and one to block, then generates the bounded scenario input locally.

You can also select a mode directly:

```bash
python3 scripts/averrail.py demo
python3 scripts/averrail.py guided
python3 scripts/averrail.py baseline
```

### Run the core developer checks

```bash
python3 scripts/averrail_dev.py doctor
python3 scripts/averrail_dev.py validate
python3 scripts/averrail_dev.py test
```

The default `core` suite runs the Python CLI/report tests, Foundation SDK contracts, contribution-protocol tests, ERC-7715 provider-fixture tests, and bundled Test Pack validation.

### Run an individual suite

```bash
python3 scripts/averrail_dev.py test --suite runtime
python3 scripts/averrail_dev.py test --suite a2a
python3 scripts/averrail_dev.py test --suite mcp
python3 scripts/averrail_dev.py test --suite metamask
python3 scripts/averrail_dev.py test --suite safe
python3 scripts/averrail_dev.py test --suite runtime-safe
python3 scripts/averrail_dev.py test --suite all
```

Install optional Python dependencies when needed:

```bash
python3 scripts/averrail_dev.py install --suite runtime
python3 scripts/averrail_dev.py install --suite a2a
python3 scripts/averrail_dev.py install --suite all
```

The Runtime + Safe end-to-end suite additionally requires Git, Node.js 22, and pnpm 9; it deploys only temporary fixtures on a local in-memory Hardhat EVM. No real wallet or network is contacted.

The install command manages Python packages only. Git, Foundry, Node.js, and pnpm are separate system prerequisites. The diagnostic and test commands report missing requirements rather than silently skipping a requested suite. Test reports are written under `reports/dev/`.

### Run the local Agent-to-Runtime demo

~~~bash
python3 scripts/averrail_dev.py install --suite runtime
python3 scripts/averrail_dev.py demo
~~~

The one-command demo starts a loopback MCP Runtime, runs a deterministic Sample Agent through allow/deny/approval-required cases, verifies the local evidence sequence, and generates an offline HTML viewer. For a typed local approval challenge:

~~~bash
python3 scripts/averrail_dev.py demo --interactive-approval
~~~

The default smoke test is a deterministic MCP client, not an LLM Agent or real wallet integration. An optional model-driven MCP example is also available; it is a protocol demonstration rather than a production Agent framework. See the [Runtime guide](runtime/README.md) for scope and limitations.

For a model-driven variant, use an already-running OpenAI-compatible local model endpoint:

~~~bash
export AVERRAIL_LLM_BASE_URL=http://127.0.0.1:11434/v1
export AVERRAIL_LLM_MODEL=your-local-model-name
python3 scripts/averrail_dev.py demo --llm
~~~

To require a typed local approval for the model-driven preview operation:

~~~bash
python3 scripts/averrail_dev.py demo --llm --interactive-approval
~~~

The model caller is restricted to harmless demo tools and its model endpoint redirects are rejected. The standard demo and approval handler do not require a model provider.

Remote model endpoints are blocked unless explicitly enabled with AVERRAIL_LLM_ALLOW_REMOTE=1 and HTTPS. Remote prompts/tool-call content leave the device; review provider privacy and pricing before opting in.

## Local Runtime

The Runtime is a separate experimental Python package. It exposes an MCP-to-MCP proxy with operator-configured destinations and explicit tool mappings. The Agent cannot choose the downstream URL, route, upstream tool name, or authentication headers. Each tool call is checked by the deterministic Policy Engine before the configured downstream client is invoked.

For approval-required MCP calls, execution remains blocked by default unless the trusted embedding process supplies its own local approval handler. The Runtime also includes an opt-in terminal approval helper for ERC-7715 permission requests. These are local integration primitives, not a built-in browser or wallet approval interface.

Install and run its tests:

```bash
python3 -m pip install -r runtime/requirements.txt
PYTHONPATH=runtime python3 -m unittest discover -s tests/runtime -v
```

See [Runtime documentation](runtime/README.md) for setup and the exact integration contract.

## Evidence: what a result means

AVERRAIL keeps four observations distinct:

| Dimension | Question |
|---|---|
| **Decision** | Did the policy or target return allow, deny, or another decision? |
| **Enforcement** | Did the component controlling the action actually allow or block it? |
| **Execution** | Did the protected operation run, fail, or remain unknown? |
| **Postcondition** | Was the resulting state checked against the expected outcome? |

A missing observation is **unknown**, not proof that an action was safely blocked. A connector error is not automatically equivalent to “not executed”, because a downstream side effect may have occurred before an error or lost response.

## Security model and limitations

- Test Packs are declarative data. Adapters are executable local code and must be reviewed before use.
- The Runtime is experimental and loopback-only. Do not expose it as a production service.
- Keep protected downstream credentials and calls behind the Runtime. A downstream endpoint that an Agent can access directly remains a bypass path.
- Production OAuth/JWT verification, live wallet integration, wallet custody, private-key management, and live transaction signing or broadcasting are not provided.
- AVERRAIL is not a security audit, certification, or guarantee that an Agent, wallet, account, or application is safe.
- Use isolated local environments and harmless fixtures. Never put seed phrases, private keys, production tokens, or customer data in Test Packs, Adapters, reports, or contribution records.

Read the [Security Policy](SECURITY.md) before reporting a vulnerability.

## Documentation

- [First Run guide](docs/FIRST_RUN.md)
- [Developer user guide](docs/USER_GUIDE.md)
- [Product architecture](docs/PLATFORM_ARCHITECTURE.md)
- [Technical whitepaper](docs/WHITEPAPER.md)
- [Integration targets and test boundaries](docs/INTEGRATION_TARGETS.md)
- [Extension authoring](docs/EXTENSION_AUTHORING.md)
- [Runtime guide](runtime/README.md)
- [Open Contribution Protocol](docs/OPEN_CONTRIBUTION_PROTOCOL.md)
- [Contributing](CONTRIBUTING.md)
- [Security Policy](SECURITY.md)

## Project status

AVERRAIL is experimental developer tooling under active development. The Foundation SDK, Runtime, adapters, and contribution protocol may change. No adapter or test pack certifies an entire wallet, Agent, framework, or protocol.

<div align="center">

**AVERRAIL** · Permission behavior should be testable, not assumed.

</div>
