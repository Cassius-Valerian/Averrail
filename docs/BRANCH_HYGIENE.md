# AVERRAIL branch hygiene

**Snapshot:** 5 December 2026  
**Default branch:** `main`  
**Current release candidate:** `main` (the exact release commit is recorded in the GitHub Preview Gate run and Release tag).

## Summary

The repository had 33 branches at the time of this review: `main`, 30 branches corresponding to merged PRs #2–#31, and two unmerged prototype branches.

The 30 PR branches below have now been deleted. Before deletion, each associated pull request was confirmed closed and merged, its head ref matched the branch name, and the branch HEAD exactly matched the recorded PR head SHA. The branches showed commits "ahead" in a normal compare against main because the repository used squash merges; the changes were merged into main as squash commits rather than preserving those branch commit SHAs in main's ancestry.

### Deleted merged PR branches

| Branch | Merged PR | Merge date |
|---|---:|---|
| `chore/public-readiness-cleanup` | #24 | 2026-11-17 |
| `docs/first-run-experience` | #25 | 2026-11-18 |
| `docs/preview-readiness-v0.1` | #22 | 2026-11-16 |
| `docs/runtime-erc7715-alignment` | #16 | 2026-11-14 |
| `feat/avr-001-scenario-builder` | #3 | 2026-11-08 |
| `feat/github-pages-preview-deploy` | #23 | 2026-11-17 |
| `feat/llm-approval-and-preview-hardening` | #29 | 2026-11-21 |
| `feat/local-evidence-viewer` | #27 | 2026-11-18 |
| `feat/runtime-mcp-approval-handler-v0.1` | #21 | 2026-11-16 |
| `feat/runtime-one-command-quickstart` | #28 | 2026-11-19 |
| `feat/runtime-safe-allowance-e2e` | #30 | 2026-11-22 |
| `feat/runtime-terminal-approval-prompt-v0.1` | #19 | 2026-11-14 |
| `feat/sample-agent-mcp-e2e` | #26 | 2026-11-18 |
| `feat/scenario-report-provenance` | #4 | 2026-11-08 |
| `feature/erc7715-provider-conformance-v0.1` | #10 | 2026-11-12 |
| `feature/foundation-sdk-v0.1` | #6 | 2026-11-12 |
| `feature/open-contribution-protocol-v0.1` | #8 | 2026-11-12 |
| `feature/portable-contributor-identity-v0.1` | #9 | 2026-11-12 |
| `feature/runtime-erc7715-approval-gateway-v0.1` | #11 | 2026-11-14 |
| `feature/runtime-erc7715-foundation-pack-v0.1` | #18 | 2026-11-14 |
| `feature/runtime-mcp-gateway-v0.1` | #7 | 2026-11-12 |
| `feature/unified-dev-entrypoint-v0.1` | #13 | 2026-11-13 |
| `feature/unified-evidence-envelope-v0.1` | #14 | 2026-11-13 |
| `fix/ci-foundry-reliability` | #2 | 2026-11-08 |
| `fix/dev-cli-httpx2-prerequisite` | #17 | 2026-11-14 |
| `fix/dev-cli-httpx-prerequisite` | #15 | 2026-11-14 |
| `fix/docs-and-public-scope-2026-11-12` | #12 | 2026-11-12 |
| `fix/runtime-request-snapshot-v0.1` | #20 | 2026-11-15 |
| `release/preview-gate-2026-11` | #31 | 2026-11-25 |
| `release/v1.0-no-json-ux` | #5 | 2026-11-12 |

Deletion evidence: [one-time cleanup workflow run](https://github.com/Cassius-Valerian/Averrail/actions/runs/45794509332). It recorded 30 deleted, 0 already absent, 0 skipped, and 0 failed. The workflow verified every branch SHA and merged PR immediately before deleting each ref.

## Superseded prototype refs scheduled for removal before public publication

Two unmerged prototype branches were retained during the previous audit. A source comparison on 5 December 2026 confirmed that their user-facing capabilities have been replaced by the newer implementations now present on `main`:

| Legacy branch | Reviewed branch head | Superseding implementation on main |
|---|---|---|
| `feat/safe-runtime-local-evm` | `a0e5422f843d87a4ab0446116cfd6375a2365bb1` | `integrations/runtime_safe_allowance/adapter.py`, `integrations/runtime_safe_allowance/README.md`, and `tests/integrations/test_runtime_safe_allowance_adapter.py` |
| `feature/a2a-authz-prototype` | `350b39220804289504a922b85df0830b108e9bd2` | `integrations/a2a/adapter.py`, `integrations/a2a/test-pack.json`, and `tests/integrations/test_a2a_adapter.py` |

The Safe prototype used a separate temporary bridge and worker. The current Runtime + Safe adapter is the newer implementation exercised by the preview test suite. The A2A prototype's earlier standalone receiver is superseded by the Foundation SDK adapter now on `main`. The old A2A branch also contains a superseded `ROADMAP.md`; the current main branch does not include that roadmap.

The public-preview workflow will delete only these two refs after the exact `main` commit passes the complete Preview Gate and the branch HEADs still match the reviewed SHAs above. If either SHA has changed, cleanup will fail closed and will not delete that ref.

## Operational status and limitation

- All historical PRs #2–#31 are closed and merged.
- PRs #2–#31 are closed and merged. PR #32 is the current dependency/branch-audit maintenance PR.
- The one-time SHA-verified cleanup workflow deleted all 30 merged PR branches on 26 November 2026. It did not use force updates.
- The remaining refs after cleanup are `main`, the active `chore/dependency-branch-audit` PR branch, and the two preserved unmerged prototype branches.
- Keep `feat/safe-runtime-local-evm` and `feature/a2a-authz-prototype` until their unique code has been reviewed and either ported or explicitly archived. Do not delete them as part of routine cleanup.

