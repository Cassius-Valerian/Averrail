# AVERRAIL — Developer User Guide

This guide explains how to use AVERRAIL's test runner, Foundation SDK, integration adapters, Runtime, and contribution tools. For the quickest route from setup to a first permission test, begin with the [First Run guide](FIRST_RUN.md).

## 1. Choose what you want to run

| Component | Purpose | Main prerequisites |
|---|---|---|
| AVR-001 | Test MetaMask Delegation Framework's <code>AllowedTargetsEnforcer</code> | Git, Python 3, Foundry |
| Foundation SDK | Create/validate Test Packs and run explicitly selected Python Adapters | Python 3 |
| Integration adapters | Test one named local permission boundary | Depends on the adapter; see each integration |
| AVERRAIL Runtime | Test local policy, approval, gateway, and MCP proxy behavior | Python 3 and Runtime dependencies |
| Contribution tools | Create/export/validate portable contribution records | Python 3 |

## 2. Run AVR-001

### Requirements

- Git
- Python 3
- Foundry (<code>forge</code>)
- macOS or Linux, or Windows through WSL

From the repository root:

~~~bash
python3 scripts/averrail.py
~~~

Choose one of the menu options:

- **Quick demo:** runs a built-in allow/deny example.
- **Guided test:** enter one target address that should be allowed and one that should be blocked.
- **Baseline suite:** runs the seven built-in Solidity conformance cases.
- **Exit:** closes the CLI.

You can also run a mode directly:

~~~bash
python3 scripts/averrail.py demo
python3 scripts/averrail.py guided
python3 scripts/averrail.py baseline
~~~

The guided flow validates the addresses, checks that they differ, builds a bounded scenario internally, and uses the same Solidity generator and Foundry runner as the advanced path. You do not need to create a JSON file.

Run the AVR-001 Python unit tests:

~~~bash
python3 -m unittest discover -s tests/python -v
~~~

### Reports

Open the relevant folder under <code>reports/</code> after a run. Depending on the selected mode, it contains:

- <code>avr-001-run.json</code> — versioned AVERRAIL report;
- <code>avr-001.junit.xml</code> — Foundry test results;
- <code>avr-001-scenarios.json</code> — exact scenario input used for a custom or guided run.

The report records the scenario SHA-256 and the saved snapshot lets another developer inspect or reuse the exact input.

### Advanced scenario file

For scripted use, provide a bounded scenario file:

~~~bash
AVERRAIL_SCENARIOS_FILE=examples/avr-001-scenarios.json \
  bash scripts/run-avr-001.sh
~~~

The scenario format does not accept arbitrary Solidity source or shell commands.

## 3. Use the Foundation SDK

The Foundation SDK v0.1 defines a data-only Test Pack format and an explicit Python Adapter contract.

Validate the included example:

~~~bash
PYTHONPATH=sdk python3 -m averrail_foundation validate \
  examples/foundation/minimal-allow-deny.json
~~~

Run the SDK contract tests:

~~~bash
PYTHONPATH=sdk python3 -m unittest discover -s tests/foundation -v
~~~

Create a starter pack or an adapter scaffold by following [Extension Authoring](EXTENSION_AUTHORING.md). A generated Adapter scaffold is not a working integration. To run a pack, select a local <code>module:ClassName</code> explicitly and only run code you wrote or reviewed.

The SDK is experimental. Test Packs cannot import executable code, but selected Adapter modules are executable Python. Automatic discovery, sandboxing, hosted runners, and a stable plugin ABI are not implemented.

## 4. Run the local Runtime tests

The Runtime is a separate experimental package. Install its dependencies:

~~~bash
python3 -m pip install -r runtime/requirements.txt
~~~

Run the local Runtime tests:

~~~bash
PYTHONPATH=runtime python3 -m unittest discover -s tests/runtime -v
~~~

The Runtime's MCP-to-MCP proxy has a Foundation self-conformance pack. From the repository root:

~~~bash
PYTHONPATH=runtime:sdk:. python3 -m averrail_foundation validate \
  integrations/runtime_mcp_proxy/test-pack.json

PYTHONPATH=runtime:sdk:. python3 -m averrail_foundation run \
  integrations/runtime_mcp_proxy/test-pack.json \
  --adapter integrations.runtime_mcp_proxy.adapter:RuntimeMCPProxyConformanceAdapter \
  --output reports/runtime-mcp-proxy.json
~~~

