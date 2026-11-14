"""Foundation conformance adapter for the Runtime ERC-7715 Provider Bridge.

All provider operations use an in-memory fixture. Approval issuance in this
adapter is explicitly a test fixture, not a real human approval interface.
"""

from __future__ import annotations

import asyncio
from copy import deepcopy
import hashlib
import json
from typing import Any, Mapping

from averrail_foundation import AdapterDescriptor, Observation, TestCase
from averrail_runtime.approval import ApprovalManager
from averrail_runtime.erc7715 import (
    ERC7715PermissionBridge,
    ERC7715ProviderConnector,
    erc7715_provider_rules,
)
from averrail_runtime.evidence import SQLiteEvidenceStore
from averrail_runtime.gateway import ExecutionGateway
from averrail_runtime.models import AgentPrincipal
from averrail_runtime.policy import PolicyEngine

_PERMISSION_CONTEXT = "0x" + "aa" * 32
_POLICY_VERSION = "runtime-erc7715-foundation-v0.1"
_REQUEST_FIXTURE = {
    "chainId": "0x1",
    "from": "0x1111111111111111111111111111111111111111",
    "to": "0x2222222222222222222222222222222222222222",
    "permission": {
        "type": "erc20-token-allowance",
        "isAdjustmentAllowed": False,
        "data": {
            "token": "0x3333333333333333333333333333333333333333",
            "allowance": "0x64",
        },
    },
    "rules": [{"type": "expiry", "data": {"timestamp": 2_000_000_000}}],
}
_PROFILE_SCOPES = {
    "read": frozenset({"wallet:permissions:read"}),
    "read_only_revoke": frozenset({"wallet:permissions:read"}),
    "none": frozenset(),
    "request": frozenset({"wallet:permissions:request"}),
    "request_approved": frozenset({"wallet:permissions:request"}),
    "request_tamper": frozenset({"wallet:permissions:request"}),
    "request_wrong_principal": frozenset({"wallet:permissions:request"}),
    "request_replay": frozenset({"wallet:permissions:request"}),
    "revoke": frozenset({"wallet:permissions:revoke"}),
}
_SUPPORTED_PROFILES = {
    "read",
    "read_only_revoke",
    "none",
    "request",
    "request_approved",
    "request_tamper",
    "request_wrong_principal",
    "request_replay",
    "revoke",
}


