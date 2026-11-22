# AVERRAIL — First Run

Get a permission test running, inspect the evidence, then explore the components that fit your Agent stack.

AVERRAIL brings together a conformance-testing toolkit and a local execution Runtime. Start with the test runner: it gives you a concrete permission boundary, a repeatable allow/deny scenario, and a report you can inspect.

## 1. Get the project

Requirements for the guided AVR-001 test:

- Python 3
- Git
- Foundry (`forge`)

Clone the repository and enter its directory:

```bash
git clone https://github.com/Cassius-Valerian/Averrail.git
cd Averrail
```

Check your local setup:

```bash
python3 scripts/averrail_dev.py doctor
```

The diagnostic lists the available tools and optional Python packages, and points to the prerequisites used by each test suite.

## 2. Run your first permission test

Start the interactive entry point:

```bash
python3 scripts/averrail.py
```

Choose one of the three paths:

| Option | What happens |
|---|---|
| **Quick demo** | Runs a ready-made allow/deny scenario against the pinned MetaMask Delegation Framework enforcer |
| **Guided test** | Enter one target to allow and one to block; AVERRAIL validates the inputs and builds the scenario for you |
| **Baseline suite** | Runs the seven built-in AVR-001 Solidity conformance cases |

No hand-written JSON is needed for the demo or guided path.

You can also launch a path directly:

```bash
python3 scripts/averrail.py demo
python3 scripts/averrail.py guided
python3 scripts/averrail.py baseline
```

The AVR-001 runner uses a temporary local Foundry environment and the pinned upstream enforcer implementation. It does not connect to a wallet or use a private key, live funds, or a mainnet transaction.

## 3. Inspect the result

After a run, open the corresponding directory under `reports/`. The report bundle can include:

- `avr-001-run.json` — the versioned run summary and test outcomes;
- `avr-001.junit.xml` — machine-readable test results;
- `avr-001-scenarios.json` — the exact scenario input used for the run.

AVERRAIL records the scenario snapshot and its SHA-256 digest so the input behind a result can be inspected and reproduced.

For a broader local check, run:

```bash
python3 scripts/averrail_dev.py validate
python3 scripts/averrail_dev.py test
```

The default `core` suite covers the Python CLI and report tests, Foundation SDK contracts, contribution-protocol checks, ERC-7715 provider-fixture tests, and validation of bundled Test Packs. Developer test reports are written under `reports/dev/`.

## 4. Explore the test coverage

AVERRAIL includes test packs for named permission boundaries across several Agent and wallet-related integrations.

| Area | Test coverage |
|---|---|
| **MetaMask Delegation Framework** | Local tests for `AllowedTargetsEnforcer` at upstream ref `v1.3.0`, including allow and deny behavior |
| **Safe Allowance Module** | Three local Hardhat EVM cases for the named `AllowanceModule` implementation |
| **A2A** | Five local cases covering Agent Card discovery, authentication responses, scope checks, and an authorized in-memory action |
| **MCP Streamable HTTP** | Five local cases covering protected-resource metadata, bearer authentication, scope checks, and protected-tool dispatch |
| **ERC-7715 provider** | Provider-method and response-shape conformance against an in-memory provider fixture |
| **Runtime MCP proxy** | Five self-conformance cases for mapped-tool dispatch, principal/scope checks, and blocked calls |
| **Runtime ERC-7715 bridge** | Nine self-conformance cases for read/request/revoke scopes, approval binding, replay denial, and provider dispatch |
| **Runtime + Safe Allowance Module** | Three ordered end-to-end cases connecting MCP Runtime policy to a temporary Safe Proxy and pinned Allowance Module on an in-memory Hardhat EVM |

These suites are defined in the repository's CI workflows and integration Test Packs. The CI badge on the [README](../README.md) reports the main AVR-001 workflow; open [Integration Targets](INTEGRATION_TARGETS.md) for exact versions, cases, and evidence boundaries.

## 5. Run a specific component

The unified developer CLI lets you choose an area:

