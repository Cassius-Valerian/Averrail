<div align="center">

# AVERRAIL

### Test the permission boundaries around agent-authorized actions.

**Executable checks. Reproducible results. Clear limits.**

<code>TEST CASES → LOCAL RUNNER → EVIDENCE</code>

</div>

---

> **AVERRAIL 1.0 candidate · First test kit: AVR-001**
>
> AVERRAIL is a local developer toolkit for testing permission-enforcement behavior. Its first test pack targets MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> and runs the real Solidity implementation in Foundry.
>
> This candidate is deliberately limited to one integration. It does not provide a general agent runtime firewall, an MCP/A2A adapter, or an online hosted testing service.

## What AVERRAIL does

Agent-connected systems rely on permission rules to decide which actions are allowed. Those rules need to be tested against the component that actually enforces them.

AVERRAIL turns specific allow/deny expectations into repeatable tests against a real implementation. The current candidate focuses on one Solidity enforcer so that the test input, execution path, results, and limitations can be inspected.

## What works in the 1.0 candidate

| Component | Current implementation |
|---|---|
| AVR-001 test pack | 7 Solidity conformance tests for MetaMask <code>AllowedTargetsEnforcer</code> |
| Guided CLI | Quick demo and two-address allow/deny test; users do not need to create or edit JSON |
| Advanced scenarios | Bounded JSON remains available for developers who want to automate or version their own cases |
| Runner | Clones a pinned upstream version, runs Foundry locally, then removes the temporary checkout |
| Reports | JUnit XML and versioned JSON, including the scenario snapshot, source hash, and toolchain provenance |
| CI | GitHub Actions workflow covers Python tests, Foundry tests, and the guided demo path |

## Run AVERRAIL

### Requirements

- Git
- Foundry (<code>forge</code>)
- Python 3
- macOS or Linux; Windows users can use WSL

From the repository root, run:

~~~bash
python3 scripts/averrail.py
~~~

Choose one of the guided options:

1. **Quick demo** — no input needed. AVERRAIL generates a small example with one allowed target and one blocked target.
2. **Guided test** — enter one target address that should be allowed and one that should be blocked. AVERRAIL creates the test input internally.
3. **Baseline suite** — run the seven built-in conformance tests.

You can also run a specific mode directly:

~~~bash
python3 scripts/averrail.py demo
python3 scripts/averrail.py guided
python3 scripts/averrail.py baseline
~~~

### What the guided test asks

~~~text
Guided permission test
Enter one target that should be allowed, then one that should be blocked.

Allowed target address: 0x...
Blocked target address: 0x...

AVERRAIL generates two checks:
  ALLOW — the configured target is in the allowlist
  DENY  — the other target is outside the allowlist
~~~

The interactive path generates bounded JSON temporarily, validates it, and sends it through the same Foundry test runner. You do not need to write JSON. Advanced users can still supply a scenario file directly:

~~~bash
AVERRAIL_SCENARIOS_FILE=examples/avr-001-scenarios.json \
  bash scripts/run-avr-001.sh
~~~

Run the Python unit tests:

~~~bash
python3 -m unittest discover -s tests/python -v
~~~

The runner tests against the pinned MetaMask Delegation Framework ref <code>v1.3.0</code>. It uses a temporary local checkout and a local EVM. It does not connect to a live wallet, request a seed phrase, sign a transaction, broadcast a transaction, or access mainnet.

Reports are written to <code>reports/</code> (or a mode-specific subfolder). Custom runs include <code>avr-001-scenarios.json</code> beside the JSON and JUnit reports so the exact input can be reviewed and reused.

## Understand the result

A test result must say exactly what was tested.

| Layer | Question | Current status |
|---|---|---|
| Permission validation | Did the enforcer accept or reject the tested request? | **Tested by AVR-001** |
| Execution outcome | Did the requested operation actually execute? | Not tested by AVR-001 |
| Postcondition | Did execution produce the intended state? | Not tested by AVR-001 |

A passing test means that a specific assertion matched the behavior of a specific implementation under the recorded conditions. It does not prove that the whole wallet, agent, or framework is secure.

## Standards and possible future work

AVERRAIL does not replace agent communication protocols. The current candidate has no MCP or A2A integration.

- **A2A:** A future, narrowly scoped prototype may test whether a receiving agent checks authorization at the protected-action boundary during a two-agent task handoff. The test would reuse A2A's task model. A2A's <code>TASK_STATE_AUTH_REQUIRED</code> state indicates that further authorization is required; the state itself is not a permission grant.
- **MCP:** An integration may be considered later if a concrete server-side permission boundary and reproducible test target are identified.

