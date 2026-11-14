from __future__ import annotations

import re
import unittest

from averrail_runtime import (
    AgentPrincipal,
    ApprovalManager,
    request_terminal_approval,
)


class TerminalApprovalPromptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = ApprovalManager()
        self.principal = AgentPrincipal(
            subject="local-agent",
            scopes=frozenset({"wallet:permissions:request"}),
        )
        self.arguments = {
            "params": [{
                "chainId": "0x1",
                "permission": {
                    "type": "erc20-token-allowance",
                    "data": {"allowance": "0x64"},
                },
            }]
        }
        self.policy_version = "test-policy-v1"

    def _confirm_from_display(self, output: list[str]):
        def input_fn(_prompt: str) -> str:
            rendered = "\n".join(output)
            match = re.search(r"APPROVE ([0-9a-f]{12})", rendered)
            self.assertIsNotNone(match, rendered)
            return f"APPROVE {match.group(1)}"
        return input_fn

    def test_exact_challenge_issues_bound_single_use_token(self) -> None:
        output: list[str] = []
        token = request_terminal_approval(
            manager=self.manager,
            principal=self.principal,
            tool_name="wallet_requestExecutionPermissions",
            arguments=self.arguments,
            policy_version=self.policy_version,
            input_fn=self._confirm_from_display(output),
            output_fn=output.append,
        )

        self.assertIsInstance(token, str)
        rendered = "\n".join(output)
        self.assertIn("local-agent", rendered)
        self.assertIn("wallet_requestExecutionPermissions", rendered)
        self.assertIn('"allowance": "0x64"', rendered)
        self.assertIn("request_sha256", rendered)
        self.assertTrue(
            self.manager.consume(
                token or "",
                principal=self.principal,
                tool_name="wallet_requestExecutionPermissions",
                arguments=self.arguments,
                policy_version=self.policy_version,
            )
        )
        self.assertFalse(
            self.manager.consume(
                token or "",
                principal=self.principal,
                tool_name="wallet_requestExecutionPermissions",
                arguments=self.arguments,
                policy_version=self.policy_version,
            )
        )

    def test_wrong_confirmation_issues_no_token(self) -> None:
        output: list[str] = []
        token = request_terminal_approval(
            manager=self.manager,
            principal=self.principal,
            tool_name="wallet_requestExecutionPermissions",
            arguments=self.arguments,
            policy_version=self.policy_version,
            input_fn=lambda _prompt: "yes",
            output_fn=output.append,
        )
        self.assertIsNone(token)
        self.assertIn("no approval token was issued", output[-1])

    def test_eof_issues_no_token(self) -> None:
        output: list[str] = []

        def eof(_prompt: str) -> str:
            raise EOFError

        token = request_terminal_approval(
            manager=self.manager,
            principal=self.principal,
            tool_name="wallet_requestExecutionPermissions",
            arguments=self.arguments,
            policy_version=self.policy_version,
            input_fn=eof,
            output_fn=output.append,
        )
        self.assertIsNone(token)
        self.assertIn("No confirmation received", output[-1])

    def test_token_remains_bound_to_exact_arguments_and_principal(self) -> None:
        output: list[str] = []
        token = request_terminal_approval(
            manager=self.manager,
            principal=self.principal,
            tool_name="wallet_requestExecutionPermissions",
            arguments=self.arguments,
            policy_version=self.policy_version,
            input_fn=self._confirm_from_display(output),
            output_fn=output.append,
        )
        self.assertIsInstance(token, str)

        changed_arguments = {
            "params": [{
                "chainId": "0x1",
                "permission": {
                    "type": "erc20-token-allowance",
                    "data": {"allowance": "0xffff"},
                },
            }]
        }
        self.assertFalse(
            self.manager.consume(
                token or "",
                principal=self.principal,
                tool_name="wallet_requestExecutionPermissions",
                arguments=changed_arguments,
                policy_version=self.policy_version,
            )
        )
        other_principal = AgentPrincipal(
            subject="different-agent",
            scopes=self.principal.scopes,
        )
        self.assertFalse(
            self.manager.consume(
                token or "",
                principal=other_principal,
                tool_name="wallet_requestExecutionPermissions",
                arguments=self.arguments,
                policy_version=self.policy_version,
            )
        )
        self.assertTrue(
            self.manager.consume(
                token or "",
                principal=self.principal,
                tool_name="wallet_requestExecutionPermissions",
                arguments=self.arguments,
                policy_version=self.policy_version,
            )
        )


    def test_request_is_snapshotted_before_waiting_for_confirmation(self) -> None:
        output: list[str] = []
        original_arguments = {
            "params": [{
                "chainId": "0x1",
                "permission": {
                    "type": "erc20-token-allowance",
                    "data": {"allowance": "0x64"},
                },
            }]
        }

        def mutate_after_display(_prompt: str) -> str:
            rendered = "\\n".join(output)
            match = re.search(r"APPROVE ([0-9a-f]{12})", rendered)
            self.assertIsNotNone(match, rendered)
            original_arguments["params"][0]["permission"]["data"]["allowance"] = "0xffff"
            return f"APPROVE {match.group(1)}"

        token = request_terminal_approval(
            manager=self.manager,
            principal=self.principal,
            tool_name="wallet_requestExecutionPermissions",
            arguments=original_arguments,
            policy_version=self.policy_version,
            input_fn=mutate_after_display,
            output_fn=output.append,
        )
        self.assertIsInstance(token, str)

        approved_snapshot = {
            "params": [{
                "chainId": "0x1",
                "permission": {
                    "type": "erc20-token-allowance",
                    "data": {"allowance": "0x64"},
                },
            }]
        }
        self.assertTrue(
            self.manager.consume(
                token or "",
                principal=self.principal,
                tool_name="wallet_requestExecutionPermissions",
                arguments=approved_snapshot,
                policy_version=self.policy_version,
            )
        )
        self.assertFalse(
            self.manager.consume(
                token or "",
                principal=self.principal,
                tool_name="wallet_requestExecutionPermissions",
                arguments=original_arguments,
                policy_version=self.policy_version,
            )
        )


if __name__ == "__main__":
    unittest.main()
