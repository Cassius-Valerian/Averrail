# AVERRAIL Roadmap

The roadmap is intentionally sequential. Each stage must produce a working, independently checkable result before the next one begins.

## Stage 1 — Prove and package the first test kit (1.0 candidate)

**Target:** MetaMask Delegation Framework <code>AllowedTargetsEnforcer</code>, upstream ref <code>v1.3.0</code>.

- [x] Pin the initial upstream target.
- [x] Add seven baseline Solidity cases.
- [x] Add a standalone Foundry runner.
- [x] Generate bounded custom scenarios from JSON without executing user-supplied Solidity.
- [x] Add a guided CLI so users can run a demo or enter two addresses without editing JSON.
- [x] Produce JUnit XML and versioned JSON reports.
- [x] Preserve the exact scenario input beside custom-run reports.
- [x] Run Python, baseline, custom-scenario, and no-JSON demo tests in GitHub Actions.
- [ ] Ask an independent developer to reproduce the run from a clean environment.
- [ ] Obtain an independent review of the test assumptions against the pinned upstream source.
- [ ] Expand boundary coverage based on review findings.
- [ ] Select and publish an explicit open-source license.
- [ ] Complete a secret scan of the full Git history before changing repository visibility.

**1.0 boundary:** a local developer test kit, not a hosted web service, agent runtime firewall, general PDP/PEP, MCP/A2A integration, certification, or marketplace.

## Stage 2 — Build the smallest adapter contract

- [ ] Define the minimum interface for a test pack, target adapter, runner, and evidence report.
- [ ] Separate test intent from target-specific inputs without building a universal schema too early.
- [ ] Define a common result format for decision, execution, and postcondition outcomes.
- [ ] Compare OPA and Cedar using the same small allow/deny test set.
- [ ] Do not build a proprietary policy language until a real use case proves existing options inadequate.

## Stage 3 — Test one real MCP permission boundary

- [ ] Build a local MCP server with one public tool and one protected tool.
- [ ] Add a gateway or server-side policy check at the actual tool-call boundary.
- [ ] Test no credentials, valid credentials, insufficient scope, malformed requests, and policy changes.
- [ ] Respect MCP's transport-specific authorization model; do not treat HTTP and STDIO as interchangeable.
- [ ] Produce evidence identifying the server, configuration, test case, and decision.

## Stage 4 — Test one A2A delegation boundary

- [ ] Build a local two-agent handoff using the existing A2A task model.
- [ ] Test whether the receiving agent authorizes the requested action before execution.
- [ ] Exercise <code>TASK_STATE_AUTH_REQUIRED</code> as an authorization request, never as a permission grant by itself.
- [ ] Record identity/authentication assumptions, credential scope, policy decision, and observed outcome.
- [ ] Do not create a competing task manifest or transport protocol.

## Stage 5 — Open the extension ecosystem (long-term)

- [ ] Let third parties publish independently maintained test packs and adapters.
- [ ] Consider an extension directory only after useful external contributions exist.
- [ ] Consider agent discovery, work commissioning, or a service exchange only after repeated demand and trustworthy evidence of task outcomes.

## Current MVP non-goals

- A new MCP/A2A replacement protocol.
- A proprietary policy language.
- A universal agent safety score or security certification.
- A general-purpose runtime firewall.
- Wallet custody, private-key management, transaction signing, or broadcasting.
- Hosted agent execution, payment rails, tokens, or escrow.
- A task marketplace in the first release.
