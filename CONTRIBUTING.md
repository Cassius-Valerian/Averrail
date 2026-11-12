# Contributing to AVERRAIL

Thank you for considering a contribution.

AVERRAIL is an experimental developer toolkit for testing permission boundaries around agent-connected systems. A passing test applies only to its stated implementation, version, and boundary; it is not a general security certification.

## Contribution protocol

Read [Open Contribution Protocol](docs/OPEN_CONTRIBUTION_PROTOCOL.md) before submitting work. The process recognises useful work across Test Packs, Adapters, integrations, security research, maintenance, documentation, and community enablement. It does not rank contributors by lines of code, commits, stars, downloads, or followers.

### Get started

Create a portable contributor ID locally (no GitHub account required):

```bash
python scripts/portable_identity.py create --output averrail-identity.json
```

Optional external account links can be included with repeated `--account provider:subject` arguments. These are claims, not proof of account ownership.

To participate:
1. Open the Contribution submission issue template or a focused pull request.
2. Include the exact artifact path, commit SHA, and reviewable HTTPS evidence.
3. For new work, create a v0.2 attestation with `contributor.contributor_id` under `community/registry/records/<uuid>/`. Legacy v0.1 records remain valid but are not automatically attached to passports from a claimed GitHub handle; new work should use the portable contributor ID.
4. Set `verification.status: "submitted"`. Only a maintainer may mark the record verified.
5. Validate records and run protocol tests:

```bash
python scripts/validate_contribution.py community/registry/records
python -m unittest discover -s tests/community -v
```

Export and verify a portable passport bundle:

```bash
python scripts/portable_identity.py export --identity averrail-identity.json --registry community/registry/records --output averrail-passport
python scripts/portable_identity.py validate --bundle averrail-passport
```

No token, airdrop, cash reward, job, equity, or future compensation is promised. Recognition means attribution, reviewed evidence, and possible maintainer or collaboration opportunities.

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

Never include private keys, seed phrases, passwords, access tokens, private customer data, or sensitive wallet data. Follow `SECURITY.md` for vulnerability reports; do not publish sensitive exploit details in an issue.

## License

The candidate branch includes Apache License 2.0 for AVERRAIL-owned material; see `LICENSE`. Third-party dependencies and copied upstream material remain subject to their respective licenses.
