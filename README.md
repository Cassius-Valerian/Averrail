<div align="center">

# AVERRAIL

### Permission rules should be testable. Not assumed.

**Reproducible conformance tests for AI-agent wallet permission infrastructure.**

`VERIFY THE RULES. UNDERSTAND THE BOUNDARIES.`

</div>

---

> **Project status · Early development**
>
> AVERRAIL is a developer testing tool. Its first suite, **AVR-001**, tests MetaMask Delegation Framework's `AllowedTargetsEnforcer` against the pinned upstream Solidity implementation. It is not a wallet, custody product, transaction relay, audit, or security certification.

## Why AVERRAIL?

Permission rules should not be trusted merely because they exist in code or configuration. Developers need repeatable evidence that a rule accepts the operations it is meant to allow and rejects the operations it is meant to block.

AVERRAIL starts with a narrow, verifiable question: does the upstream enforcer behave as expected under a defined set of local test conditions?

## First test kit: AVR-001

**Target:** MetaMask Delegation Framework — `AllowedTargetsEnforcer`  
**Default upstream ref:** `v1.3.0`  
**Execution:** Foundry local EVM  
**Baseline test cases:** 7

| Test case | Expected behavior |
|---|---|
| Listed target | Accept |
| Second listed target | Accept |
| Target outside the allowlist | Revert |
| Empty terms | Revert |
| Invalid terms byte length | Revert |
| Batch call type | Revert |
| Try execution mode | Revert |

The tests call the upstream enforcer implementation locally. They do not connect to a live wallet, use private keys, sign or broadcast transactions, or interact with mainnet.

## Run the baseline suite

### Requirements

- Git
- Foundry (`forge`) on your PATH
- Python 3
- macOS or Linux; Windows users can use WSL

From the repository root:

```bash
bash scripts/run-avr-001.sh
```

The runner:

1. Clones the MetaMask Delegation Framework at the pinned `v1.3.0` ref.
2. Fetches the upstream repository's required submodules.
3. Copies the AVERRAIL test into the upstream Foundry project.
4. Runs the seven baseline Solidity tests in a local EVM.
5. Writes JUnit XML and a versioned AVERRAIL JSON report.
6. Removes the temporary upstream checkout on exit.

No AVERRAIL API key, paid service, wallet connection, or environment secret is required.

Reports are written to:

- `reports/avr-001.junit.xml`
- `reports/avr-001-run.json`

The JSON report records the exact upstream commit, AVERRAIL commit, Foundry version, test counts, per-test outcomes, and separate permission-validation, execution, and postcondition statuses. For custom runs it also records the scenario file name, SHA-256, schema version, scenario count, and scenario IDs, so a result can be tied to the exact input configuration.

## Custom permission scenarios (experimental)

AVR-001 can also generate Solidity tests from a bounded JSON scenario file. The input describes only:

- a unique scenario ID;
- the target address under test;
- the list of allowed target addresses;
- whether that target is expected to be allowed or denied.

Example:

```bash
AVERRAIL_SCENARIOS_FILE=examples/avr-001-scenarios.json bash scripts/run-avr-001.sh
```

Paths that are not absolute are resolved from the repository root. The scenario generator validates the file and creates a temporary Solidity test contract in the upstream checkout. Foundry then runs that generated contract against the real pinned `AllowedTargetsEnforcer` implementation. The generated contract also inherits the seven baseline tests.

The current JSON schema is `1.0.0`. It accepts 1–50 scenarios, lowercase snake_case IDs, 20-byte hex addresses, and the expected values `allow` or `deny`. It rejects duplicate IDs, duplicate allowed addresses, unexpected fields, invalid addresses, and contradictory expectations. It does not accept or execute user-supplied Solidity or other arbitrary code.

See [the example scenario file](examples/avr-001-scenarios.json) and [the generator](scripts/build_scenarios.py).

