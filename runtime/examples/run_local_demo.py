"""Launch the complete local AVERRAIL Runtime demo with one command.

The orchestrator creates a one-run local credential, starts the loopback MCP
server, runs the deterministic Sample Agent, verifies SQLite evidence, and
renders the offline HTML viewer. No wallet, remote endpoint, LLM provider,
paid API, real credential, or on-chain asset is used.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PORT = 8765


def _wait_for_server(process: subprocess.Popen, port: int, timeout: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urlopen(f"http://127.0.0.1:{port}/", timeout=0.25) as response:
                if 200 <= response.status < 500:
                    return True
        except HTTPError as response:
            # The MCP app intentionally has no root page; its 404 still proves
            # that Uvicorn has completed startup and the ASGI app is responding.
            if response.code == 404:
                return True
        except (URLError, OSError):
            pass
        time.sleep(0.1)
    return False


def _verify_evidence(database: Path, interactive_approval: bool) -> bool:
    with sqlite3.connect(database) as connection:
        rows = connection.execute(
            """
            SELECT event_type, tool_name, decision, execution_status, reason
            FROM runtime_events
            ORDER BY sequence
            """
        ).fetchall()

    def has(tool: str, event: str, decision: str, status: str) -> bool:
        return any(
            row[0] == event and row[1] == tool and row[2] == decision and row[3] == status
            for row in rows
        )

    required = [
        ("demo_echo", "execution_finished", "allow", "executed"),
        ("demo_admin_preview", "decision", "deny", "not_started"),
    ]
    missing = [item for item in required if not has(*item)]
    if missing:
        raise RuntimeError(f"Runtime evidence did not contain required observations: {missing}")

    approved = has("demo_approval_preview", "execution_finished", "allow", "executed")
    # The initial approval_required event is retained even when a later retry
    # succeeds. Determine the final outcome from execution, not from the
    # existence of that initial pending event.
    pending_event = has("demo_approval_preview", "approval_required", "approval_required", "not_started")
    if interactive_approval:
        if not approved and not pending_event:
            raise RuntimeError("Interactive approval evidence shows neither execution nor a blocked request")
    elif not pending_event or approved:
        raise RuntimeError("Non-interactive demo must leave the approval preview blocked")

    # A denied operation must never reach connector dispatch. The approval
    # preview may dispatch only after the trusted local challenge is confirmed.
    if any(row[1] == "demo_admin_preview" and row[0] == "execution_started" for row in rows):
        raise RuntimeError("The denied admin preview unexpectedly reached connector dispatch")
    approval_started = any(
        row[1] == "demo_approval_preview" and row[0] == "execution_started"
        for row in rows
    )
    if approval_started != approved:
        raise RuntimeError("Approval execution evidence does not match the recorded approval outcome")
    return approved


def _find_available_port() -> int:
    # Reserve an OS-selected ephemeral port briefly, then let Uvicorn bind it.
    # This avoids sending the demo credential to a commonly occupied fixed port.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        candidate.bind(("127.0.0.1", 0))
        return int(candidate.getsockname()[1])


def _run(args: argparse.Namespace) -> int:
    port = args.port or _find_available_port()
    if not 1 <= port <= 65535:
        print("ERROR: --port must be 0 (automatic) or between 1 and 65535.", file=sys.stderr)
        return 2

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    demo_dir = ROOT / "reports" / "runtime-demo"
    database = (args.database or demo_dir / f"runtime-{stamp}.sqlite3").expanduser()
    output = (args.output or demo_dir / f"runtime-{stamp}.html").expanduser()
    database = database.resolve()
    output = output.resolve()

    if database.exists():
        print(f"ERROR: refusing to reuse an existing evidence database: {database}", file=sys.stderr)
        return 2
    if output.exists():
        print(f"ERROR: refusing to overwrite an existing evidence report: {output}", file=sys.stderr)
        return 2

    database.parent.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)

    token = secrets.token_urlsafe(48)
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "runtime") + os.pathsep + environment.get("PYTHONPATH", "")
    environment["AVERRAIL_DEMO_TOKEN"] = token
    environment["AVERRAIL_DEMO_PORT"] = str(port)
    environment["AVERRAIL_DEMO_URL"] = f"http://127.0.0.1:{port}/mcp"
    environment["AVERRAIL_DEMO_DATABASE"] = str(database)
    environment["AVERRAIL_EXPECT_APPROVAL_EXECUTION"] = "1" if args.interactive_approval else "0"
    if args.interactive_approval:
        environment["AVERRAIL_DEMO_INTERACTIVE_APPROVAL"] = "1"
    else:
        environment.pop("AVERRAIL_DEMO_INTERACTIVE_APPROVAL", None)

    if args.model and not args.llm:
        print("ERROR: --model is only valid together with --llm.", file=sys.stderr)
        return 2
    if args.llm:
        if args.model:
            environment["AVERRAIL_LLM_MODEL"] = args.model
        if not environment.get("AVERRAIL_LLM_MODEL"):
            print("ERROR: --llm requires --model or AVERRAIL_LLM_MODEL.", file=sys.stderr)
            return 2
        agent_script = "runtime/examples/llm_mcp_agent.py"
    else:
        agent_script = "runtime/examples/sample_agent.py"

    server_command = [sys.executable, str(ROOT / "runtime/examples/serve_local_demo.py")]
    agent_command = [sys.executable, str(ROOT / agent_script)]
    server: subprocess.Popen | None = None
    success = False
    try:
        server = subprocess.Popen(server_command, cwd=ROOT, env=environment)
        if not _wait_for_server(server, port):
            raise RuntimeError("The local MCP Runtime did not become ready on 127.0.0.1.")
        print("\nAVERRAIL local Runtime is ready at " + environment["AVERRAIL_DEMO_URL"])
        print("The Agent credential is ephemeral and is not printed or written to evidence.")
        if args.interactive_approval:
            print("\nAn approval prompt will appear for demo_approval_preview.")
            print("Review the request and type the exact challenge to approve the harmless in-memory preview.")
        result = subprocess.run(agent_command, cwd=ROOT, env=environment, check=False)
        if result.returncode != 0:
            return result.returncode

        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)
        server = None

        approval_granted = _verify_evidence(database, args.interactive_approval)
        viewer_command = [
            sys.executable,
            str(ROOT / "runtime/examples/render_evidence_viewer.py"),
            "--database", str(database),
            "--output", str(output),
        ]
        viewer_result = subprocess.run(viewer_command, cwd=ROOT, env=environment, check=False)
        if viewer_result.returncode != 0:
            return viewer_result.returncode

        print("\nVerified evidence:")
        print(f"  SQLite: {database}")
        print(f"  HTML:   {output}")
        if args.interactive_approval and approval_granted:
            print("The denied call was blocked; the approval preview reached its handler only after the typed local confirmation.")
        elif args.interactive_approval:
            print("The approval challenge was not completed; the preview remained blocked and was not dispatched.")
        else:
            print("Denied and approval-pending calls were verified not to reach connector dispatch.")
        if args.llm:
            print("The Agent used the configured OpenAI-compatible model endpoint.")
        else:
            print("This run used the deterministic MCP client, not an LLM Agent.")
        print("No wallet or real asset is involved.")
        success = True
        return 0
    except (OSError, RuntimeError, sqlite3.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if server is not None and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
        if not success:
            print(f"Partial local evidence, if any, remains at: {database}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the complete local AVERRAIL Agent → MCP → Runtime → policy → evidence demo."
    )
    parser.add_argument("--port", type=int, default=0, help="loopback port (default: choose an available port)")
    parser.add_argument("--database", type=Path, help="new SQLite evidence path; existing files are never overwritten")
    parser.add_argument("--output", type=Path, help="new offline HTML evidence path; existing files are never overwritten")
    parser.add_argument("--llm", action="store_true", help="use an optional OpenAI-compatible model endpoint instead of the deterministic Sample Agent")
    parser.add_argument("--model", help="model name served by AVERRAIL_LLM_BASE_URL")
    parser.add_argument(
        "--interactive-approval",
        action="store_true",
        help="show the trusted local approval challenge and require a typed confirmation",
    )
    return parser


def main() -> int:
    return _run(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
