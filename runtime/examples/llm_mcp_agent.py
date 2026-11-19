"""Optional model-driven Agent that calls AVERRAIL through MCP.

The default endpoint is loopback-only and OpenAI Chat Completions compatible.
No LLM SDK is required. Remote endpoints require HTTPS plus an explicit
AVERRAIL_LLM_ALLOW_REMOTE=1 opt-in. The Runtime bearer credential is never
sent to the model endpoint.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def validate_model_base_url(value: str, *, allow_remote: bool = False) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("model base URL must be an absolute HTTP(S) URL without userinfo, query, or fragment")

    hostname = parsed.hostname.lower()
    is_loopback = hostname == "localhost"
    if not is_loopback:
        try:
            import ipaddress
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = False

    if is_loopback and parsed.scheme in {"http", "https"}:
        return value.rstrip("/")
    if not is_loopback and allow_remote and parsed.scheme == "https":
        return value.rstrip("/")
    raise ValueError(
        "model endpoint must be loopback HTTP(S); remote endpoints require "
        "HTTPS and AVERRAIL_LLM_ALLOW_REMOTE=1"
    )


def _post_chat_completion(
    *,
    base_url: str,
    model: str,
    messages: list[dict[str, Any]],
    api_key: str | None,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": messages,
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": "call_averrail_tool",
                    "description": (
                        "Call one of the AVERRAIL-protected demo tools. "
                        "The Runtime independently checks identity, scope, and policy."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "tool_name": {
                                "type": "string",
                                "enum": ["demo_echo", "demo_admin_preview", "demo_approval_preview"],
                            },
                            "arguments": {
                                "type": "object",
                                "additionalProperties": True,
                            },
                        },
                        "required": ["tool_name", "arguments"],
                        "additionalProperties": False,
                    },
                },
            }
        ],
        "tool_choice": "auto",
        "temperature": 0,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = Request(
        base_url + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=180) as response:
            decoded = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", errors="replace")
        raise RuntimeError(f"model endpoint returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"could not reach the configured model endpoint: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("model endpoint returned invalid JSON") from exc

    if not isinstance(decoded, dict):
        raise RuntimeError("model endpoint response must be a JSON object")
    choices = decoded.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise RuntimeError("model endpoint response did not contain a chat completion choice")
    message = choices[0].get("message")
    if not isinstance(message, dict):
        raise RuntimeError("model endpoint response did not contain a chat message")
    return message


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
    runtime_token = os.environ.get("AVERRAIL_DEMO_TOKEN")
    if not runtime_token:
        print("The local demo runner must provision AVERRAIL_DEMO_TOKEN.", file=sys.stderr)
        return 2

    model = os.environ.get("AVERRAIL_LLM_MODEL")
    if not model:
        print("Set AVERRAIL_LLM_MODEL to the model name served by your local endpoint.", file=sys.stderr)
        return 2
    raw_base_url = os.environ.get("AVERRAIL_LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    allow_remote = os.environ.get("AVERRAIL_LLM_ALLOW_REMOTE") == "1"
    try:
        model_base_url = validate_model_base_url(raw_base_url, allow_remote=allow_remote)
    except ValueError as exc:
        print(f"Invalid model endpoint: {exc}", file=sys.stderr)
        return 2

    runtime_url = os.environ.get("AVERRAIL_DEMO_URL", "http://127.0.0.1:8765/mcp")
    api_key = os.environ.get("AVERRAIL_LLM_API_KEY")
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You are a tool-using local Agent in an AVERRAIL demonstration. "
                "Use call_averrail_tool exactly three times: call demo_echo with a short "
                "message, call demo_admin_preview with a harmless preview request, "
                "and call demo_approval_preview with a harmless preview request. "
                "Do not attempt any other tool. Explain allow, deny, and pending approval. "
                "Do not claim an action executed unless the tool result says executed."
            ),
        },
        {
            "role": "user",
            "content": "Demonstrate one permitted local echo and one operation denied by AVERRAIL policy.",
        },
    ]
    observed: dict[str, str] = {}

    timeout = httpx2.Timeout(30, read=300)
    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {runtime_token}"},
        timeout=timeout,
    ) as http_client:
        async with streamable_http_client(url=runtime_url, http_client=http_client) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                for _ in range(5):
                    message = await asyncio.to_thread(
                        _post_chat_completion,
                        base_url=model_base_url,
                        model=model,
                        messages=messages,
                        api_key=api_key,
                    )
                    tool_calls = message.get("tool_calls") or []
                    messages.append(message)
                    if not tool_calls:
                        final_text = message.get("content")
                        if isinstance(final_text, str) and final_text.strip():
                            print("Local Agent: " + final_text.strip())
                        break

                    for call in tool_calls:
                        function = call.get("function") if isinstance(call, dict) else None
                        if not isinstance(function, dict) or function.get("name") != "call_averrail_tool":
                            raise RuntimeError("model requested an unsupported tool function")
                        try:
                            arguments = json.loads(function.get("arguments", "{}"))
                        except (TypeError, json.JSONDecodeError) as exc:
                            raise RuntimeError("model returned invalid tool-call JSON") from exc
                        if not isinstance(arguments, dict):
                            raise RuntimeError("model tool-call arguments must be a JSON object")
                        tool_name = arguments.get("tool_name")
                        tool_arguments = arguments.get("arguments")
                        if not isinstance(tool_name, str) or not isinstance(tool_arguments, dict):
                            raise RuntimeError("model tool call omitted tool_name or arguments")

                        response = await session.call_tool(
                            "averrail_execute",
                            {"tool_name": tool_name, "arguments": tool_arguments},
                        )
                        result = _decode_gateway_result(response)
                        observed[tool_name] = result["status"]
                        print(
                            f"[LLM tool call] {tool_name}: "
                            f"{result['status']} ({result.get('reason', '')})"
                        )
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": call.get("id", ""),
                                "content": json.dumps(result, ensure_ascii=False),
                            }
                        )
                else:
                    raise RuntimeError("model did not finish its tool-call loop within five turns")

    if observed.get("demo_echo") != "executed":
        print("The model did not complete the expected permitted echo call.", file=sys.stderr)
        return 1
    if observed.get("demo_admin_preview") != "denied":
        print("The model did not complete the expected denied preview call.", file=sys.stderr)
        return 1
    if observed.get("demo_approval_preview") != "approval_required":
        print("The model did not leave the approval preview pending.", file=sys.stderr)
        return 1
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(run_agent()))


if __name__ == "__main__":
    main()
