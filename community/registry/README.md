# Contribution Registry

This directory stores exportable contribution attestations.

## Record location

`community/registry/records/<github-handle>/<attestation-id>.json`

Use the contract in `schemas/contribution-attestation-v0.1.schema.json`. Start with:

- `verification.status: "submitted"`;
- one or more evidence links;
- the exact repository-relative artifact path;
- the commit SHA that contains the artifact.

Do not create a record for a hypothetical contributor or unverified example. A record is included in the verified registry only after maintainer review and merge.

## Validation

From the repository root:

```bash
python scripts/validate_contribution.py community/registry/records
```

The validator checks structure and basic consistency. It does not verify the truth of evidence, independence of adoption, authorship, or security quality.
