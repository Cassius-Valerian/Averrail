<div align="center">

# AVERRAIL

### Test the permission boundaries around agent-authorized actions.

**Executable checks. Reproducible results. Clear limits.**

<code>POLICY EXPECTATIONS → TEST RUNNER → EVIDENCE</code>

</div>

---

> **Early development · Current focus: AVR-001**
>
> AVERRAIL is a developer toolkit for testing whether a permission-enforcement component behaves as expected under defined conditions. The first test pack targets MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> against its real Solidity implementation in a local Foundry EVM.
>
> AVERRAIL does not currently evaluate an agent's intelligence, certify an agent as safe, enforce permissions across arbitrary runtimes, or provide an agent marketplace.

## The idea

AI agents can act through tools, smart accounts, and other connected systems. Those systems need permission boundaries. A policy is only useful when its actual enforcement behavior can be tested and independently reproduced.

AVERRAIL focuses on one narrow question:

**Does this permission component allow the cases it should allow—and reject the cases it should reject?**

We start with one real integration, prove the testing workflow, and expand only when each new integration can be tested clearly.

## What works today

| Component | Current implementation |
|---|---|
| AVR-001 test pack | 7 Solidity conformance tests for MetaMask <code>AllowedTargetsEnforcer</code> |
| Custom scenarios | Bounded JSON input generates Solidity tests; no user-supplied Solidity is executed |
| Runner | Clones a pinned upstream version, runs Foundry locally, then removes the temporary checkout |
| Reports | JUnit XML and versioned JSON with source and toolchain provenance |
| CI | GitHub Actions runs Python tests and both baseline and custom Foundry suites |

The latest verified cloud run completed **16 Python unit tests**, **7 baseline Solidity tests**, and **9 Solidity tests in the custom-scenario run**. The latter includes the seven baseline tests plus two generated cases. The run also verified the scenario report's source hash and metadata.

[Open the verified GitHub Actions run](https://github.com/Cassius-Valerian/Averrail/actions/runs/42595747486).

## Run AVR-001

### Requirements

- Git
- Foundry (<code>forge</code>)
- Python 3
- macOS or Linux; Windows users can use WSL

From the repository root:

~~~bash
bash scripts/run-avr-001.sh
~~~

Run the example custom scenarios:

~~~bash
AVERRAIL_SCENARIOS_FILE=examples/avr-001-scenarios.json \
  bash scripts/run-avr-001.sh
~~~

Run the Python unit tests:

~~~bash
python3 -m unittest discover -s tests/python -v
~~~

The runner tests against the pinned MetaMask Delegation Framework ref <code>v1.3.0</code>. It uses a temporary local checkout and a local EVM. It does not connect to a live wallet, request a seed phrase, sign a transaction, broadcast a transaction, or access mainnet.

Reports are written to <code>reports/</code>.

## Understand the result

A test result must say exactly what was tested.

| Layer | Question | Current status |
|---|---|---|
| Permission validation | Did the enforcer accept or reject the tested request? | **Tested by AVR-001** |
| Execution outcome | Did the requested operation actually execute? | Not tested by AVR-001 |
| Postcondition | Did execution produce the intended state? | Not tested by AVR-001 |

A passing test means that a specific assertion matched the behavior of a specific implementation under the recorded conditions. It does not prove that the whole wallet, agent, or framework is secure.

## Where AVERRAIL fits

AVERRAIL is not intended to replace existing agent standards.

- **MCP** defines a standard way for applications to expose tools and resources to AI clients, with an authorization model for supported HTTP-based deployments.
- **A2A** defines how independent agents discover and communicate with one another, including task and artifact exchange.
- **AVERRAIL's intended role** is to test permission policies and enforcement behavior around those integrations, and to produce evidence that can be reviewed and reproduced.

The MCP and A2A integrations are future work, not current features. AVERRAIL will use those standards where they fit rather than create a competing transport or task protocol.

## Product sequence

1. **Prove the test kit.** Make AVR-001 reproducible, review its assumptions, and collect independent developer feedback.
2. **Stabilize the adapter interface.** Make it straightforward to add another permission-enforcement target without changing the test runner's core.
3. **Add one agent-tool integration.** Evaluate an MCP permission-testing adapter only after the core interface is stable.
4. **Add agent-to-agent coverage.** Evaluate policy and delegation evidence around A2A task handoffs, while relying on A2A for communication and task lifecycle.
5. **Explore an extension ecosystem.** A directory or exchange for independently maintained test packs and agent capabilities is a long-term hypothesis—not part of the MVP.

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
├── docs/
│   ├── PLATFORM_ARCHITECTURE.md
│   └── WHITEPAPER.md
├── examples/
│   └── avr-001-scenarios.json
├── scripts/
│   ├── build_scenarios.py
│   ├── run-avr-001.sh
│   └── write_run_report.py
├── site/
│   ├── index.html
│   └── whitepaper.html
└── tests/
    ├── avr-001/
    └── python/
~~~

## Documentation

- [Product architecture](docs/PLATFORM_ARCHITECTURE.md)
- [Technical whitepaper](docs/WHITEPAPER.md)
- [Roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
- [AVR-001 Solidity tests](tests/avr-001/AVERRAILAllowedTargetsEnforcer.t.sol)
- [Custom scenario example](examples/avr-001-scenarios.json)

## Project access and license

The repository is currently private. A license has not yet been selected. Do not assume that the code may be redistributed or reused until the project publishes an explicit license.

---

<div align="center">

**AVERRAIL** · Permission behavior should be testable, not assumed.

</div>
