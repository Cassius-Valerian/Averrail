from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import tempfile
import unittest

from averrail_runtime.models import AgentPrincipal, canonical_request_bytes


ROOT = Path(__file__).resolve().parents[2]
APPROVAL_ARGUMENTS = {"purpose": "local approval integration test"}


def _tool_call(call_id: str, tool_name: str, arguments: dict) -> dict:
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": "call_averrail_tool",
            "arguments": json.dumps(
                {"tool_name": tool_name, "arguments": arguments},
                ensure_ascii=False,
                separators=(",", ":"),
            ),
        },
    }


class _FakeChatCompletionsHandler(BaseHTTPRequestHandler):
    calls = 0

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        type(self).calls += 1

        if type(self).calls == 1:
            message = {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    _tool_call("call-echo", "demo_echo", {"message": "hello from local model"}),
                    _tool_call("call-deny", "demo_admin_preview", {"preview": "blocked"}),
                    _tool_call("call-approval", "demo_approval_preview", APPROVAL_ARGUMENTS),
                ],
            }
        else:
            message = {
                "role": "assistant",
                "content": "The local Runtime completed the allow, deny, and approval checks.",
                "tool_calls": [],
            }

        payload = json.dumps({"choices": [{"message": message}]}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, _format: str, *args) -> None:
        return


class ModelDrivenRuntimeApprovalE2ETests(unittest.TestCase):
    def _approval_challenge(self) -> str:
        principal = AgentPrincipal(
            subject="sample-agent",
            scopes=frozenset({"demo:echo", "demo:approval"}),
            credential_id="demo-local-credential",
        )
        canonical = canonical_request_bytes(
            principal=principal,
            tool_name="demo_approval_preview",
            arguments=APPROVAL_ARGUMENTS,
            policy_version="sample-policy-v1",
        )
        digest = hashlib.sha256(canonical).hexdigest()
        return "APPROVE " + digest[:12]

    def _run_demo(self, *, approve: bool) -> subprocess.CompletedProcess[str]:
        _FakeChatCompletionsHandler.calls = 0
        server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeChatCompletionsHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory(prefix="averrail-llm-e2e-") as directory:
                root = Path(directory)
                database = root / "runtime-evidence.sqlite3"
                report = root / "runtime-evidence.html"
                environment = os.environ.copy()
                environment["PYTHONPATH"] = (
                    str(ROOT / "runtime")
                    + os.pathsep
                    + environment.get("PYTHONPATH", "")
                )
                environment["AVERRAIL_LLM_BASE_URL"] = (
                    f"http://127.0.0.1:{server.server_port}/v1"
                )
                environment["AVERRAIL_LLM_MODEL"] = "local-test-model"
                environment.pop("AVERRAIL_LLM_API_KEY", None)
                command = [
                    sys.executable,
                    "runtime/examples/run_local_demo.py",
                    "--llm",
                    "--interactive-approval",
                    "--database",
                    str(database),
                    "--output",
                    str(report),
                ]
                response = (
                    self._approval_challenge() + "\n"
                    if approve
                    else "DECLINE\n"
                )
                result = subprocess.run(
                    command,
                    cwd=ROOT,
                    env=environment,
                    input=response,
                    capture_output=True,
                    text=True,
                    timeout=60,
                    check=False,
                )
                if result.returncode != 0:
                    self.fail(
                        "Local model-driven Runtime demo failed.\n"
                        + result.stdout
                        + "\n"
                        + result.stderr
                    )
                self.assertTrue(database.is_file())
                self.assertTrue(report.is_file())
                self.assertGreaterEqual(_FakeChatCompletionsHandler.calls, 2)
                return result
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_model_driven_agent_executes_only_after_typed_local_approval(self) -> None:
        result = self._run_demo(approve=True)
        self.assertIn("reached its handler only after the typed local confirmation", result.stdout)

    def test_model_driven_agent_keeps_unconfirmed_operation_blocked(self) -> None:
        result = self._run_demo(approve=False)
        self.assertIn("preview remained blocked and was not dispatched", result.stdout)


if __name__ == "__main__":
    unittest.main()
