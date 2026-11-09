# Contributing to AVERRAIL

Thank you for considering a contribution.

AVERRAIL is in early development. The current project is a narrow permission-conformance test kit, not a general agent benchmark or security certification.

## Best contributions right now

1. Reproduce AVR-001 from a clean environment.
2. Review test assumptions against MetaMask Delegation Framework at the pinned upstream ref.
3. Propose focused negative or boundary cases.
4. Improve the local runner, report clarity, and troubleshooting guidance.
5. Discuss one concrete developer problem before proposing a new adapter.

## Before opening an issue

For a test failure, include:
- AVERRAIL commit;
- upstream repository and ref;
- Foundry version;
- operating system;
- exact command;
- relevant output.

Never include private keys, seed phrases, passwords, access tokens, or sensitive wallet data.

## Contribution principles

- Test real upstream behavior; do not present a mock as conformance.
- Keep each test case focused and explain its expected behavior.
- Record version and environment assumptions.
- Separate permission validation from execution and postcondition outcomes.
- Avoid unsupported claims of safety, security, or certification.
- Prefer a small, reviewable change over a broad framework proposal.

## Scope discipline

The current priority is AVR-001 and the adapter interface. MCP and A2A integrations are future work. AVERRAIL intends to complement those standards, not replace their transport, message, or task models.

## License

The repository is currently private and has no selected license. Do not assume that contributions or repository code may be redistributed or reused until an explicit license and contribution policy are published.
