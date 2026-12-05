# AVERRAIL branch hygiene

**Review date:** 5 December 2026  
**Default branch:** `main`  
**Release candidate:** `v0.1.0-preview` (candidate branch pending merge and publication)

## Historical cleanup

Thirty branches associated with merged PRs #2–#31 were deleted after checking that each PR was merged and each branch head matched its recorded PR head SHA. The one-time cleanup workflow reported 30 deleted, 0 already absent, 0 skipped, and 0 failed. No force updates were used.

Evidence: [one-time cleanup workflow](https://github.com/Cassius-Valerian/Averrail/actions/runs/45794509332).

## Superseded prototype branches

The following two unmerged branches were reviewed on 5 December 2026 and are superseded by implementations already present on `main`:

| Legacy branch | Reviewed head | Current implementation on main |
|---|---|---|
| `feat/safe-runtime-local-evm` | `a0e5422f843d87a4ab0446116cfd6375a2365bb1` | `integrations/runtime_safe_allowance/` and `tests/integrations/test_runtime_safe_allowance_adapter.py` |
| `feature/a2a-authz-prototype` | `350b39220804289504a922b85df0830b108e9bd2` | `integrations/a2a/` and `tests/integrations/test_a2a_adapter.py` |

The Safe prototype's temporary bridge/worker and the A2A prototype's standalone receiver are superseded. The A2A branch also contains an obsolete `ROADMAP.md` that is not part of `main`.

These two refs are not required for the preview. They should be removed before the repository is made public, after confirming their heads still match the reviewed SHAs. Do not delete a ref if its head has changed; review it again first.

## Current branch and publication checks

- PR #32 is merged into `main` at `03c2ee16d81a93388751a410dca0a79b80bd6a02`.
- The release candidate branch contains documentation-only release preparation changes and must be merged through a reviewed PR.
- The latest recorded CI and Preview Gate runs on the current `main` commit passed:
  - [AVERRAIL CI](https://github.com/Cassius-Valerian/Averrail/actions/runs/46110156629)
  - [AVERRAIL Preview Release Gate](https://github.com/Cassius-Valerian/Averrail/actions/runs/46110156653)
- A successful run on an earlier commit is not evidence that a later release commit passed. Re-run and verify the required workflows against the final release commit.
- No public release tag or GitHub Release should be claimed until it exists and its target commit has been verified.
- Branch protection and repository visibility are separate repository-administration settings; verify both directly in GitHub after changing them.

## Public visibility warning

Making the repository public exposes all remaining branches, tags, commit history, issues, pull requests, Actions logs, and downloadable artifacts, subject to GitHub's public repository behavior. Remove superseded branches and review historical content before changing visibility.

Do not publish internal planning material, secrets, credentials, private keys, seed phrases, or personal data. A source-tree secret scan is useful but is not a substitute for human review of the full history and Actions evidence.
