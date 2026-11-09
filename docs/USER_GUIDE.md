# AVERRAIL 1.0 — First-run guide

AVERRAIL 1.0 is a local test kit for one real permission-enforcement component: MetaMask Delegation Framework's `AllowedTargetsEnforcer`. It is not an online service and does not currently test arbitrary agents, MCP servers, A2A handoffs, or live wallets.

## Requirements

- Git
- Python 3
- Foundry (`forge`)
- macOS/Linux, or Windows through WSL

## Start without JSON

From the repository root:

```bash
python3 scripts/averrail.py
```

Choose one:

- **1 — Quick demo:** two generated allow/deny checks using example addresses.
- **2 — Guided test:** enter one target that should be allowed and one that should be blocked.
- **3 — Baseline suite:** run the seven built-in conformance tests.
- **4 — Exit.**

Run a mode directly:

```bash
python3 scripts/averrail.py demo
python3 scripts/averrail.py guided
python3 scripts/averrail.py baseline
```

The guided flow validates the addresses, ensures they differ, generates the bounded scenario document internally, then invokes the same Solidity generator and Foundry runner as the advanced path. Users do not write JSON.

## What the result means

A custom run contains two generated checks in addition to the seven inherited baseline checks: the allowlisted target should be accepted by the enforcer, and the target outside the allowlist should be rejected.

The report separates permission validation from execution outcome and postcondition. AVR-001 does not execute a real external action and does not prove that an entire agent or wallet is secure.

## Evidence

After a guided or demo run, open the corresponding folder under `reports/`:

- `avr-001-run.json` — versioned AVERRAIL report
- `avr-001.junit.xml` — Foundry test results
- `avr-001-scenarios.json` — exact generated input used for the run

The report records the scenario SHA-256, and the saved snapshot lets another developer inspect or reuse the exact input.

## Advanced users

JSON remains supported for repeatable scripted runs:

```bash
AVERRAIL_SCENARIOS_FILE=examples/avr-001-scenarios.json \
  bash scripts/run-avr-001.sh
```

The JSON schema is bounded. It does not accept arbitrary Solidity source or shell commands.

## Safety boundaries

No seed phrase or private key is needed. No live wallet is connected. No transaction is signed or broadcast. A passing AVR-001 result is not a security audit or certification.