These are planned experiments, not current features. See the [A2A v1.0.1 specification](https://a2a-protocol.org/v1.0.1/specification/) and the [MCP specification](https://modelcontextprotocol.io/specification/).

## Next engineering steps

1. Obtain an independent reproduction of AVR-001 and review the test assumptions against the pinned upstream source.
2. Define only the adapter interface needed by a concrete second test target.
3. Prototype a local A2A handoff and verify the receiving agent's authorization decision before a protected action.
4. Reassess additional integrations only after the current test target and the A2A experiment are reproducible.

## Scope and safety boundaries

AVERRAIL currently does not:

- manage wallets, private keys, or seed phrases;
- sign, submit, or broadcast transactions;
- execute transactions on mainnet or move real assets;
- run arbitrary user-provided code;
- act as a general-purpose runtime firewall;
- benchmark an agent's reasoning or guarantee its reliability;
- audit or certify a wallet, agent, contract, or framework.

## Repository map

~~~text
.
├── .github/workflows/avr-001.yml
├── LICENSE
├── CONTRIBUTING.md
├── SECURITY.md
├── README.md
├── docs/
│   ├── PLATFORM_ARCHITECTURE.md
│   ├── USER_GUIDE.md
│   └── WHITEPAPER.md
├── examples/
│   └── avr-001-scenarios.json
├── scripts/
│   ├── averrail.py
│   ├── build_scenarios.py
│   ├── run-avr-001.sh
│   └── write_run_report.py
├── site/
│   ├── index.html
│   └── whitepaper.html
└── tests/
    ├── avr-001/
    └── python/
        ├── test_build_scenarios.py
        ├── test_cli.py
        └── test_write_run_report.py
~~~

## Documentation

- [First-run user guide](docs/USER_GUIDE.md)
- [Product architecture](docs/PLATFORM_ARCHITECTURE.md)
- [Technical whitepaper](docs/WHITEPAPER.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [AVR-001 Solidity tests](tests/avr-001/AVERRAILAllowedTargetsEnforcer.t.sol)
- [Advanced custom scenario example](examples/avr-001-scenarios.json)

## Project access and release status

The repository is currently private and this is a **1.0 release candidate**, not a public stable release. **Apache License 2.0** is included on this candidate branch and applies to AVERRAIL-owned material; third-party components remain subject to their own licenses. Independent reproduction and test review are still pending, as is a final secret scan of the repository history.



## Foundation SDK preview (this development branch)

This branch contains an experimental authoring foundation for developer-created AVERRAIL extensions. It is separate from the 1.0 release candidate and is not yet a stable plugin interface.

The preview includes:

- a declarative JSON Test Pack format (`averrail.test-pack.v0.1`);
- a Python Adapter contract for connecting a pack to a named permission boundary;
- a shared runner and JSON evidence report;
- a CLI to create and validate starter Test Packs;
- an Adapter scaffold generator for developer-owned Python integrations;
- an explicit run command that invokes a locally selected trusted adapter;
- unit tests and a dedicated GitHub Actions workflow.

Create a starter Test Pack:

~~~bash
PYTHONPATH=sdk python -m averrail_foundation init \
  --id com.example.readonly-agent \
  --title "Read-only Agent Permission Checks" \
  --target-kind example.authorization-boundary \
  --adapter-id example.adapter \
  --output packs/readonly-agent.json

PYTHONPATH=sdk python -m averrail_foundation validate packs/readonly-agent.json
~~~

Generate an Adapter scaffold:

~~~bash
PYTHONPATH=sdk python -m averrail_foundation adapter-init \
  --id example.adapter \
  --target-kind example.authorization-boundary \
  --class-name ExampleAdapter \
  --output examples/adapters/example_adapter.py
~~~

After implementing the adapter against a real, isolated target, run the pack by explicitly selecting its Python class:

~~~bash
PYTHONPATH=sdk:.:examples/adapters python -m averrail_foundation run \
  packs/readonly-agent.json \
  --adapter example_adapter:ExampleAdapter \
  --output reports/readonly-agent.json
~~~

A Test Pack is data only. It cannot select or import executable code. The `run` command imports an adapter only when the developer explicitly names a local `module:ClassName`; only run code you wrote or reviewed and trust. The generated adapter is a scaffold, not a functioning integration. Automatic discovery, sandboxing, hosted execution, and an extension marketplace are not implemented.

The branch also includes an experimental A2A receiver adapter at `integrations/a2a/`. It exercises public Agent Card discovery, missing/unknown/insufficient credentials, and an authorized task through the common Test Pack, Adapter, Runner, and Evidence contracts. It uses static test fixture tokens and an in-memory action; it is not a production A2A identity integration.

Run this existing local experiment through the same developer-facing CLI:

~~~bash
python -m pip install -r integrations/a2a/requirements.txt
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/a2a/test-pack.json \
  --adapter integrations.a2a:A2AReceiverAdapter \
  --output reports/a2a-foundation.json
~~~

This demonstrates the current authoring/run path; it does not mean the A2A adapter is production-ready or independently certified.

### Existing experimental adapters on this branch

| Adapter | Exact tested boundary | Status |
|---|---|---|
| MetaMask Delegation Framework | `AllowedTargetsEnforcer.beforeHook`, pinned upstream ref `v1.3.0` | Foundation adapter and two-case pack added; full CI verification pending |
| A2A | Receiving-agent HTTP authentication and required-scope check before executor dispatch | Foundation adapter and five-case pack added; static test credentials and in-memory action only |

Run the MetaMask adapter through the shared Foundation runner (requires Python, Foundry, Git, and network access to fetch the pinned upstream source):

~~~bash
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/metamask_delegation/test-pack.json \
  --adapter integrations.metamask_delegation:MetaMaskAllowedTargetsAdapter \
  --output reports/metamask-foundation.json
~~~

This tests only the named MetaMask enforcer hook. It does not test the whole MetaMask wallet, transaction signing, transaction execution, or postconditions.

Run the A2A example (requires the optional A2A test dependencies):

~~~bash
python -m pip install -r integrations/a2a/requirements.txt
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/a2a/test-pack.json \
  --adapter integrations.a2a:A2AReceiverAdapter \
  --output reports/a2a-foundation.json
~~~

The A2A adapter is a local test fixture, not a production authentication integration. Both adapters are developer previews on this branch and are not part of the 1.0 candidate release.

### Existing experimental adapters on this branch

| Adapter | Exact tested boundary | Current status |
|---|---|---|
| MetaMask Delegation Framework | `AllowedTargetsEnforcer.beforeHook`, upstream ref `v1.3.0` | Two-case pack; full AVERRAIL CI passed after report-name parser fix |
| Safe Allowance Module | `AllowanceModule`, upstream ref `allowances/v1.0.0` | Three-case pack; isolated Foundation CI passed 3/3 |
| A2A | Receiving-agent HTTP authentication and required-scope check before executor dispatch | Five-case pack; Foundation CI passed |
| MCP | Official Python SDK `mcp==2.3.0`, Streamable HTTP resource-server boundary | Five-case adapter; Foundation CI passed 5/5 |

Run the MetaMask adapter through the shared Foundation runner (requires Python, Foundry, Git, and network access to fetch the pinned upstream source):

~~~bash
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/metamask_delegation/test-pack.json \
  --adapter integrations.metamask_delegation:MetaMaskAllowedTargetsAdapter \
  --output reports/metamask-foundation.json
~~~

This tests only the named MetaMask enforcer hook. It does not test the whole MetaMask wallet, transaction signing, transaction execution, or postconditions.

Run the Safe Allowance Module adapter (requires Python, Git, Node.js 22, pnpm 9, and network access to clone the pinned upstream repository and install its dependencies):

~~~bash
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/safe_allowance/test-pack.json \
  --adapter integrations.safe_allowance:SafeAllowanceModuleAdapter \
  --output reports/safe-allowance-foundation.json
~~~

This tests the named Safe Allowance Module source on a local Hardhat EVM. It does not test the whole Safe wallet, recipient-address restrictions, deployed accounts, or live assets.

Run the A2A example (requires the optional A2A test dependencies):

~~~bash
python -m pip install -r integrations/a2a/requirements.txt
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/a2a/test-pack.json \
  --adapter integrations.a2a:A2AReceiverAdapter \
  --output reports/a2a-foundation.json
~~~

Run the MCP Streamable HTTP example (requires the pinned official MCP Python SDK):

~~~bash
python -m pip install -r integrations/mcp/requirements.txt
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/mcp/test-pack.json \
  --adapter integrations.mcp:MCPAuthorizationAdapter \
  --output reports/mcp-foundation.json
~~~


Run the ERC-7715 provider fixture (no wallet or external dependencies required):

~~~bash
PYTHONPATH=sdk:. python -m averrail_foundation run \\
  integrations/erc7715_wallet/test-pack.json \\
  --adapter integrations.erc7715_wallet:ERC7715WalletAdapter \\
  --output reports/erc7715-provider.json
~~~

This is a local provider-method conformance fixture only. It does not test a production wallet, on-chain permission enforcement, or transaction execution.

The A2A and MCP adapters use static fixture tokens and harmless in-memory actions. They test local authorization boundaries only; neither implements production OAuth/JWT identity integration. The Foundation SDK adapters are experimental developer previews and are not part of the 1.0 candidate release.

See [Extension Authoring](docs/EXTENSION_AUTHORING.md), the [Open Contribution Protocol](docs/OPEN_CONTRIBUTION_PROTOCOL.md), the [Foundation SDK example pack](examples/foundation/minimal-allow-deny.json), the [A2A adapter example](integrations/a2a/README.md), and [Integration Targets](docs/INTEGRATION_TARGETS.md).

---

<div align="center">

**AVERRAIL** · Permission behavior should be testable, not assumed.

</div>
