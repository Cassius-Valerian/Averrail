<div align="center">

# AVERRAIL

### Permission boundaries for agent-connected systems.

**Test the boundary. Enforce local policy. Preserve evidence.**

<code>TEST PACKS → LOCAL ADAPTERS → OBSERVATIONS</code>

</div>

---

AVERRAIL is a local-first developer toolkit for testing permission behavior and experimenting with controlled execution paths around agent-connected systems.

The repository contains several distinct layers: a conformance-testing framework, an experimental extension SDK, a local execution Runtime, integration-specific test adapters, and a contribution-validation protocol. These are separate components, not one universal security product. Each result is limited to the exact implementation and conditions recorded by its tests.

## What is implemented

| Layer | What is in the repository | Status and boundary |
|---|---|---|
| AVR-001 | Foundry tests for MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code>, pinned to upstream ref <code>v1.3.0</code> | Seven baseline Solidity conformance cases; tests permission validation, not transaction execution or postconditions |
| Guided CLI | Quick demo, two-address allow/deny test, and baseline suite | No-JSON entry path; generated scenario input is retained with the report |
| Foundation SDK | Declarative Test Packs, explicit Python Adapter contract, validator, shared runner, and JSON evidence | Experimental v0.1 authoring contract; not a stable plugin ABI |
| Local Runtime | Deterministic policy evaluation, principal/scope checks, one-use approvals, a trusted local terminal prompt helper, execution gateway, local evidence, and an experimental ERC-7715 Provider Bridge | Experimental v0.2; loopback-only ingress and injected provider only; no browser wallet UI or live wallet integration |
| Integration test packs | MetaMask, Safe Allowance Module, A2A, MCP, ERC-7715 provider fixture, Runtime ERC-7715 bridge, and Runtime MCP proxy | Each pack tests only its named boundary; several use local fixtures rather than production identity or wallet connections |
| Contribution Protocol | Contribution validation, portable contributor IDs, passport export, and SHA-256 manifest integrity checks | Experimental protocol; IDs and account references are not identity verification or cryptographic signatures |

### Integration test boundaries

| Target | What is actually exercised | Important limitation |
|---|---|---|
| MetaMask Delegation Framework | <code>AllowedTargetsEnforcer</code> in a local Foundry environment | Not the whole MetaMask wallet; no live wallet or transaction |
| Safe Allowance Module | <code>AllowanceModule</code> at <code>allowances/v1.0.0</code> in a local Hardhat EVM | Not the whole Safe account or every Spending Limits behavior |
| A2A | Receiving-agent HTTP authentication and required-scope checks before a harmless in-memory action | Static fixture tokens; no production OAuth/JWT identity provider |
| MCP | MCP Streamable HTTP resource-server authorization using the pinned Python SDK | Static local credentials; no production authorization server or deployed MCP service |
| ERC-7715 Foundation adapter | Wallet provider method/response conformance against an in-memory provider fixture | No real wallet, wallet-side enforcement, on-chain enforcement, or transaction execution |
| Runtime ERC-7715 bridge | Nine-case Foundation pack for read/request/revoke scopes, pending approval, request and principal binding, approval replay, and provider dispatch | In-memory provider tests only; no browser wallet connection, provider discovery, approval UI, or wallet-side/on-chain enforcement |
| Runtime MCP proxy | Explicit tool mapping, local policy checks, and downstream dispatch against an in-process MCP server | Does not secure paths that can bypass the Runtime and call the downstream server directly |

See [Integration Targets](docs/INTEGRATION_TARGETS.md) for the precise scenarios, versions, and limits.

## Quickstart: core developer checks

After cloning the repository, run the local environment check, validate bundled Test Packs and contribution records, then run the default core test suite:

~~~bash
python3 scripts/averrail_dev.py doctor
python3 scripts/averrail_dev.py validate
python3 scripts/averrail_dev.py test
~~~

The core suite is the recommended first check and does not require a wallet connection. To exercise the experimental Runtime separately, install its optional dependencies and run its dedicated suite:

~~~bash
python3 scripts/averrail_dev.py install --suite runtime
python3 scripts/averrail_dev.py test --suite runtime
~~~

### AVR-001 first test

### Requirements

- Git
- Python 3
- Foundry (<code>forge</code>)
- macOS or Linux; Windows users can use WSL

From the repository root, run:

~~~bash
python3 scripts/averrail.py
~~~

Choose **Quick demo**, **Guided test**, or **Baseline suite**. The guided test asks for one target address to allow and one to block; AVERRAIL generates the bounded input internally.

Run a mode directly:

~~~bash
python3 scripts/averrail.py demo
python3 scripts/averrail.py guided
python3 scripts/averrail.py baseline
~~~

Run the Python unit tests for the AVR-001 CLI and report tooling:

~~~bash
python3 -m unittest discover -s tests/python -v
~~~

The runner fetches the pinned upstream source into a temporary local checkout, runs Foundry locally, writes reports, and removes the temporary checkout. It does not connect to a live wallet, request a seed phrase, sign a transaction, broadcast a transaction, or access mainnet.


## Unified developer entry point

Use one root command to inspect your environment, validate repository fixtures, or run a component test suite:

~~~bash
python3 scripts/averrail_dev.py doctor
python3 scripts/averrail_dev.py validate
python3 scripts/averrail_dev.py test
~~~

The default test suite is **core**. It runs the Python CLI/report tests, Foundation SDK contracts, contribution protocol tests and registry checks, ERC-7715 provider fixture tests, and validates every bundled Test Pack.

