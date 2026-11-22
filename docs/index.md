---
layout: page
title: AVERRAIL
permalink: /
---

# Permission boundaries for agent-connected systems

**Test permission behavior. Enforce local policy. Preserve evidence.**

AVERRAIL is a local-first developer toolkit for testing permission behavior and experimenting with controlled execution paths around agent-connected systems.

[Start with First Run](FIRST_RUN.md)

## What AVERRAIL does

- **Conformance testing:** describe expected permission behavior in Test Packs, exercise a named implementation through an Adapter, and preserve observed results.
- **Local execution mediation:** route selected Agent tool calls through an experimental Runtime that evaluates deterministic policy before dispatch.
- **Evidence:** distinguish policy decision, enforcement, execution, and postcondition rather than treating missing observations as proof of safety.

## Current scope

| Area | Current state |
|---|---|
| Permission conformance | Local test packs for named MetaMask, Safe Allowance Module, Runtime + Safe E2E, A2A, MCP, and ERC-7715 boundaries |
| Runtime | Experimental loopback-only Python Runtime with deterministic policy, MCP proxy, approval primitives, and local audit metadata |
| Developer demo | One-command local MCP walkthrough with allow, deny, pending approval, and offline evidence viewer |
| Wallet execution | No browser-wallet connection, deployed user Safe integration, production wallet adapter, wallet-side Runtime enforcement, or live transaction execution |
| Agent integration | Deterministic MCP Sample Agent plus an optional OpenAI-compatible model-driven tool-calling example |

## Quick start

~~~bash
git clone https://github.com/Cassius-Valerian/Averrail.git
cd Averrail
python3 scripts/averrail_dev.py doctor
python3 scripts/averrail.py demo
~~~

To run the local Runtime walkthrough:

~~~bash
python3 scripts/averrail_dev.py install --suite runtime
python3 scripts/averrail_dev.py demo
~~~

The one-command demo uses only loopback services and harmless in-memory handlers. The separate Runtime + Safe E2E suite uses disposable contracts and test accounts on a local in-memory Hardhat EVM; neither workflow needs a user's wallet, private key, seed phrase, production credential, paid API, external RPC, or real asset.

## Optional local-model Agent

An optional example uses an OpenAI-compatible local model endpoint to choose MCP tool calls, which are then checked by AVERRAIL Runtime. It is not required for the deterministic, no-model quick start. Remote model endpoints are disabled unless explicitly opted into over HTTPS.

## Documentation

- [First Run](FIRST_RUN.md)
- [Runtime guide](../runtime/README.md)
- [Integration targets and test boundaries](INTEGRATION_TARGETS.md)
- [Product architecture](PLATFORM_ARCHITECTURE.md)
- [Security policy](../SECURITY.md)
- [Developer Preview release checklist](DEVELOPER_PREVIEW_CHECKLIST.md)

## Important limitations

AVERRAIL is not a universal security product or certification. The Runtime is experimental. If an Agent can directly reach a downstream service or wallet, it can bypass a proxy-only policy boundary. Test results apply only to the named implementation, version, configuration, and observations in each report.

Do not use production credentials or live funds with these examples.
