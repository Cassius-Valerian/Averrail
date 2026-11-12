# AVERRAIL Open Contribution Protocol

**Status:** Experimental protocol v0.1 with portable identity extension v0.1.  
**Scope:** Contribution intake, evidence, recognition, and maintainer review.  
**No token, payment, financial reward, or security certification is created by this protocol.**

## 1. Principles

1. Proof before recognition; claims must include reviewable evidence.
2. Utility over activity; commits, lines, stars, downloads, and followers are not reward measures by themselves.
3. Contributors retain attribution; derivative work identifies upstream sources.
4. Open entry and human review; no self-verification.
5. Portable identity; a contributor ID does not depend on GitHub or any particular repository.
6. Privacy by default; no legal name, email, wallet address, keys, private logs, or personal data is needed.
7. No speculative economics; no token, airdrop, cash, equity, future allocation, or compensation is promised.

The current contribution intake is implemented through GitHub templates, but identity records and passport bundles are portable and can be exported independently.

## 2. Portable Contributor Identity

The platform-neutral identifier format is `urn:averrail:contributor:<UUIDv4>`. It is generated locally by the contributor and is not issued by GitHub, AVERRAIL, or a central service. It is a stable namespace for linking a contributor's records across repositories and platforms; it does not establish a real-world identity.

A passport uses `schemas/contributor-passport-v0.1.schema.json` and includes the contributor ID, optional pseudonym, optional external account references, and a manifest of attestations. GitHub, GitLab, Codeberg, SourceHut, Bitbucket, and other account references are optional and marked `claimed`. This implementation does not verify account ownership via OAuth, challenge-response, signatures, or provider APIs. A claimed link must never be presented as a verified identity.

Create an identity file locally, without a GitHub account:

```bash
python scripts/portable_identity.py create --output averrail-identity.json
```

Optional pseudonym and account reference:

```bash
python scripts/portable_identity.py create \
  --output averrail-identity.json \
  --display-name "Your pseudonym" \
  --account github:your-handle \
  --account gitlab:your-account-id
```

Account references are for portability and discovery only. They do not prove that the passport holder controls those accounts.

## 3. Contribution Attestations

A Contribution Passport is an exportable collection of individual JSON attestations, not a proprietary account balance. New v0.2 attestations use `schemas/contribution-attestation-v0.2.schema.json` and identify the contributor using `contributor.contributor_id`. They do not require a platform handle.

Legacy v0.1 attestations use `schemas/contribution-attestation-v0.1.schema.json` and identify contributors by GitHub handle. They remain valid and continue to be structurally validated, but portable passport export deliberately does **not** auto-attach them based on a matching handle. A handle in a passport is only a claim, not proof of account ownership; auto-linking would create an impersonation path. Existing records are not silently rewritten. A separately reviewed migration mechanism is not implemented in this version.

New v0.2 records use an HTTPS repository URL and, when reviewed or rejected, identify the reviewer with `verification.reviewed_by_contributor_id`. New v0.2 registry records should be stored under `community/registry/records/<uuid>/<attestation-id>.json`, using the UUID component of the contributor ID. The validator continues to accept v0.1 records stored at their existing paths.

### Export and validate

```bash
python scripts/portable_identity.py export \
  --identity averrail-identity.json \
  --registry community/registry/records \
  --output averrail-passport

python scripts/portable_identity.py validate --bundle averrail-passport
```

The bundle contains `passport.json` and the attestation files under `attestations/`. It can be copied independently of this GitHub repository. SHA-256 digests detect file changes relative to the manifest; they are not signatures and do not authenticate the author or reviewer.

## 4. Evidence and Adoption

Acceptable evidence includes merged pull requests, issue discussions, reproducible test reports, versioned releases, documentation, maintainer reviews, and independent project adoption.

An `adopted` claim must include `independent_adoption` evidence identifying the independent project and linking to a public reference. Reviewers check that the adopting project is independent, the integration is real, and the evidence is not circular or self-created. Stars, downloads, forks, impressions, and self-reported counts are insufficient.

## 5. Recognition and Progression

The first release uses evidence-backed recognition, not points or ranked leaderboards. Possible roles are Explorer, Contributor, Verified Builder, Maintainer, and Technical Steward. Roles are descriptive, scoped, and revocable; they do not grant financial interests, tokens, or automatic voting power.

Recognition may include attribution, portable passport records, registry listing, compatibility status for a named version and boundary, public thanks, and maintainer opportunities. None guarantees a job, customer, income, or payment.

## 6. Review and Safety

- Contributors cannot verify their own records.
- Reviewers disclose conflicts and recuse themselves when appropriate.
- Duplicate, copied, trivial, or artificially split work may be consolidated or rejected.
- Security findings follow `SECURITY.md` and coordinated disclosure.
- An Adapter identifies the exact boundary and version it tests; it does not certify an entire wallet, agent, or framework.
- Contributors may appeal with additional evidence; a different maintainer should review where practical.
- Never submit private keys, seed phrases, credentials, tokens, private customer data, or sensitive wallet information.

Contributors retain applicable rights in original work. Accepted AVERRAIL-owned contributions follow the repository's Apache License 2.0 terms. Disclose third-party code and licenses.

## 7. Implementation Boundary

Implemented:
- v0.1 GitHub-handle and v0.2 portable-ID attestation schemas;
- dependency-free validator that accepts both formats;
- locally generated UUIDv4 contributor IDs;
- portable passport manifest, export, and validation CLI;
- SHA-256 bundle integrity checks;
- legacy v0.1 validation compatibility without automatic handle-to-passport linking;
- platform-neutral repository URLs and reviewer contributor IDs for v0.2.

Not implemented:
- account ownership verification;
- cryptographic signatures or signed attestations;
- central identity service, on-chain identity, wallet identity, or key management;
- automatic reputation scoring, token, airdrop, payment, staking, or revenue sharing;
- marketplace or hosted registry.

The validator checks structure and consistency only. Human review remains necessary to assess evidence truth, authorship, independence, and contribution quality.

## 8. First Contribution Path

1. Create a portable identity file with `scripts/portable_identity.py create`.
2. Submit a focused contribution with the artifact path, commit, and HTTPS evidence.
3. Use a v0.2 record with `contributor.contributor_id` for new work.
4. Set `verification.status` to `submitted`; only a maintainer may mark it verified.
5. Run:

```bash
python scripts/validate_contribution.py community/registry/records
python -m unittest discover -s tests/community -v
```

**Build independently. Verify collectively. Grow together.**
