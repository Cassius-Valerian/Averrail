# Local Runtime demo

Run the complete Agent → MCP → Runtime → deterministic policy → evidence path with one command. The demo uses a deterministic MCP client, not an LLM, so it needs no API key, provider account, wallet, private key, remote service, or paid API.

## 1. Install the local dependencies

From the repository root:

```bash
python -m pip install -r runtime/requirements.txt
```

## 2. Run the full demo

```bash
python scripts/averrail_dev.py demo
```

The launcher chooses an available loopback port, generates a one-run random bearer credential without printing it, starts the Runtime, runs the Sample Agent, stops the server, verifies the SQLite event sequence, and writes a standalone HTML evidence viewer. Existing evidence files are never overwritten; every default run gets a timestamped output.

Expected Agent observations:

```text
[PASS] demo_echo: executed (policy_allowed)
[PASS] demo_admin_preview: denied (required_scope_missing)
[PASS] demo_approval_preview: approval_required (user_approval_required)
```

The three tools demonstrate distinct policy outcomes:

- `demo_echo` is allowed for the sample principal and reaches its harmless local handler.
- `demo_admin_preview` is denied because the authenticated principal lacks `demo:admin`; its handler is not invoked.
- `demo_approval_preview` remains blocked pending explicit approval. It is not dispatched by the default non-interactive run.

The policy is loaded from [averrail.demo.toml](averrail.demo.toml), not hard-coded in the server. Unknown TOML keys, invalid types, duplicate tools, empty allowlists, and malformed scope arrays cause startup to fail rather than being silently ignored.

## 3. Exercise explicit approval

To run the same demo with an approval prompt in the trusted local Runtime process:

```bash
python scripts/averrail_dev.py demo --interactive-approval
```

The Runtime displays the full request, authenticated principal, scopes, policy version, and request digest. Read the details and type the exact `APPROVE <digest-prefix>` challenge shown by the local process. A mismatch or end-of-input issues no token; the operation remains blocked. Approval is bound to the canonical request and can be consumed only once.

The approved handler is still a harmless in-memory preview with no state-changing effect. The challenge is an accidental-action barrier, not identity proof or a production approval UI.

## 4. Inspect the generated evidence

The command prints the exact SQLite and HTML paths. The SQLite store records lifecycle metadata, request hashes, policy version, and execution correlation IDs, but not raw tool arguments or bearer tokens. The runner verifies that denied and pending calls never produced an `execution_started` event before it renders the offline HTML viewer.

Open the generated `.html` file locally. It supports search, decision filters, execution filters, and expandable evidence envelopes. It makes no network requests and uses no external assets.

You can also run the server and Agent separately for development:

```bash
export AVERRAIL_DEMO_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
PYTHONPATH=runtime python runtime/examples/serve_local_demo.py
```

In a second terminal, pass the same one-off token as `AVERRAIL_DEMO_TOKEN` and run:

```bash
PYTHONPATH=runtime python runtime/examples/sample_agent.py
```

The one-command runner is preferred because it automates ephemeral token handling and checks the resulting evidence.

## 5. Optional model-driven Agent

A second example can let a local OpenAI-compatible model decide which tools to call, then route those tool calls through the same AVERRAIL MCP Runtime:

~~~bash
export AVERRAIL_LLM_BASE_URL=http://127.0.0.1:11434/v1
export AVERRAIL_LLM_MODEL=your-local-model-name
python scripts/averrail_dev.py demo --llm
~~~

The endpoint and model name above are examples; configure them to match a local inference server you already operate. The Agent requests three harmless calls: echo, an admin preview that should be denied, and a preview that should remain pending approval. It checks the actual Runtime responses.

No paid provider is bundled or required. The default endpoint must be loopback. A remote model endpoint is rejected unless you explicitly set AVERRAIL_LLM_ALLOW_REMOTE=1 and use HTTPS. For a remote endpoint, prompts and tool-call content leave the device and the provider may charge you; check its privacy and pricing terms before opting in. The AVERRAIL Runtime bearer token is sent only to the local Runtime, never to the model endpoint.

This optional example uses the OpenAI Chat Completions-compatible request/response shape and does not install an OpenAI SDK. It is a model-driven tool-calling demonstration, not a supported production Agent framework. Model-produced tool calls are restricted to the three harmless demo operations, validated as bounded JSON, and never treated as policy decisions by AVERRAIL.

To combine a model-driven Agent with a real local confirmation step, run:

~~~bash
python scripts/averrail_dev.py demo --llm --interactive-approval
~~~

The same trusted local Runtime approval prompt appears for the approval preview. If the challenge is declined or not completed, the request stays blocked; if confirmed, the exact request is retried with a short-lived, single-use approval token. The generated evidence viewer records the initial approval-required event and the final execution outcome.

## Safety and scope

This is a local integration demonstration, not a wallet connector, production identity system, or live LLM Agent. It binds only to `127.0.0.1`, uses a random ephemeral demo credential, and makes only harmless in-memory calls. It does not use real wallets, private keys, seed phrases, live funds, external RPC, mainnet, or a paid LLM provider.

The local Runtime is experimental. An Agent that has a separate direct path to a protected downstream service can bypass a proxy-only policy layer. Do not expose this demo listener to a network or reuse its credential.
