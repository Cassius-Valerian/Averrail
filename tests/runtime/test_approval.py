from __future__ import annotations

import unittest

from averrail_runtime.approval import ApprovalManager
from averrail_runtime.models import AgentPrincipal


class ApprovalManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.now = 1_000.0
        self.manager = ApprovalManager(clock=lambda: self.now)
        self.principal = AgentPrincipal("agent-alpha", frozenset({"scope:execute"}))

    def issue(self) -> str:
        return self.manager.issue_after_user_confirmation(
            principal=self.principal,
            tool_name="protected_action",
            arguments={"amount": 5},
            policy_version="policy-1",
            ttl_seconds=30,
        )

    def test_approval_is_bound_to_exact_request(self) -> None:
        token = self.issue()
        self.assertFalse(
            self.manager.consume(
                token, principal=self.principal, tool_name="protected_action",
                arguments={"amount": 6}, policy_version="policy-1",
            )
        )
        self.assertTrue(
            self.manager.consume(
                token, principal=self.principal, tool_name="protected_action",
                arguments={"amount": 5}, policy_version="policy-1",
            )
        )

    def test_approval_is_single_use(self) -> None:
        token = self.issue()
        args = dict(
            principal=self.principal, tool_name="protected_action",
            arguments={"amount": 5}, policy_version="policy-1",
        )
        self.assertTrue(self.manager.consume(token, **args))
        self.assertFalse(self.manager.consume(token, **args))

    def test_approval_expires(self) -> None:
        token = self.issue()
        self.now += 31
        self.assertFalse(
            self.manager.consume(
                token, principal=self.principal, tool_name="protected_action",
                arguments={"amount": 5}, policy_version="policy-1",
            )
        )

    def test_policy_version_change_invalidates_approval(self) -> None:
        token = self.issue()
        self.assertFalse(
            self.manager.consume(
                token, principal=self.principal, tool_name="protected_action",
                arguments={"amount": 5}, policy_version="policy-2",
            )
        )

    def test_ttl_is_bounded(self) -> None:
        with self.assertRaises(ValueError):
            self.manager.issue_after_user_confirmation(
                principal=self.principal, tool_name="protected_action",
                arguments={}, policy_version="policy-1", ttl_seconds=901,
            )


if __name__ == "__main__":
    unittest.main()
