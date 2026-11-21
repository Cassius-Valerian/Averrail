# Security Policy

## Scope

AVERRAIL is early developer tooling with a conformance-testing layer and an experimental local execution Runtime.

- AVR-001 runs a pinned upstream Solidity implementation in a temporary local Foundry environment.
- The Runtime is an experimental loopback-only Python package with deterministic policy checks, an MCP execution gateway, local approval primitives, and SQLite evidence.
- The optional model-driven Agent is a protocol demonstration restricted to harmless local demo tools. Model output is untrusted input and is not used to make AVERRAIL policy decisions.

The repository does not provide live wallet connectivity, custody, private-key management, transaction signing, or transaction broadcasting. Never submit seed phrases, private keys, production credentials, or customer data to AVERRAIL.

## Reporting a vulnerability

Do not publish private keys, seed phrases, access tokens, passwords, or personal data in an issue or pull request.

If private vulnerability reporting is enabled for this repository, use the Security tab's private vulnerability reporting flow. Otherwise, contact the repository maintainer through their GitHub profile and share only the minimum information needed to reproduce the issue.

## Current limitations

- AVR-001 is a focused conformance suite, not a security audit.
- The Runtime is experimental and loopback-only. Its local credentials are provisioned by the embedding process; production OAuth/OIDC/JWT identity-provider integration is not included.
- A proxy-only Runtime boundary can be bypassed if an Agent retains a direct path to the downstream service or its credentials.
- The optional `approval_handler` is trusted embedding-process code. Its terminal demo is a local confirmation challenge, not identity verification or a production consent interface.
- The ERC-7715 Runtime bridge uses an in-memory provider fixture. The Safe Allowance Module adapter runs upstream tests on an ephemeral local Hardhat EVM; neither connects to a user's wallet or verifies wallet-side enforcement.
- Evidence is local audit metadata, not a cryptographically signed or tamper-proof attestation.
- Passing tests do not certify the upstream framework or an application that uses it. The current test targets and coverage are limited to the cases documented in this repository.
- The project has not yet completed an independent security review.

## Supported versions

Before a stable public release, the project will document supported versions and a security response process. Until then, security reports are reviewed on a best-effort basis.
