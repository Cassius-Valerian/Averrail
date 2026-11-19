from __future__ import annotations

import unittest

from runtime.examples.llm_mcp_agent import validate_model_base_url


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
