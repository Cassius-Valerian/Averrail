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

Start with the local environment diagnostic and repository validation:

~~~bash
python3 scripts/averrail_dev.py doctor
python3 scripts/averrail_dev.py validate
~~~

Run the dependency-light core suite:

~~~bash
python3 scripts/averrail_dev.py test
~~~

Install optional Python packages and run other component suites when their system prerequisites are available:

~~~bash
python3 scripts/averrail_dev.py install --suite runtime
python3 scripts/averrail_dev.py test --suite runtime
python3 scripts/averrail_dev.py install --suite a2a
python3 scripts/averrail_dev.py test --suite a2a
python3 scripts/averrail_dev.py test --suite mcp
python3 scripts/averrail_dev.py test --suite metamask
python3 scripts/averrail_dev.py test --suite safe
python3 scripts/averrail_dev.py test --suite all
~~~

The install command manages Python packages only. Git, Foundry, Node.js 22, and pnpm 9 are separate system prerequisites. The doctor command shows what is available; the test command reports missing requirements and does not silently skip a requested suite. Test reports are written under <code>reports/dev/</code>.

The older component-specific commands remain available for focused debugging, including <code>python3 scripts/averrail.py baseline</code> and the direct unit-test commands in each component guide.


## License

The candidate branch includes Apache License 2.0 for AVERRAIL-owned material; see `LICENSE`. Third-party dependencies and copied upstream material remain subject to their respective licenses.
