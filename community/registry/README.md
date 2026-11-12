# Contribution Registry

New attestations should use v0.2 and a portable contributor ID:

`community/registry/records/<uuid>/<attestation-id>.json`

Use `schemas/contribution-attestation-v0.2.schema.json`. The directory name is the UUID component of `urn:averrail:contributor:<UUIDv4>`. Legacy v0.1 records with GitHub handles remain valid and should not be rewritten. They are not automatically included in portable passports because an unverified handle claim is not proof of account ownership.

Create an identity file locally:

```bash
python scripts/portable_identity.py create --output averrail-identity.json
```

Export a self-contained passport bundle:

```bash
python scripts/portable_identity.py export --identity averrail-identity.json --registry community/registry/records --output averrail-passport
python scripts/portable_identity.py validate --bundle averrail-passport
```

External account links are optional, explicitly unverified claims. The bundle includes SHA-256 hashes for integrity checking, not digital signatures or proof of authorship. The validator checks record structure and consistency; evidence and contribution quality still require human review.

Run the contribution checks:

```bash
python scripts/validate_contribution.py community/registry/records
python -m unittest discover -s tests/community -v
```
