# Security Policy

## Scope

AVERRAIL is early developer tooling. The current AVR-001 kit runs a pinned upstream Solidity implementation in a temporary local Foundry environment. It does not connect to live wallets, request secrets, sign transactions, or submit transactions.

## Reporting a vulnerability

Do not publish private keys, seed phrases, access tokens, passwords, or personal data in an issue or pull request.

If private vulnerability reporting is enabled for this repository, use the Security tab's private vulnerability reporting flow. Otherwise, contact the repository maintainer through their GitHub profile and share only the minimum information needed to reproduce the issue.

## Current limitations

- AVR-001 is a focused conformance suite, not a security audit.
- Passing tests do not certify the upstream framework or an application that uses it.
- The current test target and coverage are limited to the cases documented in this repository.
- The project has not yet completed an independent security review.

## Supported versions

Before a stable public release, the project will document supported versions and a security response process. Until then, security reports are reviewed on a best-effort basis.
