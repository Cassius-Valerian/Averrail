# AVERRAIL Roadmap

This roadmap distinguishes implemented code from proposed expansion. New integrations are not supported until their tests are reproducible against a named implementation and version.

## Stage 1 — Verify and package AVR-001 (1.0 candidate)

**Target:** MetaMask Delegation Framework `AllowedTargetsEnforcer`, upstream ref `v1.3.0`.

- [x] Pin the initial upstream target.
- [x] Add seven baseline Solidity cases.
- [x] Add the Foundry runner and guided CLI.
- [x] Produce JUnit XML and versioned JSON reports.
- [x] Add CI coverage for the baseline and custom scenario paths.
- [ ] Obtain independent reproduction from a clean environment.
- [ ] Review test assumptions against the pinned upstream source.
- [ ] Complete a secret scan of repository history before changing repository visibility.

**1.0 boundary:** a local developer test kit for one Solidity enforcement component. It is not a hosted service, general runtime firewall, general PDP/PEP, agent protocol integration, audit, or certification.

## Stage 2 — Establish the extension foundation (experimental branch)

**Current work:** `feature/foundation-sdk-v0.1`.

- [x] Define an initial declarative Test Pack contract.
- [x] Add a Python Adapter protocol.
- [x] Add a shared runner and evidence model.
- [x] Distinguish policy decision, enforcement, execution, and postcondition.
- [x] Add a CLI to create, validate, and run declarative test packs.
- [x] Generate a trusted local Adapter scaffold without executing generated code.\n- [x] Require explicit adapter selection at run time; packs cannot import code.\n- [x] Exercise the A2A adapter through the common runner and CLI in CI.\n- [x] Add an example pack, authoring guide, unit tests, and dedicated CI workflow.
- [x] Verify the first Foundation SDK and adapter CI runs; all three CI jobs passed on the current draft PR.
- [ ] Review and refine the contract against AVR-001 and the A2A prototype.
- [ ] Port at least one real existing target into the adapter contract.
- [ ] Publish a stable version only after API review and independent reproduction.

**Boundary:** no automatic loading of third-party adapter code, no marketplace, no hosted runner, and no claim of sandboxing in v0.1.

## Stage 3 — Expand wallet and smart-account coverage

Proposed order:

1. Complete AVR-001 for MetaMask Delegation Framework.
2. Build one reproducible Safe Smart Account test target, starting with a named Allowance/Spending Limit or module boundary.
3. Evaluate ERC-7579 compatibility tests across named account/module implementations.
4. Track ERC-7715 wallet permission-request compatibility as exploratory work while the standard remains Draft.

Each integration must identify the exact implementation/version and must not imply support for an entire wallet when only one module or boundary has been tested.

See [Integration Targets](docs/INTEGRATION_TARGETS.md).

## Stage 4 — Expand Agent protocol coverage

1. [x] Port the local A2A receiver authorization prototype into the common Adapter, Test Pack, Runner, and Evidence contracts on this development branch.
2. [ ] Independently reproduce the A2A adapter run and add a separate in-task authorization lifecycle test using `TASK_STATE_AUTH_REQUIRED`; the state itself must never be treated as a permission grant.
3. [ ] Build one local MCP Streamable HTTP server test for a public tool and a protected tool, exercising the actual authorization boundary and discovery behavior.

Reuse A2A and MCP identity, message, task, and transport models. Do not create a replacement protocol.

## Stage 5 — Enable community-created extensions

Only after the authoring contract is stable and external developers can reproduce it:

- publish extension contribution templates and compatibility checks;
- add versioned metadata and explicit maintainership information;
- establish review and security expectations for executable adapters;
- consider an extension directory and discovery workflow.

A commercial service exchange is a separate business hypothesis. It is not required for the initial open foundation.

## Current non-goals

- A replacement for A2A, MCP, or other communication protocols.
- A proprietary policy language.
- A universal Agent safety score or security certification.
- A general-purpose runtime firewall.
- Wallet custody, private-key management, or transaction broadcasting.
- Unreviewed execution of third-party extensions.
- A token, payment rail, or marketplace in the first release.

Release decisions should be based on reproducible evidence and developer adoption, not on the number of integrations listed in the roadmap.
