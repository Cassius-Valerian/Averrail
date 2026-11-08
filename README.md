<div align="center">

# ＡＶＥＲＲＡＩＬ

### Permission rules should be testable. Not assumed.

**Open-source conformance tests for AI-agent wallet permission infrastructure.**

`VERIFY THE RULES. UNDERSTAND THE BOUNDARIES.`

</div>

---

> **Project status · Early development**
>
> AVERRAIL is building a reproducible test suite for wallet permission enforcement. The first milestone, **AVR-001**, tests MetaMask's `AllowedTargetsEnforcer` against its upstream Solidity implementation. It is a developer testing tool—not a wallet, custody product, transaction relay, audit, or security certification.

## ◈ Why AVERRAIL?

AI agents are increasingly able to request actions through wallets and smart accounts. Those actions are governed by permissions, policies, and enforcement logic.

But a permission rule should not be trusted merely because it exists in code or appears in a configuration. Developers need a way to ask:

- Does the rule accept an operation that should be allowed?
- Does it reject an operation that should be blocked?
- Does it reject malformed permission data?
- Can another developer reproduce the same result against a known upstream version?

**AVERRAIL starts with one narrow question and tests it against real contract code.**

## ⌁ First test kit: AVR-001

**Target:** MetaMask Delegation Framework — `AllowedTargetsEnforcer`  
**Default upstream ref:** `v1.3.0`  
**Execution:** Foundry local EVM  
**Test cases:** 7

| Test case | Expected behavior |
|---|---|
| Listed target | Accept |
| Second listed target | Accept |
| Target outside the allowlist | Revert |
| Empty terms | Revert |
| Invalid terms byte length | Revert |
| Batch call type | Revert |
| Try execution mode | Revert |

These tests exercise the upstream enforcer implementation. They do not connect to a live wallet, use private keys, broadcast transactions, or interact with mainnet.

## ▶ Run AVR-001

### Requirements

- Git
- Foundry (`forge`) installed and available on your PATH
- macOS or Linux; Windows users can use WSL

### One command

From the repository root:

```bash
bash scripts/run-avr-001.sh
```

The runner:

1. Clones the MetaMask Delegation Framework at the pinned `v1.3.0` ref.
2. Fetches the upstream repository's required submodules.
3. Copies the AVERRAIL test into the upstream Foundry project.
4. Executes the seven conformance tests.
5. Writes a JUnit XML report and a versioned AVERRAIL JSON report.\n6. Removes the temporary checkout on exit.

No AVERRAIL API key, paid service, wallet connection, or environment secret is required. Git, Foundry (`forge`), and Python 3 must be installed locally.\n\nReports are written to `reports/avr-001.junit.xml` and `reports/avr-001-run.json`. The JSON report records the exact upstream commit, Foundry version, test counts, per-test outcomes, and separate permission-validation, execution, and postcondition statuses. The `reports/` directory is ignored by Git.

To explicitly select another upstream tag or branch:

```bash
AVERRAIL_UPSTREAM_REF=v1.3.0 bash scripts/run-avr-001.sh
```

Changing the upstream ref changes the code being tested. Always record the ref alongside a shared result.

## ⌘ How the test run works

```mermaid
flowchart TD
    A["AVERRAIL test kit"] --> B["Fetch pinned upstream source"]
    B --> C["Copy AVR-001 test into Foundry project"]
    C --> D["Run real Solidity enforcer in local EVM"]
    D --> E{"Assertions"}
    E -->|Expected behavior| F["PASS"]
    E -->|Unexpected behavior| G["FAIL"]
    F --> H["Review result and upstream ref"]
    G --> H
```

## ◉ Read a result correctly

AVERRAIL separates three different questions:

| Layer | Question |
|---|---|
| **Permission validation** | Did the permission rule accept or reject the requested operation? |
| **Execution outcome** | Did the operation actually execute? |
| **Postcondition outcome** | Did the expected resulting state occur? |

**AVR-001 currently tests permission validation only.** A passing permission test does not prove that a later operation will execute successfully or produce the intended state.

A pass means only that the tested upstream behavior matched the assertions under the stated test conditions and upstream ref.

## ⛨ Scope and non-goals

AVERRAIL is designed around reproducible developer testing.

It does **not** currently:
- manage wallets or private keys;
- sign, submit, or broadcast transactions;
- move real assets;
- execute on mainnet;
- certify a wallet, enforcer, or framework as secure;
- guarantee that a permitted action will succeed;
- replace a professional security review or a protocol's own test suite.

## ⌘ Project map

```text
AVERRAIL/
├── .github/
│   └── workflows/
│       └── avr-001.yml
├── docs/
│   └── WHITEPAPER.md
├── scripts/
│   └── run-avr-001.sh
├── tests/
│   └── avr-001/
│       └── AVERRAILAllowedTargetsEnforcer.t.sol
└── README.md
```

## ⟡ Roadmap

- [x] Define the first narrow conformance target.
- [x] Write seven AVR-001 test cases.
- [x] Add a standalone local runner.
- [x] Document the test kit and its boundaries.
- [ ] Verify the standalone runner in a clean CI run.
- [x] Add JUnit XML and versioned JSON run reports with upstream version metadata.
- [ ] Invite independent developers to reproduce and review AVR-001.
- [ ] Select the next enforcer based on evidence and developer feedback.

Milestones are evidence-based. New coverage will be added only after the current kit is reproducible and reviewed.

## ◈ Documentation

- [Technical whitepaper](docs/WHITEPAPER.md) — problem, design principles, test model, scope, and roadmap.
- [AVR-001 test source](tests/avr-001/AVERRAILAllowedTargetsEnforcer.t.sol)
- [Standalone runner](scripts/run-avr-001.sh)

## ⟡ Contributing

Early feedback is welcome, especially:
- independent reproduction of AVR-001;
- corrections to test assumptions or upstream-version behavior;
- suggestions for additional negative and boundary cases;
- documentation improvements.

Please include the upstream ref, Foundry version, command used, and relevant output when reporting a result. Do not include private keys, seed phrases, or sensitive wallet data in issues.

## License

A license has not yet been selected. Until a license file is added, do not assume that this repository grants permission to redistribute or use its code.