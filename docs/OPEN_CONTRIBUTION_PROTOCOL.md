# AVERRAIL Open Contribution Protocol

**Status:** Experimental protocol v0.1  
**Scope:** Contribution intake, evidence, recognition, and maintainer review.  
**This protocol creates no token, payment obligation, financial reward, or security certification.**

## 1. Purpose

AVERRAIL should recognise useful ecosystem work rather than activity for its own sake. This protocol gives builders, testers, adopters, maintainers, researchers, and community contributors a common way to submit work and preserve attributable evidence.

The first implementation is GitHub-native and requires no paid infrastructure.

## 2. Principles

1. **Proof before recognition.** Claims link to reviewable artifacts or evidence.
2. **Utility over activity.** Lines changed, commits, stars, followers, downloads, and issue volume are not reward measures by themselves.
3. **Creators retain attribution.** Derivative work records both its upstream source and its own author.
4. **Open entry, human review.** Anyone with repository access may propose work; maintainers review evidence and conflicts.
5. **Portable records.** Contributors can export their JSON records and GitHub links.
6. **Privacy by default.** A GitHub handle or pseudonymous account is enough. Do not submit legal names, email addresses, wallet addresses, keys, private runtime logs, or personal data.
7. **No speculative economics.** No token, airdrop, cash, equity, future conversion, or compensation is promised.

## 3. Contribution categories

| Category | What qualifies | Example evidence |
|---|---|---|
| `test_pack` | A focused, reproducible permission-boundary test pack | Test Pack file, run report, CI run |
| `adapter` | An adapter tested against a named implementation and version | Adapter code, pinned target, conformance report |
| `integration` | A working integration or reference implementation | Integration PR, independent setup or test |
| `security_research` | A responsibly disclosed, reproducible finding or defensive test | Private advisory reference, maintainer review, fixed regression test |
| `maintenance` | Sustained compatibility, releases, or review work | Release, maintenance PRs, regression results |
| `documentation` | Accurate docs that materially improve adoption or implementation | Merged docs, reproducible instructions, external use |
| `community` | Concrete onboarding, triage, or education that enables others to contribute | Maintainer-confirmed onboarding or a downstream contribution |

Contribution types are separate from categories:

- `created`: authored a new artifact.
- `tested`: reproduced behavior or validated a target.
- `adopted`: an independent project uses the artifact.
- `maintained`: sustained care across time or versions.
- `enabled`: materially helped another person or project produce a verifiable contribution.

Each claim needs appropriate evidence.

## 4. Contribution Passport and attestations

A Contribution Passport is an exportable collection of individual JSON attestations, not a proprietary account balance.

Records use `schemas/contribution-attestation-v0.1.schema.json` and are stored at:

`community/registry/records/<github-handle>/<attestation-id>.json`

The identifier format is `avc-` followed by 16 lowercase hexadecimal characters. It is an identifier, not a cryptographic signature.

Each record contains the contributor handle; contribution category, summary, repository, artifact path, and Git commit; HTTPS evidence links; and verification status.

### Status lifecycle

1. **Submitted** — the contributor proposes a record. This is a claim, not an endorsement.
2. **Verified** — a maintainer reviewed the artifact, scope, and evidence and records the checks performed.
3. **Rejected** — a record was reviewed and not accepted, with a reason.

A merged record marked `verified` means AVERRAIL maintainers reviewed the stated evidence under this process. It is not cryptographic proof of identity, proof that every external claim is true, an independent security audit, or a guarantee of product safety. The validator checks structure; humans assess substance.

The registry is append-oriented. Correct records with a new superseding record rather than silently rewriting history. A contributor may request correction or removal of personally identifying material.

## 5. Evidence and adoption rules

Acceptable evidence includes merged pull requests, issue discussions, reproducible test reports, versioned releases, documentation, maintainer reviews, and independent project adoption.

For an `adopted` claim, the record must include `independent_adoption` evidence identifying the independent project and linking to a public reference. Reviewers should check that:

- the adopting project is controlled independently of the contributor;
- the integration is real and identifies the AVERRAIL artifact/version;
- the evidence is not a self-created fork, duplicate account, bot-generated event, or circular endorsement;
- adoption remains relevant to a maintained artifact.

Downloads, stars, forks, impressions, and self-reported usage counts are not sufficient adoption evidence. Do not ask users to share private telemetry to prove adoption.