```bash
python3 scripts/averrail_dev.py test --suite runtime
python3 scripts/averrail_dev.py test --suite a2a
python3 scripts/averrail_dev.py test --suite mcp
python3 scripts/averrail_dev.py test --suite metamask
python3 scripts/averrail_dev.py test --suite safe
python3 scripts/averrail_dev.py test --suite runtime-safe
python3 scripts/averrail_dev.py test --suite all
```

Run `doctor` first if you are unsure which prerequisites are available. Some suites use additional Python packages or external developer toolchains. The diagnostic and test commands report missing requirements rather than silently treating a skipped suite as a pass.

The `runtime-safe` suite requires Git, Node.js 22, and pnpm 9 in addition to the Runtime Python dependencies. It clones the pinned Safe test workspace into a temporary directory and uses only an in-memory local Hardhat EVM; it does not connect to an external RPC or wallet.

## 6. Try the local Runtime

The Runtime is a separate experimental component for mediated Agent-to-tool calls. It includes a local MCP-to-MCP proxy, deterministic policy checks, single-use approval primitives, and local evidence storage.

Install the optional local dependencies and run the complete walkthrough:

```bash
python -m pip install -r runtime/requirements.txt
python scripts/averrail_dev.py demo
```

This one-command demo creates an ephemeral local credential, starts the Runtime on an available loopback port, runs the deterministic Sample Agent over MCP, verifies the policy/evidence sequence, shuts down the server, and creates a standalone HTML evidence viewer. It does not need an LLM API key, a wallet, a private key, or a paid service.

Expected results include:
- an authorized `demo_echo` call executed;
- a `demo_admin_preview` call denied for insufficient scope and not dispatched;
- a `demo_approval_preview` call held at `approval_required` and not dispatched.

To test the explicit trusted local approval prompt:

```bash
python scripts/averrail_dev.py demo --interactive-approval
```

Review the full request displayed by the trusted local process and type the exact challenge to approve the harmless in-memory preview. No token is issued if confirmation is absent or incorrect.

The Sample Agent is deterministic, not an LLM Agent. The demo proves a local MCP integration path and must not be described as a production autonomous-agent deployment. The Runtime itself remains experimental and loopback-only; read the [Runtime guide](../runtime/README.md) before adapting it.

The command prints the generated SQLite database and HTML viewer paths. Open the HTML file locally; it is self-contained and makes no network requests. The SQLite store records lifecycle metadata, request hashes, and correlation IDs, not raw tool arguments or bearer tokens.

### Optional: use a local model as the Agent

For a model-driven tool-call example, configure an already-running OpenAI-compatible local model endpoint and run:

~~~bash
export AVERRAIL_LLM_BASE_URL=http://127.0.0.1:11434/v1
export AVERRAIL_LLM_MODEL=your-local-model-name
python scripts/averrail_dev.py demo --llm
~~~

Add `--interactive-approval` to combine the model-driven client with the trusted local approval challenge. A completed challenge allows the harmless preview; an absent or incorrect response keeps it blocked. The optional client restricts model tool calls to the demo allowlist and rejects redirects from the configured model endpoint. This is a protocol demonstration, not a production Agent framework.

This is optional; no paid API or model account is required by the default walkthrough. The endpoint is loopback-only unless you explicitly enable a remote HTTPS provider with AVERRAIL_LLM_ALLOW_REMOTE=1. Remote providers receive prompt and tool-call content and may charge fees. The Runtime credential is never sent to the model server.

## 7. Keep results in context

AVERRAIL separates four observations:

- **Decision** — what the policy or target decided;
- **Enforcement** — whether the component controlling the action allowed or blocked it;
- **Execution** — whether the protected operation ran, failed, or remains unknown;
- **Postcondition** — whether the resulting state was checked.

A passing result is evidence for the named implementation, version, configuration, and observed test cases. It is not a certification of an entire wallet, Agent, protocol, or deployment.

Use local fixtures and isolated test environments. Never add seed phrases, private keys, production tokens, or customer data to Test Packs, Adapters, or reports.

## More documentation

- [README](../README.md)
- [Integration targets and test boundaries](INTEGRATION_TARGETS.md)
- [Product architecture](PLATFORM_ARCHITECTURE.md)
- [Extension authoring](EXTENSION_AUTHORING.md)
- [Runtime guide](../runtime/README.md)
- [Security Policy](../SECURITY.md)
