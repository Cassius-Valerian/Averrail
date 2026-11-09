<div align="center">

# AVERRAIL

### Test the permission boundaries around agent-authorized actions.

**Executable checks. Reproducible results. Clear limits.**

<code>POLICY EXPECTATIONS → TEST RUNNER → EVIDENCE</code>

</div>

---

> **AVERRAIL 1.0 candidate · First test kit: AVR-001**
>
> AVERRAIL is being built toward a **portable permission-assurance layer for agentic systems**: help developers define what an agent may do, test the real component that enforces those limits, and retain evidence of the result.
>
> **What this first release actually does:** it is a local conformance-testing toolkit for MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code>. It tests the real Solidity implementation in Foundry. It does not yet provide a general agent runtime firewall, an MCP/A2A integration, or an online hosted testing service.

## The idea

AI agents act through tools, accounts, and connected services. Developers need to know whether each real enforcement point follows the intended permission rules.

The long-term product has one responsibility: **make permission decisions around agent actions testable and explainable across different systems.**

The first wedge is deliberately small: does this real enforcement component allow what the policy intends—and reject what it should reject? AVERRAIL does not need to own every agent runtime or invent another communication protocol. It needs reliable test packs, adapters for real enforcement points, and evidence developers can reproduce.

## What works in the 1.0 candidate

| Component | Current implementation |
|---|---|
| AVR-001 test pack | 7 Solidity conformance tests for MetaMask <code>AllowedTargetsEnforcer</code> |
| Guided CLI | Quick demo and two-address allow/deny test; users do not need to create or edit JSON |
| Advanced scenarios | Bounded JSON remains available for developers who want to automate or version their own cases |
| Runner | Clones a pinned upstream version, runs Foundry locally, then removes the temporary checkout |
| Reports | JUnit XML and versioned JSON, including the scenario snapshot, source hash, and toolchain provenance |
| CI | GitHub Actions tests the Python code, baseline Foundry suite, sample scenarios, and the no-JSON demo path |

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

## Where AVERRAIL fits

AVERRAIL complements existing agent standards rather than replacing them.

- **MCP** standardizes tool and resource interaction. Its 2026-07-28 release adds method/tool-name headers that HTTP gateways can use for routing and authorization. Its authorization model is transport-specific; it is not a universal per-tool policy engine for every MCP deployment.
- **A2A** standardizes agent discovery, messages, tasks, and artifacts. A2A servers authenticate requests and authorize them using their own policies. Its <code>TASK_STATE_AUTH_REQUIRED</code> state requests further authorization; it does not itself grant permission for an operation.
- **AVERRAIL's intended role** is to test what the actual policy/enforcement point does and preserve reproducible evidence around that decision.

MCP and A2A integrations are future work, not current features. AVERRAIL will reuse their task, identity, and transport models rather than create competing ones. See the [MCP 2026-07-28 release](https://blog.modelcontextprotocol.io/posts/2026-07-28/) and [A2A authorization specification](https://a2a-protocol.org/v1.0.0/specification/).

## Product sequence

1. **Prove.** Independently reproduce AVR-001 and improve its test coverage.
2. **Generalize.** Define a small adapter contract and evaluate existing policy engines such as [OPA](https://www.openpolicyagent.org/docs) and [Cedar](https://docs.cedarpolicy.com/). Do not create a new policy language yet.
3. **Integrate.** Test one real MCP tool-permission boundary in a local server or gateway.
4. **Extend across agents.** Test permission and delegation evidence around A2A task handoffs, while reusing A2A's existing task model.
5. **Open the ecosystem.** Consider third-party test packs, discovery, and a service exchange only after developers are using and contributing to the verification layer.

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
├── ROADMAP.md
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
- [Roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [AVR-001 Solidity tests](tests/avr-001/AVERRAILAllowedTargetsEnforcer.t.sol)
- [Advanced custom scenario example](examples/avr-001-scenarios.json)

## Project access and release status

The repository is currently private and this is a **1.0 release candidate**, not a public stable release. **Apache License 2.0** is now included on this candidate branch. Independent reproduction and test review are still pending, and the repository history needs a final secret scan. The license applies to AVERRAIL-owned material; third-party components remain subject to their own licenses.

---

<div align="center">

**AVERRAIL** · Permission behavior should be testable, not assumed.

</div>
