# Local Runtime demo

This example is a complete, harmless MCP round trip through the AVERRAIL Runtime.

It starts a loopback-only MCP server with two registered in-process operations:

- `demo_echo` requires `demo:echo`. The sample Agent has this scope, so the Runtime permits the call.
- `demo_admin_preview` requires `demo:admin`. The same Agent does not have this scope, so the Runtime denies the call before invoking the handler.

The sample Agent is a deterministic MCP client, not an LLM. No wallet, private key, live funds, external RPC, or production credential is involved.

## 1. Install the local dependencies

From the repository root:

```bash
python -m pip install -r runtime/requirements.txt
```

## 2. Start the Runtime

In terminal 1, generate a one-off local credential and start the server:

```bash
export AVERRAIL_DEMO_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
printf 'Copy this one-off token to terminal 2: %s\n' "$AVERRAIL_DEMO_TOKEN"
PYTHONPATH=runtime python runtime/examples/serve_local_demo.py
```

Keep the server running. It binds to `127.0.0.1:8765` only.

## 3. Run the sample Agent

In terminal 2, paste the one-off token printed by terminal 1:

```bash
export AVERRAIL_DEMO_TOKEN='paste-the-one-off-token-here'
PYTHONPATH=runtime python runtime/examples/sample_agent.py
```

Expected result:

```text
[PASS] demo_echo: executed (policy_allowed)
[PASS] demo_admin_preview: denied (required_scope_missing)
```

The agent calls the MCP tool `averrail_execute` twice. AVERRAIL authenticates the local bearer credential, derives the principal and scopes from that credential, evaluates each tool call against the deterministic policy, and dispatches only the permitted operation.

## 4. Inspect the local audit events

The Runtime writes event metadata to `averrail-runtime-demo.sqlite3` in the server's working directory. It records decision and execution lifecycle events, request hashes, policy version, and correlation IDs. It does not persist raw tool arguments or bearer tokens.

The denied call should have a `decision` event with reason `required_scope_missing` and execution status `not_started`. It must not create an `execution_started` event.

To create a searchable, self-contained HTML report from the SQLite evidence:

```bash
PYTHONPATH=runtime python runtime/examples/render_evidence_viewer.py \
  --database averrail-runtime-demo.sqlite3 \
  --output reports/runtime-evidence.html
```

Open `reports/runtime-evidence.html` locally in a browser. The viewer supports text search, decision and execution filters, and expandable evidence-envelope details. It uses no external assets or network calls.

## Safety and scope

This is a local integration demonstration, not a wallet connector or production identity system. Do not reuse the token in another environment, expose the listener to a network, or connect real wallets/assets. The example does not implement OAuth login or a browser approval UI.
