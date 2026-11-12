from __future__ import annotations

import unittest

from averrail_runtime.models import AgentPrincipal, ToolRule
from averrail_runtime.policy import PolicyEngine


class PolicyEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = PolicyEngine(
            version="test-policy-1",
            rules=(
                ToolRule(
                    tool_name="protected_action",
                    required_scopes=frozenset({"protected-action:execute"}),
                    allowed_principals=frozenset({"agent-alpha"}),
                ),
                ToolRule(tool_name="approval_action", approval_required=True),
            ),
        )

    def test_unlisted_tool_is_denied(self) -> None:
        decision = self.engine.evaluate(AgentPrincipal("agent-alpha"), "unknown_tool", {})
        self.assertEqual(decision.status, "deny")
        self.assertEqual(decision.reason, "no_matching_rule")

    def test_scope_is_required(self) -> None:
        decision = self.engine.evaluate(
            AgentPrincipal("agent-alpha", frozenset({"agent:discover"})),
            "protected_action", {},
        )
        self.assertEqual(decision.status, "deny")
        self.assertEqual(decision.reason, "required_scope_missing")

    def test_principal_allowlist_is_enforced(self) -> None:
        decision = self.engine.evaluate(
            AgentPrincipal("agent-beta", frozenset({"protected-action:execute"})),
            "protected_action", {},
        )
        self.assertEqual(decision.status, "deny")
        self.assertEqual(decision.reason, "principal_not_allowed")

    def test_valid_request_is_allowed(self) -> None:
        decision = self.engine.evaluate(
            AgentPrincipal("agent-alpha", frozenset({"protected-action:execute"})),
            "protected_action", {"amount": 1},
        )
        self.assertEqual(decision.status, "allow")
        self.assertEqual(len(decision.request_sha256), 64)

    def test_approval_rule_is_not_implicitly_allowed(self) -> None:
        decision = self.engine.evaluate(AgentPrincipal("agent-alpha"), "approval_action", {})
        self.assertEqual(decision.status, "approval_required")

    def test_oversized_or_non_json_arguments_fail_closed(self) -> None:
        tiny = PolicyEngine(version="tiny", rules=(ToolRule("x"),), max_argument_bytes=8)
        decision = tiny.evaluate(AgentPrincipal("agent-alpha"), "x", {"value": "too long"})
        self.assertEqual(decision.status, "deny")
        self.assertEqual(decision.reason, "invalid_or_oversized_request")
        invalid = self.engine.evaluate(
            AgentPrincipal("agent-alpha"), "approval_action", {"not_json": object()},
        )
        self.assertEqual(invalid.status, "deny")
        invalid_key = self.engine.evaluate(
            AgentPrincipal("agent-alpha"), "approval_action", {1: "non-string-key"},
        )
        self.assertEqual(invalid_key.status, "deny")


if __name__ == "__main__":
    unittest.main()