Run a specific component suite:

~~~bash
python3 scripts/averrail_dev.py test --suite runtime
python3 scripts/averrail_dev.py test --suite a2a
python3 scripts/averrail_dev.py test --suite mcp
python3 scripts/averrail_dev.py test --suite metamask
python3 scripts/averrail_dev.py test --suite safe
python3 scripts/averrail_dev.py test --suite all
~~~

Install optional Python packages when needed:

~~~bash
python3 scripts/averrail_dev.py install --suite runtime
python3 scripts/averrail_dev.py install --suite a2a
python3 scripts/averrail_dev.py install --suite all
~~~

The install command installs Python packages only. Git, Foundry, Node.js 22, and pnpm 9 remain separately managed system prerequisites for the relevant suites. The command reports missing prerequisites rather than silently skipping a suite. Test reports are written under <code>reports/dev/</code>.

## Foundation SDK

The Foundation SDK lets a developer define a data-only Test Pack and explicitly select a trusted local Python Adapter. A Test Pack cannot choose or import executable code.

Validate the included example pack:

~~~bash
PYTHONPATH=sdk python3 -m averrail_foundation validate examples/foundation/minimal-allow-deny.json
~~~

Run the SDK contract tests:

~~~bash
PYTHONPATH=sdk python3 -m unittest discover -s tests/foundation -v
~~~

Start with [Extension Authoring](docs/EXTENSION_AUTHORING.md). The SDK is experimental: automatic adapter discovery, sandboxing, hosted execution, and a stable cross-version plugin ABI are not implemented.

## Local Runtime

The Runtime is a separate experimental Python package. It provides a local execution gateway and an MCP-to-MCP proxy that exposes only operator-mapped downstream tools. It also includes an experimental ERC-7715 Provider Bridge for four allowlisted permission methods, routed through deterministic policy and request-bound one-use approval for permission requests. The Agent cannot choose the destination URL, route, upstream tool name, or downstream authentication headers.

Install the Runtime's dependencies and run its tests:

~~~bash
python3 -m pip install -r runtime/requirements.txt
PYTHONPATH=runtime python3 -m unittest discover -s tests/runtime -v
~~~

See [Runtime documentation](runtime/README.md). The Runtime ingress is loopback-only. It does not include a production OAuth/JWT verifier or a browser/GUI wallet approval interface. For ERC-7715 permission requests, the opt-in `request_terminal_approval` helper can display the exact request and issue a request-bound, single-use token after a typed local challenge; it must run only inside the trusted embedding process and is not identity verification. Approval-required MCP calls remain fail-closed by default. A trusted embedding process may now provide the optional local `approval_handler` callback to connect its own confirmation surface. The callback runs only after policy returns `approval_required`; missing, declined, empty, or failed approvals still block execution. This is a local integration hook, not a built-in wallet UI or production identity verification. A downstream endpoint that remains directly accessible to an Agent can be used to bypass the proxy; protected credentials and calls must remain behind the Runtime.

## Evidence and interpretation

A passing test means that the stated assertions matched the named implementation under the recorded conditions. Depending on the target, reports can include the Test Pack snapshot, source/version information, test counts, and observed decision, enforcement, execution, or postcondition fields.

These dimensions must not be conflated:

| Dimension | Question |
|---|---|
| Permission decision | Did the policy or target return allow or deny? |
| Enforcement | Did the component controlling the action apply that result? |
| Execution | Did the protected operation run? |
| Postcondition | Did the resulting state match the expected state? |

A dimension that was not observed is **unknown**, not proof that the action was safely blocked.

## Safety and product boundaries

AVERRAIL is developer tooling, not a security certification. It does not provide wallet custody, key management, a general-purpose firewall for every Agent path, universal agent identity, or a hosted testing service. The repository's wallet-related adapters use local test environments or provider fixtures; they do not sign or broadcast real transactions or move live assets.

Never put seed phrases, private keys, production tokens, or customer data into Test Packs, adapter fixtures, reports, or contribution records. Review any executable Adapter before running it.

## Repository map

~~~text
.
├── .github/workflows/       # CI workflows
├── community/registry/      # Contribution attestations
├── docs/                    # User, architecture, integration, and protocol docs
├── examples/                # Example Test Packs and AVR-001 scenarios
├── integrations/            # Target-specific adapters and Test Packs
├── runtime/                 # Local execution gateway and MCP proxy
├── schemas/                 # Versioned JSON schemas
├── scripts/                 # AVR-001 CLI and contribution tools
├── sdk/averrail_foundation/ # Experimental Test Pack / Adapter SDK
├── site/                    # GitHub Pages site and whitepaper
└── tests/                   # AVR-001, SDK, integration, Runtime, and community tests
~~~

## Documentation

- [First-run user guide](docs/USER_GUIDE.md)
- [Product architecture](docs/PLATFORM_ARCHITECTURE.md)
- [Technical whitepaper](docs/WHITEPAPER.md)
- [Integration targets and test boundaries](docs/INTEGRATION_TARGETS.md)
- [Extension authoring](docs/EXTENSION_AUTHORING.md)
- [Runtime](runtime/README.md)
- [Open Contribution Protocol](docs/OPEN_CONTRIBUTION_PROTOCOL.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Project status

AVERRAIL is under active development. The Foundation SDK, Runtime, integration adapters, and contribution protocol are experimental and may change. The repository does not claim that any adapter certifies an entire wallet, Agent, framework, or protocol.

**AVERRAIL** · Permission behavior should be testable, not assumed.