## 6. Recognition and contributor progression

The first release uses evidence-backed recognition, not points or a ranked leaderboard.

Possible public roles are earned through relevant, reviewed work:

- **Explorer:** participates in discussion and testing.
- **Contributor:** has at least one accepted contribution.
- **Verified Builder:** creates a verified Test Pack, Adapter, or integration.
- **Maintainer:** is explicitly delegated responsibility for a component.
- **Technical Steward:** is trusted to help review standards and cross-project compatibility.

Roles are descriptive, scoped, and revocable when responsibilities are no longer maintained. They are not financial interests, governance tokens, or automatic voting power.

Recognition may include attribution, a Passport record, a Registry listing, compatibility status for a named version and boundary, public thanks, maintainer opportunities, and discovery for other developers. None guarantees a job, customer, income, or future payment.

## 7. Open Challenges

A challenge may be proposed by maintainers or community members using `.github/ISSUE_TEMPLATE/open_challenge.md`.

Every challenge must define:

- a concrete problem and bounded deliverable;
- checkable acceptance criteria;
- expected validation commands or review method;
- dependencies and safety constraints;
- the responsible reviewer;
- the recognition available on completion.

Challenges cannot advertise an AVERRAIL-funded cash reward, token, airdrop, or future allocation unless AVERRAIL has separately approved and disclosed an actual funded arrangement before work begins. A third party may independently sponsor work, but its identity, budget, selection criteria, payment terms, and responsibilities must be explicit and must not be represented as an AVERRAIL promise.

The challenge author should not be the sole verifier of their own completion.

## 8. Review and anti-abuse controls

- No self-verification. The contributor and reviewer must be different people.
- Reviewers disclose material conflicts and recuse themselves where appropriate.
- Duplicate, copied, trivial, or artificially split work may be consolidated or rejected.
- Adoption evidence must come from an independent project.
- Do not reward a vulnerability report merely for publishing exploit details. Security findings must follow `SECURITY.md` and coordinated disclosure.
- A Test Pack must be runnable, bounded, and tied to a named target/version; mocks must be labelled as fixtures.
- An Adapter must identify the exact boundary it tests. A passing Adapter does not certify an entire wallet, Agent, or framework.
- No single metric controls recognition. Review considers correctness, reproducibility, independent use, maintenance, and enablement.
- Contributors may appeal a decision with additional evidence; a different maintainer should review the appeal where practical.

No KYC, wallet connection, token holding, or paid membership is required.

## 9. Intellectual property and safety

Contributors retain applicable rights in their original work. Contributions accepted into this repository are made under the repository's Apache License 2.0 terms for AVERRAIL-owned material; consult `LICENSE` and disclose third-party code and its license before submission. Do not submit material you do not have permission to contribute.

Never include private keys, seed phrases, credentials, access tokens, private customer data, or sensitive wallet information. Report suspected vulnerabilities using `SECURITY.md`, not a public issue.

## 10. Implementation boundary in v0.1

Implemented by this protocol branch:

- versioned contribution-attestation schema;
- dependency-free structural validator;
- GitHub contribution and challenge issue templates;
- registry directory convention;
- CI validation for contribution records.

Not implemented:

- automatic reputation scoring or leaderboard;
- automated proof of independent adoption;
- cryptographic identity, signed passports, or on-chain records;
- tokens, mining, staking, airdrops, payments, or revenue sharing;
- a marketplace, hosted registry, or automated maintainer election.

These are explicit non-goals, not implied future entitlements.

## 11. Repository access and launch condition

The repository is currently private. Until its owner changes visibility, only users with repository access can submit pull requests or use these templates. This implementation does not change repository visibility.

Before inviting the wider public, complete the repository-history secret scan, review licensing and security disclosure procedures, and decide whether the project is ready to become public.

## 12. First contribution path

1. Read `CONTRIBUTING.md` and `SECURITY.md`.
2. Open a Contribution submission issue or a pull request.
3. Include the exact artifact path, commit SHA, and HTTPS evidence links.
4. Add a record with status `submitted` under `community/registry/records/`.
5. Run:

```bash
python scripts/validate_contribution.py community/registry/records
python -m unittest discover -s tests/community -v
```

6. A maintainer reviews the artifact and evidence. Only the maintainer may change the record to `verified` and add the review details.

**Build independently. Verify collectively. Grow together.**
