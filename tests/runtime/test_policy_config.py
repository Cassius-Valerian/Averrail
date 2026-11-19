from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from averrail_runtime.config import PolicyConfigError, load_policy_config
from averrail_runtime.models import AgentPrincipal


class PolicyConfigTests(unittest.TestCase):
    def _write(self, text: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "policy.toml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_loads_explicit_rules_and_preserves_deny_by_default(self) -> None:
        policy = load_policy_config(self._write(
            """
[runtime]
version = "policy-test-v3"
max_argument_bytes = 2048

[[tools]]
tool_name = "records.read"
required_scopes = ["records:read"]
allowed_principals = ["agent-one"]

[[tools]]
tool_name = "records.delete"
required_scopes = ["records:delete"]
allowed_principals = ["agent-one"]
approval_required = true
"""
        ))
        principal = AgentPrincipal("agent-one", frozenset({"records:read", "records:delete"}))
        self.assertEqual(policy.version, "policy-test-v3")
        self.assertEqual(policy.max_argument_bytes, 2048)
        self.assertEqual(policy.evaluate(principal, "records.read", {}).status, "allow")
        self.assertEqual(policy.evaluate(principal, "records.delete", {}).status, "approval_required")
        self.assertEqual(policy.evaluate(principal, "records.unknown", {}).status, "deny")

    def test_rejects_unknown_keys_instead_of_ignoring_typos(self) -> None:
        with self.assertRaisesRegex(PolicyConfigError, "unknown key"):
            load_policy_config(self._write(
                """
[runtime]
version = "policy-v1"

[[tools]]
tool_name = "records.read"
required_scpoes = ["records:read"]
"""
            ))

    def test_rejects_wrong_types_and_duplicate_tools(self) -> None:
        with self.assertRaisesRegex(PolicyConfigError, "must be a boolean"):
            load_policy_config(self._write(
                """
[[tools]]
tool_name = "records.read"
approval_required = "yes"
"""
            ))
        with self.assertRaisesRegex(PolicyConfigError, "duplicate tool_name"):
            load_policy_config(self._write(
                """
[[tools]]
tool_name = "records.read"

[[tools]]
tool_name = "records.read"
"""
            ))

    def test_rejects_empty_scope_entries_and_empty_allowlist(self) -> None:
        with self.assertRaises(PolicyConfigError):
            load_policy_config(self._write(
                """
[[tools]]
tool_name = "records.read"
required_scopes = [" "]
"""
            ))
        with self.assertRaises(PolicyConfigError):
            load_policy_config(self._write(
                """
[[tools]]
tool_name = "records.read"
allowed_principals = []
"""
            ))

    def test_missing_file_is_not_created_or_treated_as_empty_policy(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.toml"
            with self.assertRaises(PolicyConfigError):
                load_policy_config(missing)
            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
