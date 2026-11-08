# Contributing to AVERRAIL

Thank you for taking an interest in AVERRAIL.

AVERRAIL is in early development. The most useful contributions at this stage are careful reproduction, test review, documentation corrections, and narrowly scoped test cases.

## Before opening an issue

Please check whether the issue already exists. For a test failure, include:

- AVERRAIL commit or version;
- upstream repository and ref;
- Foundry version;
- operating system;
- exact command;
- relevant error output.

Never include private keys, seed phrases, credentials, or sensitive wallet data.

## Contribution principles

- Test real upstream behavior; do not replace the target with a mock and present it as conformance.
- Keep each test case focused and explain its expected behavior.
- Distinguish permission validation from execution and postcondition outcomes.
- State assumptions and upstream version dependencies.
- Avoid unsupported claims of security, safety, or certification.
- Keep changes small enough to review.

## Current contribution priorities

1. Reproduce AVR-001 from a clean environment.
2. Review test encoding, modes, and expected revert behavior against the pinned upstream source.
3. Identify missing negative and boundary cases.
4. Improve installation and troubleshooting documentation.

## Development status

The project has not yet selected a license. Until a license is added, do not assume that this repository grants permission to redistribute or use its code.

For now, please use GitHub Issues for factual bug reports and proposed improvements.