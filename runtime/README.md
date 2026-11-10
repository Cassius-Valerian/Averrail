# AVERRAIL Runtime v0.1

**Status: experimental local execution-gateway preview.**

Runtime v0.1 adds a local MCP Streamable HTTP ingress and a deterministic execution gateway. It is intentionally a separate package from the Foundation SDK.

## What it does

An Agent calls the MCP tool averrail_execute with a downstream tool name and JSON arguments. The Runtime authenticates a locally provisioned bearer credential using the official MCP SDK, maps the verified subject/scopes to a principal, applies a deny-by-default policy, and only then dispatches to an explicitly registered connector.

The gateway writes a decision event before dispatch and an execution outcome afterwards. SQLite evidence contains request digests and bounded metadata, not raw arguments or bearer credentials.

## Current boundary

- Loopback-only HTTP app.
- One MCP gateway tool: averrail_execute.
- Locally supplied credentials; no OAuth login or token issuance.
- Exact tool-name policies, principal allowlists, and required scopes.
- Optional request-bound, expiring, single-use approval.
- An explicit connector interface and an in-process function connector for controlled local targets and tests.
- No transparent downstream MCP tool discovery/proxy yet.
- No wallet signing, real assets, A2A trust network, hosted service, Hub, or commercial license system.

## Requirements

Python 3.11+ and the pinned MCP SDK used by the existing experimental MCP integration:

    python -m pip install -r runtime/requirements.txt

The package is exposed through PYTHONPATH while it remains experimental:

    PYTHONPATH=runtime python -m unittest discover -s tests/runtime -v

## Programmatic construction

Create a PolicyEngine with explicit ToolRule entries. Register only local connector handlers that the Runtime operator has reviewed. Create an ExecutionGateway with a SQLiteEvidenceStore, and pass local credential records to create_mcp_app.

LocalAgentCredential.token is supplied by the embedding process. The verifier stores only a SHA-256 lookup digest. Do not commit credentials, place them in Test Packs, or print them to logs.

ApprovalManager.issue_after_user_confirmation is a trusted local API: call it only after a real user confirmation has occurred. Runtime v0.1 does not provide a user-facing approval UI or remote approval authority.

## Security limits

The Runtime can only enforce operations that are routed through its gateway. An Agent or process that can call a downstream service directly can bypass the gateway. A production deployment must restrict the Agent's downstream credentials and network path so the gateway is the actual execution boundary.

A successful local conformance test is evidence about this specific Runtime build and configuration. It is not a security audit or proof that all connected systems are safe.
