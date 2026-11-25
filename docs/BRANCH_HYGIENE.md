# AVERRAIL branch hygiene

**Snapshot:** 25 November 2026  
**Default branch:** `main`  
**Current main commit:** `ec846ee04ff362af014875c4aba6484306e8efbc`

## Summary

The repository had 33 branches at the time of this review: `main`, 30 branches corresponding to merged PRs #2–#31, and two unmerged prototype branches.

The 30 PR branches below are safe deletion candidates: each associated pull request is closed and merged, and the current branch head exactly matches the source head recorded on that merged PR. The branches still show commits "ahead" in a normal compare against main because the repository used squash merges; the changes were merged into main as squash commits rather than preserving those branch commit SHAs in main's ancestry.

### Safe-to-delete merged PR branches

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

Before deleting any branch, GitHub's branch page should be used to confirm that the head SHA still matches the merged PR head listed in the PR.

## Preserve for review — not merged into main

| Branch | Unique commits ahead of main | Current content | Recommendation |
|---|---:|---|---|
| `feat/safe-runtime-local-evm` | 29 | Earlier Safe Runtime bridge prototype with a local demo, connector, TypeScript worker, and integration tests. This is not the same implementation as the later `integrations/runtime_safe_allowance` adapter. | Preserve until its unique Runtime/bridge code is explicitly reviewed and either ported or declared obsolete. |
| `feature/a2a-authz-prototype` | 26 | Earlier standalone A2A authorization experiment, with an ASGI server, tests, and a dedicated workflow. | Preserve until its unique behavior is compared with the merged A2A adapter. |

Neither prototype has a merged PR associated with its current branch head. Do not delete them as part of routine branch cleanup.

## Operational status and limitation

- All historical PRs #2–#31 are closed and merged.
- No open PR was found during this review.
- The GitHub connection used for this maintenance task can list and compare branches, create/update refs, and manage pull requests, but it does not expose a branch-delete operation. Therefore, this audit does **not** claim that the 30 safe candidates have been deleted.
- Do not use a force-update to move these branches to `main` as a substitute for deletion; that would rewrite their visible history rather than cleanly remove the refs.
- Delete only the 30 listed branches from GitHub's repository Branches page after confirming the head SHAs. Keep the two prototype branches until their code review is complete.

