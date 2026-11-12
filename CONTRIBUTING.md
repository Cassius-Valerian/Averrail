# Contributing to AVERRAIL

Thank you for considering a contribution.

AVERRAIL is an experimental developer toolkit for testing permission boundaries around agent-connected systems. A passing test applies only to its stated implementation, version, and boundary; it is not a general security certification.

## Contribution protocol

AVERRAIL uses an evidence-first contribution process. Read [Open Contribution Protocol v0.1](docs/OPEN_CONTRIBUTION_PROTOCOL.md) before submitting work.

The protocol recognises useful work across Test Packs, Adapters, integrations, security research, maintenance, documentation, and community enablement. It does not rank contributors by lines of code, commits, stars, downloads, or followers.

To participate:

1. Use the **Contribution submission** issue template or open a focused pull request.
2. Include the exact artifact path, commit SHA, and reviewable HTTPS evidence.
3. New contribution records belong under `community/registry/records/<github-handle>/`.
4. Set a new record to `verification.status: "submitted"`. Only a maintainer may mark it `verified`.
5. Validate records and run the protocol tests:

```bash
python scripts/validate_contribution.py community/registry/records
python -m unittest discover -s tests/community -v
```

To propose a bounded community task, use the **Open challenge** issue template. Each challenge needs explicit acceptance criteria and a reviewer who is not the sole author/verifier.

No token, airdrop, cash reward, job, equity, or future compensation is promised by contributing. Recognition is attribution, review-backed records, compatibility status for a named boundary, and possible maintainer or collaboration opportunities.

## Best contributions right now

1. Reproduce existing Test Packs and adapters from a clean environment.
2. Review test assumptions against the exact pinned upstream implementation.
3. Propose focused negative, boundary, or lifecycle cases.
4. Improve Adapter quality, evidence clarity, and troubleshooting guidance.
5. Build a small, independently reproducible integration.
6. Help another developer complete a verifiable first integration.

## Development checks

For the AVR-001 candidate:

```bash
python3 -m unittest discover -s tests/python -v
python3 scripts/averrail.py
python3 scripts/averrail.py baseline
```

For Foundation and Runtime work, follow the commands in the relevant package README and CI workflow. A full run may require Foundry, Node.js, or optional integration dependencies.

## Before opening an issue

For a test failure, include the AVERRAIL commit, upstream repository and ref, relevant tool versions, operating system, exact command, and the smallest useful output.

Never include private keys, seed phrases, passwords, access tokens, private customer data, or sensitive wallet data.

## Contribution principles

- Test real upstream behavior; do not present a mock as conformance.
- Keep each test case focused and explain its expected behavior.
- Record version and environment assumptions.
- Separate permission validation from execution and postcondition outcomes.
- Avoid unsupported claims of safety, security, or certification.
- Prefer a small, reviewable change over a broad framework proposal.
- Disclose copied code, dependencies, and their applicable licenses.
- Follow `SECURITY.md` for vulnerability reports; do not publish sensitive exploit details in an issue.

## Scope discipline

AVERRAIL intends to complement existing agent and tool protocols, not replace their transport, message, or task models. An integration is supported only at its explicitly tested boundary and version.

## License

The candidate branch includes Apache License 2.0 for AVERRAIL-owned material; see `LICENSE`. Third-party dependencies and copied upstream material remain subject to their respective licenses. Check the relevant notices before redistributing bundled or modified third-party components.
