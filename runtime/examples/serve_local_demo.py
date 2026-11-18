"""Run the harmless AVERRAIL Runtime sample used by sample_agent.py.

The Runtime exposes two in-process operations:
- demo_echo: permitted for the sample Agent.
- demo_admin_preview: registered but denied because the Agent lacks demo:admin.

Neither operation accesses a wallet, network service, or external asset.
"""
from __future__ import annotations

import os

import uvicorn

from averrail_runtime.approval import ApprovalManager
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway, FunctionConnector
from averrail_runtime.mcp_server import LocalAgentCredential, create_mcp_app
from averrail_runtime.models import ToolRule
from averrail_runtime.policy import PolicyEngine


def main() -> None:
    token = os.environ.get("AVERRAIL_DEMO_TOKEN")
    if not token:
        raise SystemExit("Set AVERRAIL_DEMO_TOKEN to a unique local test credential first.")

    evidence = SQLiteEvidenceStore("averrail-runtime-demo.sqlite3")

    def echo(arguments):
        # Harmless local operation: returns the supplied message without side effects.
        return {"received": dict(arguments)}

    def admin_preview(arguments):
        # Also harmless. Its registration lets the demo prove policy blocks
        # a tool before its handler is called.
        return {"preview": dict(arguments), "would_change_state": False}

    policy = PolicyEngine(
        version="demo-policy-v2",
        rules=(
            ToolRule(
                tool_name="demo_echo",
                required_scopes=frozenset({"demo:echo"}),
                allowed_principals=frozenset({"demo-agent"}),
            ),
            ToolRule(
                tool_name="demo_admin_preview",
                required_scopes=frozenset({"demo:admin"}),
                allowed_principals=frozenset({"demo-agent"}),
            ),
        ),
    )
    gateway = ExecutionGateway(
        policy=policy,
        connector=FunctionConnector(
            {
                "demo_echo": echo,
                "demo_admin_preview": admin_preview,
            }
        ),
        evidence=evidence,
        approvals=ApprovalManager(),
    )
    app = create_mcp_app(
        gateway=gateway,
        credentials=(
            LocalAgentCredential(
                token=token,
                principal_id="demo-agent",
                scopes=frozenset({"demo:echo"}),
                credential_id="demo-local-credential",
            ),
        ),
    )
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")


if __name__ == "__main__":
    main()