The scenario builder is an early CLI capability, not yet a graphical workbench. Its generated Solidity tests must pass CI before this feature is treated as validated.

## How to read a result

AVERRAIL separates three different questions:

| Layer | Question |
|---|---|
| **Permission validation** | Did the permission rule accept or reject the requested operation? |
| **Execution outcome** | Did the operation actually execute? |
| **Postcondition outcome** | Did the expected resulting state occur? |

**AVR-001 currently tests permission validation only.** A passing permission test does not establish that a later operation will execute successfully or produce the intended state.

A pass means only that the tested behavior matched the assertions under the stated conditions and upstream revision.

## Scope and non-goals

AVERRAIL is designed for reproducible, local developer testing. It does not:

- manage wallets or private keys;
- sign, submit, or broadcast transactions;
- move real assets;
- execute on mainnet;
- certify a wallet, enforcer, or framework as secure;
- guarantee that a permitted action will succeed;
- replace a professional security review or a protocol's own test suite.

## Project map

```text
AVERRAIL/
├── .github/
│   └── workflows/
│       └── avr-001.yml
├── docs/
│   └── WHITEPAPER.md
├── examples/
│   └── avr-001-scenarios.json
├── scripts/
│   ├── build_scenarios.py
│   ├── run-avr-001.sh
│   └── write_run_report.py
├── tests/
│   ├── avr-001/
│   │   └── AVERRAILAllowedTargetsEnforcer.t.sol
│   └── python/
│       └── test_build_scenarios.py
└── README.md
```

## Roadmap

- [x] Define the first narrow conformance target.
- [x] Write seven baseline test cases.
- [x] Add a standalone local runner.
- [x] Pin the Foundry CI toolchain and verify AVR-001: **7/7 passed**.
- [x] Add JUnit XML and versioned JSON run reports.
- [x] Add an experimental JSON-to-Solidity scenario generator.
- [ ] Validate custom generated scenarios in CI.
- [ ] Have an independent developer reproduce AVR-001.
- [ ] Expand coverage based on developer feedback.

Milestones are evidence-based. Additional enforcers and broader integration tests will follow only after the current kit is reproducible and reviewed.

## Agent task foundation (experimental)

AVERRAIL now includes a first draft of a portable, declarative agent task contract:

- [Platform architecture](docs/PLATFORM_ARCHITECTURE.md) — Check, Build, Protocol, and future Exchange surfaces.
- [Task Manifest v0.1 schema](protocol/v0.1/task-manifest.schema.json) — bounded task scope, parties, delegation reference, and evidence requirements.
- [Example manifest](examples/task-manifest.v0.1.json).
- [Local validator](scripts/validate_task_manifest.py) — dependency-free structural and scope validation.

Validate the example locally:

```bash
python3 scripts/validate_task_manifest.py examples/task-manifest.v0.1.json
python3 -m unittest discover -s tests/python -v
```

This is an experimental local contract, not a live A2A transport or execution service. Validation does not authenticate identity, prove provider consent, execute a task, or certify an agent as safe. The manifest must not be treated as authorization to perform external actions.

## Documentation

- [Technical whitepaper](docs/WHITEPAPER.md) — problem, design principles, test model, scope, and roadmap.
- [AVR-001 test source](tests/avr-001/AVERRAILAllowedTargetsEnforcer.t.sol)
- [Scenario example](examples/avr-001-scenarios.json)
- [Scenario generator](scripts/build_scenarios.py)
- [Standalone runner](scripts/run-avr-001.sh)

## Contributing

Early feedback is welcome, especially independent reproduction, corrections to test assumptions, additional negative and boundary cases, and documentation improvements.

When reporting a result, include the upstream ref, Foundry version, command used, and relevant output. Do not include private keys, seed phrases, or sensitive wallet data in issues.

## License

A license has not yet been selected. Until a license file is added, do not assume that this repository grants permission to redistribute or use its code.
