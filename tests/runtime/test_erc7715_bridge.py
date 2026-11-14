from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from averrail_runtime import (
    AgentPrincipal,
    ApprovalManager,
    ERC7715PermissionBridge,
    ERC7715ProviderConnector,
    ExecutionGateway,
    PolicyEngine,
    SQLiteEvidenceStore,
    erc7715_provider_rules,
)


class RecordingProvider:
    """Deterministic provider fixture; it has no wallet or network connection."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def request(self, method: str, params=None):
        self.calls.append((method, params))
        if method == "wallet_getSupportedExecutionPermissions":
            return {"erc20-token-allowance": {"chainIds": ["0x1"], "ruleTypes": ["expiry"]}}
        if method == "wallet_requestExecutionPermissions":
            return [{
                **params[0],
                "context": "0x" + "cd" * 32,
                "dependencies": [],
                "delegationManager": "0x4444444444444444444444444444444444444444",
            }]
        if method == "wallet_getGrantedExecutionPermissions":
            return []
        if method == "wallet_revokeExecutionPermission":
            return None
        raise AssertionError(f"Fixture received unexpected method: {method}")


class RuntimeERC7715BridgeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.evidence = SQLiteEvidenceStore(Path(self.directory.name) / "evidence.sqlite3")
        self.approvals = ApprovalManager()
        self.provider = RecordingProvider()
        self.principal = AgentPrincipal(
            "agent-alpha",
            frozenset({
                "wallet:permissions:read",
                "wallet:permissions:request",
                "wallet:permissions:revoke",
            }),
            credential_id="fixture-agent-alpha",
        )
        self.policy = PolicyEngine(
            version="erc7715-runtime-policy-v1",
            rules=erc7715_provider_rules(),
        )
        self.gateway = ExecutionGateway(
            policy=self.policy,
            connector=ERC7715ProviderConnector(self.provider),
            evidence=self.evidence,
            approvals=self.approvals,
        )
        self.bridge = ERC7715PermissionBridge(
            gateway=self.gateway,
            principal=self.principal,
        )

    async def asyncTearDown(self) -> None:
        self.evidence.close()
        self.directory.cleanup()

    def permission_request(self):
        return [{
            "chainId": "0x1",
            "from": "0x1111111111111111111111111111111111111111",
            "to": "0x2222222222222222222222222222222222222222",
            "permission": {
                "type": "erc20-token-allowance",
                "isAdjustmentAllowed": False,
                "data": {"token": "0x3333333333333333333333333333333333333333", "allowance": "0x64"},
            },
            "rules": [{"type": "expiry", "data": {"timestamp": 2_000_000_000}}],
        }]

    async def test_permission_request_is_not_forwarded_before_approval(self):
        params = self.permission_request()
        pending = await self.bridge.request("wallet_requestExecutionPermissions", params)
        self.assertEqual(pending.status, "approval_required")
        self.assertFalse(pending.executed)
        self.assertEqual(self.provider.calls, [])

    async def test_exact_request_approval_allows_one_provider_dispatch_only(self):
        params = self.permission_request()
        method = "wallet_requestExecutionPermissions"
        arguments = {"params": params}
        token = self.approvals.issue_after_user_confirmation(
            principal=self.principal,
            tool_name=method,
            arguments=arguments,
            policy_version=self.policy.version,
        )

        result = await self.bridge.request(method, params, approval_token=token)
        self.assertEqual(result.status, "executed")
        self.assertTrue(result.executed)
        self.assertEqual(len(self.provider.calls), 1)
        self.assertEqual(self.provider.calls[0], (method, params))

        replay = await self.bridge.request(method, params, approval_token=token)
        self.assertEqual(replay.status, "denied")
        self.assertFalse(replay.executed)
        self.assertEqual(len(self.provider.calls), 1)

    async def test_approval_is_bound_to_exact_parameters(self):
        params = self.permission_request()
        method = "wallet_requestExecutionPermissions"
        token = self.approvals.issue_after_user_confirmation(
            principal=self.principal,
            tool_name=method,
            arguments={"params": params},
            policy_version=self.policy.version,
        )
        changed = self.permission_request()
        changed[0]["permission"]["data"]["allowance"] = "0x65"

        result = await self.bridge.request(method, changed, approval_token=token)
        self.assertEqual(result.status, "denied")
        self.assertFalse(result.executed)
        self.assertEqual(self.provider.calls, [])

    async def test_missing_scope_denies_before_provider_dispatch(self):
        read_only = AgentPrincipal("agent-read-only", frozenset({"wallet:permissions:read"}))
        bridge = ERC7715PermissionBridge(gateway=self.gateway, principal=read_only)

        result = await bridge.request(
            "wallet_requestExecutionPermissions",
            self.permission_request(),
        )
        self.assertEqual(result.status, "denied")
        self.assertEqual(self.provider.calls, [])

    async def test_unknown_method_fails_closed(self):
        result = await self.bridge.request("wallet_sendTransaction", {"to": "0xdead"})
        self.assertEqual(result.status, "denied")
        self.assertEqual(self.provider.calls, [])

    async def test_read_and_revoke_methods_use_their_own_scopes(self):
        read = await self.bridge.request("wallet_getSupportedExecutionPermissions", [])
        self.assertEqual(read.status, "executed")
        self.assertEqual(
            self.provider.calls[0][0],
            "wallet_getSupportedExecutionPermissions",
        )

        revoke_params = {"permissionContext": "0x" + "cd" * 32}
        revoke = await self.bridge.request("wallet_revokeExecutionPermission", revoke_params)
        self.assertEqual(revoke.status, "executed")
        self.assertEqual(
            self.provider.calls[1],
            ("wallet_revokeExecutionPermission", revoke_params),
        )

    async def test_evidence_contains_digests_not_raw_permission_parameters(self):
        params = self.permission_request()
        secret_marker = "fixture-payload-do-not-store"
        params[0]["permission"]["data"]["marker"] = secret_marker
        method = "wallet_requestExecutionPermissions"
        token = self.approvals.issue_after_user_confirmation(
            principal=self.principal,
            tool_name=method,
            arguments={"params": params},
            policy_version=self.policy.version,
        )
        await self.bridge.request(method, params, approval_token=token)

        events = json.dumps(self.evidence.read_events())
        self.assertNotIn(secret_marker, events)
        self.assertNotIn(token, events)


    async def test_revoke_requires_its_own_scope(self):
        read_only = AgentPrincipal(
            "agent-read-only",
            frozenset({"wallet:permissions:read"}),
        )
        read_bridge = ERC7715PermissionBridge(
            gateway=self.gateway,
            principal=read_only,
        )
        denied_revoke = await read_bridge.request(
            "wallet_revokeExecutionPermission",
            {"permissionContext": "0x" + "cd" * 32},
        )
        self.assertEqual(denied_revoke.status, "denied")
        self.assertEqual(self.provider.calls, [])

        revoke_only = AgentPrincipal(
            "agent-revoke-only",
            frozenset({"wallet:permissions:revoke"}),
        )
        revoke_bridge = ERC7715PermissionBridge(
            gateway=self.gateway,
            principal=revoke_only,
        )
        denied_read = await revoke_bridge.request(
            "wallet_getGrantedExecutionPermissions",
            [],
        )
        self.assertEqual(denied_read.status, "denied")
        self.assertEqual(self.provider.calls, [])

        allowed_revoke = await revoke_bridge.request(
            "wallet_revokeExecutionPermission",
            {"permissionContext": "0x" + "cd" * 32},
        )
        self.assertEqual(allowed_revoke.status, "executed")
        self.assertEqual(
            self.provider.calls,
            [("wallet_revokeExecutionPermission", {"permissionContext": "0x" + "cd" * 32})],
        )


if __name__ == "__main__":
    unittest.main()