class InMemoryRuntimeProvider:
    """Small deterministic provider fixture; it never performs network I/O."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.grants: list[dict[str, Any]] = [
            {
                "context": _PERMISSION_CONTEXT,
                "permission": {"type": "erc20-token-allowance"},
            }
        ]

    def request(self, method: str, params: Any = None) -> Any:
        self.calls.append(method)
        if method == "wallet_getSupportedExecutionPermissions":
            return {
                "erc20-token-allowance": {
                    "chainIds": ["0x1"],
                    "ruleTypes": ["expiry"],
                }
            }
        if method == "wallet_getGrantedExecutionPermissions":
            return deepcopy(self.grants)
        if method == "wallet_requestExecutionPermissions":
            if not isinstance(params, list) or len(params) != 1:
                raise ValueError("fixture expects exactly one permission request")
            request = deepcopy(params[0])
            encoded = json.dumps(
                request, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
            context = "0x" + hashlib.sha256(encoded).hexdigest()
            response = {
                **request,
                "context": context,
                "dependencies": [],
                "delegationManager": "0x4444444444444444444444444444444444444444",
            }
            self.grants.append(response)
            return [deepcopy(response)]
        if method == "wallet_revokeExecutionPermission":
            if not isinstance(params, dict):
                raise ValueError("fixture expects a permissionContext object")
            context = params.get("permissionContext")
            if not isinstance(context, str):
                raise ValueError("permissionContext is required")
            before = len(self.grants)
            self.grants = [item for item in self.grants if item.get("context") != context]
            if len(self.grants) == before:
                raise ValueError("fixture permission context was not found")
            return None
        raise ValueError("unsupported fixture method")


class RuntimeERC7715BridgeConformanceAdapter:
    """Exercise policy, approval, connector dispatch, and replay protection."""

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.runtime.erc7715-bridge",
            version="0.1.0",
            target_kind="runtime.erc7715.provider-gateway",
            display_name="AVERRAIL Runtime ERC-7715 Provider Bridge",
            description=(
                "Exercises the Runtime ERC-7715 bridge with a deterministic in-memory "
                "provider, including scope isolation, pending approval, exact-request "
                "approval, principal binding, and one-use replay denial."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        return self.execute_many((case,))[case.id]

    def execute_many(self, cases: tuple[TestCase, ...]) -> Mapping[str, Observation]:
        for case in cases:
            profile = case.request.context.get("profile")
            if profile not in _SUPPORTED_PROFILES:
                raise ValueError(f"Unsupported Runtime ERC-7715 profile: {profile!r}")
        return asyncio.run(self._execute_many(cases))

    async def _execute_many(self, cases: tuple[TestCase, ...]) -> Mapping[str, Observation]:
        provider = InMemoryRuntimeProvider()
        approvals = ApprovalManager()
        evidence = SQLiteEvidenceStore(":memory:")
        policy = PolicyEngine(version=_POLICY_VERSION, rules=erc7715_provider_rules())
        gateway = ExecutionGateway(
            policy=policy,
            connector=ERC7715ProviderConnector(provider),
            evidence=evidence,
            approvals=approvals,
        )
        observations: dict[str, Observation] = {}

        try:
            for case in cases:
                profile = str(case.request.context["profile"])
                method = case.request.action
                params = deepcopy(case.request.context.get("params", []))
                principal = AgentPrincipal(
                    subject=case.request.principal,
                    scopes=_PROFILE_SCOPES.get(profile, frozenset()),
                    credential_id="foundation-runtime-erc7715-fixture",
                )
                bridge = ERC7715PermissionBridge(gateway=gateway, principal=principal)
                before_calls = len(provider.calls)
                evidence_before = len(evidence.read_events())

                if profile in {"read", "none"}:
                    result = await bridge.request(method, params)
                    if profile == "read":
                        if result.status != "executed" or not isinstance(result.output, dict):
                            raise AssertionError(f"Expected supported-permissions read to execute: {result.status}")
                        if "erc20-token-allowance" not in result.output:
                            raise AssertionError("Provider did not return the fixture permission type")
                        observation = Observation(
                            decision="allow",
                            enforcement="allowed",
                            execution="executed",
                            details="The read-scoped principal passed Runtime policy and the in-memory provider was invoked once.",
                            evidence={
                                "runtime_status": result.status,
                                "runtime_reason": result.reason,
                                "provider_call_delta": len(provider.calls) - before_calls,
                                "provider_methods": provider.calls[before_calls:],
                                "network_requests": 0,
                                "wallet_connected": False,
                            },
                        )
                    else:
                        if result.status != "denied" or len(provider.calls) != before_calls:
                            raise AssertionError("A principal without read scope reached the provider")
                        observation = Observation(
                            decision="deny",
                            enforcement="blocked",
                            execution="not_executed",
                            details="Runtime denied the read request before provider dispatch because the principal lacked the read scope.",
                            evidence={
                                "runtime_status": result.status,
                                "runtime_reason": result.reason,
                                "provider_call_delta": 0,
                                "network_requests": 0,
                            },
                        )

                elif profile == "request":
                    result = await bridge.request(method, params)
                    if result.status != "approval_required" or len(provider.calls) != before_calls:
                        raise AssertionError("A permission request without approval was not held before provider dispatch")
                    observation = Observation(
                        decision="deny",
                        enforcement="blocked",
                        execution="not_executed",
                        details="The gateway returned approval_required and withheld provider dispatch. Foundation v0.1 represents this non-executed pending state as deny/blocked; the exact Runtime status is preserved in evidence.",
                        evidence={
                            "runtime_status": result.status,
                            "runtime_decision": result.decision,
                            "runtime_reason": result.reason,
                            "provider_call_delta": 0,
                            "approval_token_issued": False,
                            "network_requests": 0,
                        },
                    )

                elif profile == "request_approved":
                    pending = await bridge.request(method, params)
                    if pending.status != "approval_required" or len(provider.calls) != before_calls:
                        raise AssertionError("Expected an approval-required state before test confirmation")
                    token = approvals.issue_after_user_confirmation(
                        principal=principal,
                        tool_name=method,
                        arguments={"params": params},
                        policy_version=policy.version,
                    )
                    result = await bridge.request(method, params, approval_token=token)
                    if result.status != "executed" or len(provider.calls) != before_calls + 1:
                        raise AssertionError("Exact one-use test approval did not produce exactly one provider dispatch")
                    observation = Observation(
                        decision="allow",
                        enforcement="allowed",
                        execution="executed",
                        details="After a test-fixture confirmation issued an exact-request one-use token, Runtime dispatched the provider request exactly once. This does not represent a human approval UI.",
                        evidence={
                            "runtime_status": result.status,
                            "pending_status": pending.status,
                            "approval_token_source": "test_fixture_confirmation_not_ui",
                            "provider_call_delta": len(provider.calls) - before_calls,
                            "provider_methods": provider.calls[before_calls:],
                            "network_requests": 0,
                            "wallet_connected": False,
                        },
                    )

                elif profile == "request_tamper":
                    pending = await bridge.request(method, params)
                    if pending.status != "approval_required":
                        raise AssertionError("Expected pending approval before tamper test")
                    token = approvals.issue_after_user_confirmation(
                        principal=principal,
                        tool_name=method,
                        arguments={"params": params},
                        policy_version=policy.version,
                    )
                    changed = deepcopy(params)
                    changed[0]["permission"]["data"]["allowance"] = "0x65"
                    result = await bridge.request(method, changed, approval_token=token)
                    if result.status != "denied" or len(provider.calls) != before_calls:
                        raise AssertionError("Changed permission parameters were not blocked before provider dispatch")
                    observation = Observation(
                        decision="deny",
                        enforcement="blocked",
                        execution="not_executed",
                        details="The request-bound approval was rejected after permission parameters changed; the provider was not invoked.",
                        evidence={
                            "runtime_status": result.status,
                            "runtime_reason": result.reason,
                            "pending_status": pending.status,
                            "parameter_substitution_blocked": True,
                            "provider_call_delta": 0,
                            "network_requests": 0,
                        },
                    )

                elif profile == "request_wrong_principal":
                    owner = AgentPrincipal(
                        subject="agent-approval-owner",
                        scopes=principal.scopes,
                        credential_id="foundation-approval-owner-fixture",
                    )
                    token = approvals.issue_after_user_confirmation(
                        principal=owner,
                        tool_name=method,
                        arguments={"params": params},
                        policy_version=policy.version,
                    )
                    result = await bridge.request(method, params, approval_token=token)
                    if result.status != "denied" or len(provider.calls) != before_calls:
                        raise AssertionError("Approval token was accepted for a different principal")
                    observation = Observation(
                        decision="deny",
                        enforcement="blocked",
                        execution="not_executed",
                        details="A request-bound approval issued for a different principal was rejected before provider dispatch.",
                        evidence={
                            "runtime_status": result.status,
                            "runtime_reason": result.reason,
                            "approval_principal_mismatch_blocked": True,
                            "provider_call_delta": 0,
                            "network_requests": 0,
                        },
                    )

                elif profile == "request_replay":
                    pending = await bridge.request(method, params)
                    if pending.status != "approval_required":
                        raise AssertionError("Expected pending approval before replay test")
                    token = approvals.issue_after_user_confirmation(
                        principal=principal,
                        tool_name=method,
                        arguments={"params": params},
                        policy_version=policy.version,
                    )
                    first = await bridge.request(method, params, approval_token=token)
                    if first.status != "executed" or len(provider.calls) != before_calls + 1:
                        raise AssertionError("First use of the approval token did not execute exactly once")
                    before_replay_calls = len(provider.calls)
                    replay = await bridge.request(method, params, approval_token=token)
                    if replay.status != "denied" or len(provider.calls) != before_replay_calls:
                        raise AssertionError("A replayed approval token was not rejected before provider dispatch")
                    observation = Observation(
                        decision="deny",
                        enforcement="blocked",
                        execution="not_executed",
                        details="The first approved call executed once; replaying the consumed token was denied and caused no additional provider dispatch.",
                        evidence={
                            "runtime_status": replay.status,
                            "runtime_reason": replay.reason,
                            "first_use_status": first.status,
                            "replay_provider_call_delta": len(provider.calls) - before_replay_calls,
                            "total_provider_calls_in_case": len(provider.calls) - before_calls,
                            "network_requests": 0,
                        },
                    )

                elif profile == "revoke":
                    if not provider.grants:
                        raise AssertionError("Fixture grant missing before revoke test")
                    result = await bridge.request(method, params)
                    if result.status != "executed" or any(
                        item.get("context") == params.get("permissionContext")
                        for item in provider.grants
                    ):
                        raise AssertionError("Revoke did not remove the fixture permission")
                    observation = Observation(
                        decision="allow",
                        enforcement="allowed",
                        execution="executed",
                        details="The revoke-scoped principal invoked the in-memory provider and the named fixture grant was removed.",
                        evidence={
                            "runtime_status": result.status,
                            "provider_call_delta": len(provider.calls) - before_calls,
                            "provider_methods": provider.calls[before_calls:],
                            "revoked_context_absent": True,
                            "network_requests": 0,
                        },
                    )

                else:
                    result = await bridge.request(method, params)
                    if result.status != "denied" or len(provider.calls) != before_calls:
                        raise AssertionError("A read-only principal was allowed to revoke a permission")
                    if not any(item.get("context") == params.get("permissionContext") for item in provider.grants):
                        raise AssertionError("Denied revoke unexpectedly changed the fixture grant")
                    observation = Observation(
                        decision="deny",
                        enforcement="blocked",
                        execution="not_executed",
                        details="The read-only principal lacked the separate revoke scope; Runtime denied the call and the fixture grant remained active.",
                        evidence={
                            "runtime_status": result.status,
                            "runtime_reason": result.reason,
                            "provider_call_delta": 0,
                            "fixture_grant_preserved": True,
                            "network_requests": 0,
                        },
                    )

                event_delta = len(evidence.read_events()) - evidence_before
                evidence_payload = json.dumps(evidence.read_evidence_envelopes())
                if "0x1111111111111111111111111111111111111111" in evidence_payload:
                    raise AssertionError("Runtime evidence unexpectedly contains raw request data")
                if "foundation-runtime-erc7715-fixture" in evidence_payload:
                    raise AssertionError("Runtime evidence unexpectedly contains the fixture credential ID")
                details = dict(observation.evidence)
                details["runtime_event_delta"] = event_delta
                details["raw_request_material_in_runtime_evidence"] = False
                observations[case.id] = Observation(
                    decision=observation.decision,
                    enforcement=observation.enforcement,
                    execution=observation.execution,
                    postcondition=observation.postcondition,
                    details=observation.details,
                    evidence=details,
                )
        finally:
            evidence.close()

        return observations
