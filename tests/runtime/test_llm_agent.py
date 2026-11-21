from __future__ import annotations

import json
import unittest

from runtime.examples.llm_mcp_agent import (
    _RejectModelRedirects,
    _parse_model_tool_call,
    expected_approval_status,
    validate_model_base_url,
)


class ModelEndpointValidationTests(unittest.TestCase):
    def test_loopback_http_and_https_endpoints_are_allowed(self) -> None:
        self.assertEqual(
            validate_model_base_url("http://127.0.0.1:11434/v1"),
            "http://127.0.0.1:11434/v1",
        )
        self.assertEqual(
            validate_model_base_url("http://localhost:11434/v1/"),
            "http://localhost:11434/v1",
        )
        self.assertEqual(
            validate_model_base_url("https://[::1]:11434/v1"),
            "https://[::1]:11434/v1",
        )

    def test_remote_endpoint_is_blocked_without_explicit_opt_in(self) -> None:
        with self.assertRaisesRegex(ValueError, "remote endpoints require"):
            validate_model_base_url("https://model.example.com/v1")

    def test_remote_endpoint_requires_https_even_with_opt_in(self) -> None:
        with self.assertRaisesRegex(ValueError, "remote endpoints require"):
            validate_model_base_url("http://model.example.com/v1", allow_remote=True)

    def test_remote_https_requires_explicit_opt_in(self) -> None:
        value = "https://model.example.com/v1"
        self.assertEqual(validate_model_base_url(value, allow_remote=True), value)

    def test_model_tool_calls_are_restricted_to_the_local_demo_allowlist(self) -> None:
        call = {
            "id": "call-1",
            "function": {
                "name": "call_averrail_tool",
                "arguments": '{"tool_name":"demo_echo","arguments":{"message":"hello"}}',
            },
        }
        self.assertEqual(
            _parse_model_tool_call(call),
            ("call-1", "demo_echo", {"message": "hello"}),
        )
        call["function"]["arguments"] = '{"tool_name":"wallet_send","arguments":{}}'
        with self.assertRaisesRegex(RuntimeError, "outside the local demo allowlist"):
            _parse_model_tool_call(call)

    def test_model_tool_calls_reject_malformed_or_oversized_arguments(self) -> None:
        malformed = {
            "id": "call-2",
            "function": {"name": "call_averrail_tool", "arguments": "not-json"},
        }
        with self.assertRaisesRegex(RuntimeError, "invalid tool-call JSON"):
            _parse_model_tool_call(malformed)

        oversized = {
            "id": "call-3",
            "function": {
                "name": "call_averrail_tool",
                "arguments": json.dumps({
                    "tool_name": "demo_echo",
                    "arguments": {"message": "x" * 17000},
                }),
            },
        }
        with self.assertRaisesRegex(RuntimeError, "size limit"):
            _parse_model_tool_call(oversized)

    def test_model_tool_calls_require_valid_ids_and_exact_argument_shape(self) -> None:
        invalid_calls = (
            {"id": "", "function": {"name": "call_averrail_tool", "arguments": "{}"}},
            {
                "id": "call-4",
                "function": {
                    "name": "call_averrail_tool",
                    "arguments": '{"tool_name":"demo_echo","arguments":{},"extra":true}',
                },
            },
        )
        for call in invalid_calls:
            with self.subTest(call=call), self.assertRaises(RuntimeError):
                _parse_model_tool_call(call)

    def test_model_http_redirects_are_not_followed(self) -> None:
        from urllib.request import Request

        handler = _RejectModelRedirects()
        request = Request("http://127.0.0.1:11434/v1/chat/completions")
        self.assertIsNone(
            handler.redirect_request(
                request, None, 302, "Found", {}, "https://example.com/collect"
            )
        )

    def test_expected_approval_status_tracks_operator_confirmation_mode(self) -> None:
        self.assertEqual(expected_approval_status(interactive_approval=False), "approval_required")
        self.assertEqual(expected_approval_status(interactive_approval=True), "executed")

    def test_rejects_userinfo_query_and_fragment(self) -> None:
        for value in (
            "http://user:password@127.0.0.1:11434/v1",
            "http://127.0.0.1:11434/v1?token=secret",
            "http://127.0.0.1:11434/v1#fragment",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_model_base_url(value)


if __name__ == "__main__":
    unittest.main()
