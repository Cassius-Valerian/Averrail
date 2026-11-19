"""Start a harmless, loopback-only AVERRAIL MCP Runtime demo."""

from __future__ import annotations

import os
from pathlib import Path

import uvicorn

from averrail_runtime.approval import ApprovalManager
from averrail_runtime.config import load_policy_config
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway, FunctionConnector
from averrail_runtime.mcp_server import LocalAgentCredential, create_mcp_app
from averrail_runtime.terminal_approval import request_terminal_approval


def main() -> None:
    token = os.environ.get("AVERRAIL_DEMO_TOKEN")
    if not token or len(token) < 32:
        raise SystemExit("Set AVERRAIL_DEMO_TOKEN to a unique random local credential of at least 32 characters.")

    port = int(os.environ.get("AVERRAIL_DEMO_PORT", "8765"))
    if not 1 <= port <= 65535:
        raise SystemExit("AVERRAIL_DEMO_PORT must be between 1 and 65535.")

    database_path = os.environ.get("AVERRAIL_DEMO_DATABASE", "averrail-runtime-demo.sqlite3")
    evidence = SQLiteEvidenceStore(database_path)
    approvals = ApprovalManager()

    def echo(arguments):
        return {"received": dict(arguments)}

    def admin_preview(arguments):
        # This harmless handler must not be called by the sample principal.
        return {"preview": dict(arguments), "would_change_state": False}

    def approval_preview(arguments):
        # An in-memory result proves the approval gate without changing state.
        return {"approved_preview": dict(arguments), "would_change_state": False}

    policy_path = Path(__file__).with_name("averrail.demo.toml")
    policy = load_policy_config(policy_path)
    gateway = ExecutionGateway(
        policy=policy,
        connector=FunctionConnector(
            {
                "demo_echo": echo,
                "demo_admin_preview": admin_preview,
                "demo_approval_preview": approval_preview,
            }
        ),
        evidence=evidence,
        approvals=approvals,
    )

    approval_handler = None
    if os.environ.get("AVERRAIL_DEMO_INTERACTIVE_APPROVAL") == "1":
        def approval_handler(principal, tool_name, arguments, policy_version):
            return request_terminal_approval(
                manager=approvals,
                principal=principal,
                tool_name=tool_name,
                arguments=arguments,
                policy_version=policy_version,
            )

    resource_url = f"http://127.0.0.1:{port}/mcp"
    app = create_mcp_app(
        gateway=gateway,
        credentials=(
            LocalAgentCredential(
                token=token,
                principal_id="sample-agent",
                scopes=frozenset({"demo:echo", "demo:approval"}),
                credential_id="demo-local-credential",
            ),
        ),
        resource_url=resource_url,
        host="127.0.0.1",
        approval_handler=approval_handler,
    )
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
