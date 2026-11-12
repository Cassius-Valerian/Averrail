# Contributing to AVERRAIL

Thank you for considering a contribution.

AVERRAIL is in early development. The 1.0 candidate is a focused local permission-conformance test kit for MetaMask Delegation Framework's `AllowedTargetsEnforcer`, not a general agent benchmark or security certification.

## Best contributions right now

1. Reproduce AVR-001 from a clean environment.
2. Run the guided CLI without authoring JSON and report usability problems.
3. Review test assumptions against MetaMask Delegation Framework at the pinned upstream ref.
4. Propose focused negative or boundary cases.
5. Improve the local runner, report clarity, and troubleshooting guidance.
6. Discuss one concrete developer problem before proposing another test target.

## Development checks

```bash
python3 -m unittest discover -s tests/python -v
python3 scripts/averrail.py
python3 scripts/averrail.py baseline
```

A full AVR-001 run requires Git, Foundry, and Python 3.

## Before opening an issue

For a test failure, include the AVERRAIL commit, upstream repository and ref, Foundry version, operating system, exact command, and relevant output.

Never include private keys, seed phrases, passwords, access tokens, or sensitive wallet data.

## Contribution principles

- Test real upstream behavior; do not present a mock as conformance.
- Keep each test case focused and explain its expected behavior.
- Record version and environment assumptions.
- Separate permission validation from execution and postcondition outcomes.
- Avoid unsupported claims of safety, security, or certification.
- Prefer a small, reviewable change over a broad framework proposal.

## Scope discipline

The current priority is AVR-001. A local A2A authorization test is a planned experiment, not an implemented integration. AVERRAIL intends to reuse A2A's task and message model rather than replace the protocol.

## License

The candidate branch includes Apache License 2.0 for AVERRAIL-owned material; see `LICENSE`. Third-party dependencies and copied upstream material remain subject to their respective licenses. Check the relevant notices before redistributing bundled or modified third-party components.
