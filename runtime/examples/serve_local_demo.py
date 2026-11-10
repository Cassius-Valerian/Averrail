"""Run a harmless local AVERRAIL Runtime example.

This example registers only an echo-like in-process handler. It is not a wallet
connector or an example of production credentials/identity provisioning.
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
        # Harmless local test action: it does not contact an external service.
        return {"received": dict(arguments)}

    policy = PolicyEngine(
        version="demo-policy-v1",
        rules=(
            ToolRule(
                tool_name="demo_echo",
                required_scopes=frozenset({"demo:echo"}),
                allowed_principals=frozenset({"demo-agent"}),
            ),
        ),
    )
    gateway = ExecutionGateway(
        policy=policy,
        connector=FunctionConnector({"demo_echo": echo}),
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
