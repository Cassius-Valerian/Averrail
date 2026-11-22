# AVERRAIL Developer Preview Release Gate

**Status: preparation checklist only. This file does not authorize publication.**

AVERRAIL currently contains a useful conformance toolkit and an experimental local Runtime. A preview release must describe that scope precisely and must not imply production wallet support, universal Agent protection, or a stable extension ABI.

## Current release facts to re-check

Before creating a Release, verify directly in GitHub:

- Repository visibility and default branch.
- All open pull requests and issues.
- Required Actions workflows and the exact run attached to the release commit.
- Release tags, existing Releases, and version numbers.
- README, SECURITY.md, license, contribution guide, and all external links.
- GitHub Pages availability for the repository visibility and current plan.

Do not assume that a private repository has a publicly reachable Pages site. The static site in this directory is publication-ready source only; repository visibility and Pages settings must be reviewed separately.

## Required gates

### 1. Source and secret review

- Scan the complete Git history and release tree for API keys, bearer tokens, private keys, seed phrases, signing material, personal email addresses, local paths, and accidental personal information.
- Review GitHub Actions logs and artifacts for credential disclosure.
- Confirm example credentials are generated at runtime, are short-lived, and are never committed or printed.
- Confirm no actual wallet key, recovery phrase, RPC credential, or customer data is required by the demo.
- Review dependency pins, GitHub Actions references, and upstream source licenses.
- Check SECURITY.md contact and vulnerability-reporting instructions.

A clean regex scan is not proof that a repository contains no secrets. History review and an independent review are still required before public publication.

### 2. Reproducibility and CI

- Run the Runtime workflow, Runtime + Safe local-EVM E2E workflow, AVR-001 workflow, Foundation SDK tests, A2A, MCP, Safe, and all supported local suites.
- Verify the one-command Runtime walkthrough and its SQLite/HTML evidence output from a clean environment.
- Verify deny and approval-pending requests do not reach connector dispatch.
- Verify the Runtime + Safe E2E workflow on the exact release commit: Runtime scope denial must not dispatch, a permitted transfer must update local state as expected, and an over-limit transfer must have a mined failed receipt with unchanged Safe/token/allowance state.
- Verify both deterministic and model-driven demo flows, including approved and declined local approval outcomes; model-server availability is an optional manual check and is not implied by CI.
- Confirm approval tokens are exact-request-bound, expire, and are single-use.
- Confirm all required workflows are green on the exact release commit.
- Review the generated release artifacts rather than treating a green badge as a security certification.

### 3. Runtime and wallet claims

The following limitations must remain visible in release notes and documentation:

- Runtime is experimental and loopback-only.
- A downstream tool or wallet reachable directly by the Agent can bypass a proxy-only Runtime boundary.
- Local credentials are provisioned by the embedding process; there is no production OAuth/JWT identity provider.
- The upstream Safe Allowance Module adapter tests selected tests in a local Hardhat EVM. The separate Runtime + Safe E2E adapter connects Runtime to a disposable Safe Proxy on an in-memory Hardhat EVM and verifies one pinned AllowanceModule path. Neither connects to a deployed user Safe, browser wallet, or external RPC.
- ERC-7715 Runtime tests use an in-memory provider fixture. They do not connect a browser wallet, verify wallet-side enforcement, or broadcast transactions.
- The default Sample Agent is a deterministic MCP client. There is also an optional model-driven MCP sample for a local OpenAI-compatible endpoint; it supports the trusted local approval challenge but is not a production Agent framework and no hosted provider is bundled.
- Evidence is local audit metadata, not a signed or tamper-proof attestation.

Do not describe any of these experiments as a production wallet adapter, universal firewall, security audit, certification, or mainnet-ready system.

### 4. Developer onboarding

- Verify a new developer can follow docs/FIRST_RUN.md without founder assistance.
- Test Python installation on a clean environment and document the supported Python version.
- Verify the doctor, validate, Runtime test, and one-command demo paths.
- Confirm the sample policy is understandable and unknown TOML keys fail closed.
- Check that reports and generated databases are not accidentally committed.
- Collect feedback from external developers before calling the interface stable.

### 5. Version and publication preparation

- Choose a preview version only after the source and CI gates pass.
- Add release notes with implemented features, exact boundaries, known limitations, and migration notes.
- Verify Apache-2.0 files and third-party license notices.
- Confirm repository name, description, topics, README links, and support/security links.
- Build and inspect the static Pages site from docs/.
- Review the public-facing repository identity and remove any unintended personal metadata.
- Use a signed or protected release tag where the repository configuration supports it.

## Explicit publication approval

Changing the repository from Private to Public, enabling public Pages, publishing a Release, creating a public tag, or announcing the project are external publication actions. Perform them only after the repository owner has reviewed the final contents and explicitly approved the visibility change.

## Go / no-go checklist

- [ ] Source and full history reviewed for secrets and personal data.
- [ ] All release workflows green on the release commit.
- [ ] Runtime demo reproduced from a clean environment.
- [ ] Wallet and Runtime limitations accurately stated.
- [ ] Dependency and third-party license review completed.
- [ ] First-run onboarding tested by an independent developer.
- [ ] Release notes and version reviewed.
- [ ] Pages site inspected.
- [ ] Repository owner explicitly approves public publication.