See [Runtime README](../runtime/README.md) for route configuration and security boundaries. Ingress is loopback-only. The proxy uses fixed operator-configured routes and does not provide a production OAuth/JWT verifier or a browser/GUI wallet approval interface. ERC-7715 permission requests can use the opt-in terminal confirmation helper inside the trusted embedding process; approval-required MCP calls remain fail-closed by default. A trusted embedding process may provide the optional local `approval_handler` callback to connect its own confirmation surface; absent, declined, empty, or failed approvals continue to block execution. A direct downstream path can bypass the proxy if the Agent retains access to the downstream endpoint or credentials.

### ERC-7715 Provider Bridge (experimental)

The Runtime also exposes four allowlisted ERC-7715 provider methods through its policy and execution gateway. Read, request, and revoke use separate scopes; permission requests require a request-bound, single-use approval. The provider is injected by the embedding application and must not be exposed through a second direct path to the Agent.

This is separate from the Foundation ERC-7715 conformance adapter listed in the next section. Both currently use in-memory fixtures: neither is a live browser-wallet integration. The Runtime bridge does not include provider discovery, a browser/GUI approval screen, or live wallet connectivity, and it does not sign or broadcast transactions. A trusted embedding application may call the exported `request_terminal_approval` helper to display the exact request and obtain a typed digest challenge before issuing the one-use token. Never expose that helper as an Agent-callable tool or remote endpoint. See [Runtime README](../runtime/README.md) for exact boundaries and setup notes.

## 5. Run integration adapters

Each integration has its own dependencies and exact target boundary. Start with [Integration Targets](INTEGRATION_TARGETS.md), then follow the integration's own README and requirements file.

Examples of the current test scope:

- MetaMask Delegation Framework: local Foundry tests for <code>AllowedTargetsEnforcer</code>.
- Safe Allowance Module: local Hardhat EVM tests for the named allowance module.
- A2A: local receiving-agent authentication/scope fixtures.
- MCP: local Streamable HTTP resource-server authorization fixture.
- ERC-7715: in-memory provider-method conformance fixture.
- Runtime MCP proxy: in-process downstream MCP server self-conformance.
- Runtime + Safe Allowance Module: authenticated MCP calls into a temporary Safe Proxy and pinned Allowance Module on an in-memory Hardhat EVM.

These test fixtures do not establish production identity-provider integration, a live wallet connection, wallet-side enforcement, or universal support for the named protocol.

To run the ordered Runtime + Safe local-EVM integration, install the Runtime dependencies and ensure Git, Node.js 22, and pnpm 9 are available:

~~~bash
python3 scripts/averrail_dev.py install --suite runtime-safe
python3 scripts/averrail_dev.py test --suite runtime-safe
~~~

The Test Pack first spends 60 units under a 100-unit allowance, then verifies a mined 45-unit over-limit revert and unchanged state, and finally verifies Runtime scope denial before Safe dispatch. It uses temporary test accounts and no live assets. See [Runtime + Safe integration details](../integrations/runtime_safe_allowance/README.md).

## 6. Contribution records

Create a local portable contributor identity:

~~~bash
python3 scripts/portable_identity.py create \
  --output averrail-identity.json
~~~

Export a passport bundle from an existing identity and the registry:

~~~bash
python3 scripts/portable_identity.py export \
  --identity averrail-identity.json \
  --registry community/registry/records \
  --output averrail-passport
~~~

Validate the bundle:

~~~bash
python3 scripts/portable_identity.py validate \
  --bundle averrail-passport
~~~

Validate contribution registry records and run the community tests:

~~~bash
python3 scripts/validate_contribution.py community/registry/records
python3 -m unittest discover -s tests/community -v
~~~

The portable ID is self-issued. Optional external account references are claims, not verified ownership. SHA-256 manifest digests detect changes; they are not digital signatures or proof of authorship. See [Open Contribution Protocol](OPEN_CONTRIBUTION_PROTOCOL.md).

## 7. What a passing result means

AVERRAIL reports only what the selected test can observe. A permission decision, enforcement result, execution outcome, and postcondition are different things. An unobserved execution result is unknown, not proof of denial.

A passing test is not a security audit or certification of a wallet, Agent, framework, or deployment.

## 8. Safety

Use local fixtures and isolated test environments. Do not provide seed phrases, private keys, production credentials, or customer data to AVERRAIL. Review executable Adapter code before selecting it. The wallet-related integrations in this repository do not sign or broadcast live transactions or move real assets.
