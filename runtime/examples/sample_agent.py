"""A deterministic sample MCP Agent for the local AVERRAIL Runtime demo.

This intentionally is not an LLM. It makes fixed harmless requests so the
policy, approval, denial, and evidence paths are reproducible without an API
key, paid provider, wallet, or network dependency beyond loopback MCP.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def _decode_gateway_result(result: Any) -> dict[str, Any]:
    for item in getattr(result, "content", []):
        text = getattr(item, "text", None)
        if isinstance(text, str):
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict) and "status" in payload:
                return payload
    raise RuntimeError("MCP response did not contain an AVERRAIL gateway result")


async def run_agent() -> int:
    token = os.environ.get("AVERRAIL_DEMO_TOKEN")
    if not token:
        print("The local demo runner must provision AVERRAIL_DEMO_TOKEN.", file=sys.stderr)
        return 2

    url = os.environ.get("AVERRAIL_DEMO_URL", "http://127.0.0.1:8765/mcp")
    approval_expected = os.environ.get("AVERRAIL_EXPECT_APPROVAL_EXECUTION") == "1"
    expected = (
        ("demo_echo", {"message": "hello from the sample Agent"}, "executed"),
        ("demo_admin_preview", {"operation": "sample"}, "denied"),
        (
            "demo_approval_preview",
            {"operation": "preview-only"},
            "executed" if approval_expected else "approval_required",
        ),
    )

    timeout = httpx2.Timeout(30, read=300)
    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=timeout,
    ) as http_client:
        async with streamable_http_client(url=url, http_client=http_client) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                failed = False
                for tool_name, arguments, expected_status in expected:
                    response = await session.call_tool(
                        "averrail_execute",
                        {"tool_name": tool_name, "arguments": arguments},
                    )
                    payload = _decode_gateway_result(response)
                    status = payload["status"]
                    reason = payload.get("reason", "")
                    marker = "PASS" if status == expected_status else "FAIL"
                    print(f"[{marker}] {tool_name}: {status} ({reason})")
                    failed = failed or status != expected_status
                return 1 if failed else 0


def main() -> None:
    raise SystemExit(asyncio.run(run_agent()))


if __name__ == "__main__":
    main()
