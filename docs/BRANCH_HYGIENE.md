# Branch and release maintenance

**Review date:** 12 December 2026  
**Default branch:** `main`  
**Current public release:** `v0.1.0-preview` (Experimental Preview)

## Branch workflow

- Keep `main` as the canonical integration branch.
- Develop changes on short-lived topic branches and merge them through reviewed pull requests.
- Delete or retire merged and superseded branches after confirming that their changes are present in `main`.
- Do not use branch names, commit messages, pull-request descriptions, or repository documentation to publish private planning material.
- Publish versioned releases from reviewed commits. The release tag and its target commit should be checked after publication.

## Public repository review

A public repository exposes more than the default-branch working tree. Review branches, tags, commit history, pull requests, issues, workflow logs, and downloadable artifacts before and after publication.

Never commit private keys, seed phrases, passwords, access tokens, production credentials, customer data, or private operational details. Removing a file or branch reference does not guarantee that the content has disappeared from commits, pull requests, caches, or other references. Rotate any credential that has been exposed; history rewriting alone is not a substitute.

## Main-branch controls

As of this review, GitHub reports that branch protection is **not enabled** for `main`. Configure a repository ruleset or branch-protection rule that:

- requires pull requests before changes reach `main`;
- requires the `AVERRAIL CI` and `AVERRAIL Preview Release Gate` checks to pass;
- blocks force pushes and branch deletion; and
- requires the branch to be up to date before merging, where practical.

These are recommended controls, not active enforcement, until they are enabled in GitHub repository settings and verified there.

## Current preview baseline

The `v0.1.0-preview` release targets the `main` release commit. The Preview Release Gate and CI results are linked from the [release notes](releases/v0.1.0-preview.md).

AVERRAIL remains experimental developer tooling. Passing automated checks is evidence only for the checks that actually ran; it is not a security audit, certification, or guarantee of safety.
