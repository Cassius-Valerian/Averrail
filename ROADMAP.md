# AVERRAIL Roadmap

This roadmap separates implemented work from experiments and proposed expansion. A target is not called supported until its adapter runs reproducible tests against a named implementation and version.

## Stage 1 — Package the first test kit (1.0 candidate)

**Target:** MetaMask Delegation Framework `AllowedTargetsEnforcer`, upstream ref `v1.3.0`.

- [x] Pin the initial upstream target.
- [x] Add seven baseline Solidity conformance cases.
- [x] Add the Foundry runner and guided CLI.
- [x] Produce JUnit XML and versioned JSON reports.
- [x] Add CI coverage for baseline and custom scenario paths.
- [ ] Obtain an independent reproduction from a clean environment.
- [ ] Review test assumptions against the pinned upstream source.
- [ ] Complete a secret scan of repository history before changing repository visibility.

**1.0 boundary:** a local developer test kit for one Solidity enforcement component. It is not a hosted service, general runtime firewall, general PDP/PEP, agent-protocol platform, audit, or certification.

## Stage 2 — Establish the extension foundation (experimental branch)

**Current work:** `feature/foundation-sdk-v0.1`.

- [x] Define the declarative Test Pack v0.1 contract and JSON Schema.
- [x] Add the Python Adapter and optional batch-adapter contracts.
- [x] Add the shared runner and evidence model.
- [x] Keep policy decision, enforcement, execution, and postcondition as separate result dimensions.
- [x] Add a CLI to create, validate, and run test packs.
- [x] Generate a trusted local Adapter scaffold.
- [x] Require explicit adapter selection at run time; packs cannot import code.
- [x] Port the A2A receiver fixture into the shared Adapter, Test Pack, Runner, and Evidence flow.
- [x] Add a MetaMask AllowedTargetsEnforcer adapter and two-case Test Pack.
- [x] Add a Safe Allowance Module adapter and three-case Test Pack.
- [x] Add an MCP Streamable HTTP authorization adapter and five-case Test Pack.
- [x] Add developer authoring documentation and integration target selection criteria.
- [x] Verify the MetaMask, A2A, and Safe Foundation paths in isolated CI runs.
- [x] Verify the MCP authorization adapter through the Foundation CI run (5/5 cases passed).
- [ ] Obtain an independent developer reproduction of every adapter.
- [ ] Obtain an independent developer reproduction of a pack and adapter.
- [ ] Review and stabilize the contract before publishing a stable SDK version.

**Boundary:** no automatic loading of third-party adapter code, no sandboxing claim, no hosted runner, and no extension marketplace in v0.1.

## Stage 3 — Expand wallet and smart-account coverage

1. Complete independent reproduction of the MetaMask adapter against the pinned `AllowedTargetsEnforcer` hook.
2. Expand Safe Allowance Module coverage to delegate removal, allowance revocation, and failure-path accounting using additional named upstream tests.
3. Evaluate ERC-7579 compatibility tests against named account and module implementations.
4. Track ERC-7715 wallet execution-permission request/response behavior as exploratory while the standard remains Draft.

Each integration must identify its exact implementation, version, and tested boundary. Testing one module does not mean AVERRAIL supports or verifies an entire wallet.

## Stage 4 — Expand Agent protocol coverage

1. [x] Port the local A2A receiver authorization prototype into the Foundation contracts.
2. [ ] Reproduce the Foundation A2A adapter independently.
3. [ ] Add a separate A2A in-task authorization lifecycle test around `TASK_STATE_AUTH_REQUIRED`; this state must never be treated as a permission grant.
4. [x] Build one local MCP Streamable HTTP adapter for public resource metadata and a protected tool, using the official Python SDK's resource-server authorization boundary.
5. [ ] Add the separate MCP OAuth authorization-server and production token-verifier test only after a concrete local identity-provider target is selected.

Reuse A2A and MCP identity, message, task, and transport models. Do not create replacement protocols.

## Stage 5 — Prepare the open contribution path (experimental protocol v0.1)

- [x] Define evidence-first contribution categories and review states.
- [x] Add a versioned Contribution Attestation schema and dependency-free validator.
- [x] Add GitHub issue templates for contributions and open challenges.
- [x] Add a contribution registry convention and CI validation.
- [ ] Obtain independent review of the protocol and validator.
- [ ] Open repository access only after the owner completes the history secret scan and explicitly changes visibility.
- [ ] Run a small pilot with external contributors before calling the protocol stable.
- [ ] Add maintainership and compatibility workflows based on demonstrated project needs.

The protocol currently provides attribution and review-backed evidence only. It does not implement points, a leaderboard, tokens, airdrops, payments, an on-chain identity system, or revenue sharing. A commercial service exchange remains a separate business hypothesis.

## Current non-goals

- A replacement for A2A, MCP, or other communication protocols.
- A proprietary policy language.
- A universal Agent safety score or security certification.
- A general-purpose runtime firewall.
- Wallet custody, private-key management, or transaction broadcasting.
- Unreviewed execution of third-party extensions.
- A token, payment rail, or marketplace in the first release.

Release decisions should be based on reproducible evidence and developer adoption, not the number of integrations listed on a page.
