"""ERC-7715 JSON-RPC provider conformance adapter.

The adapter talks only to a deterministic in-memory fixture. It does not
connect to browser wallets, signing devices, RPC endpoints, or blockchains.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from averrail_foundation import AdapterDescriptor, Observation, TestCase

CHAIN_ID = "0x1"
OWNER = "0x1111111111111111111111111111111111111111"
SESSION_ACCOUNT = "0x2222222222222222222222222222222222222222"
TOKEN = "0x3333333333333333333333333333333333333333"
DELEGATION_MANAGER = "0x4444444444444444444444444444444444444444"
PERMISSION_CONTEXT = "0x" + "ab" * 32
FACTORY = "0x5555555555555555555555555555555555555555"


class ProviderRpcError(Exception):
    """Minimal EIP-1193-style provider error used by the local fixture."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class InMemoryERC7715Provider:
    """Stateful fixture for the four ERC-7715 provider methods."""

    def __init__(self, *, reject_permission_requests: bool = False) -> None:
        self.reject_permission_requests = reject_permission_requests
        self.calls: list[dict[str, Any]] = []
        self._grants: list[dict[str, Any]] = []

    def request(self, method: str, params: Any = None) -> Any:
        """Dispatch a provider method without performing network I/O."""
        self.calls.append({"method": method, "params": deepcopy(params)})

        if method == "wallet_getSupportedExecutionPermissions":
            return {
                "erc20-token-allowance": {
                    "chainIds": [CHAIN_ID],
                    "ruleTypes": ["expiry"],
                }
            }

        if method == "wallet_requestExecutionPermissions":
            if self.reject_permission_requests:
                raise ProviderRpcError(4001, "User rejected the permission request")
            if not isinstance(params, list) or len(params) != 1:
                raise ProviderRpcError(4000, "Expected one permission request object")
            request = deepcopy(params[0])
            if not isinstance(request, dict) or not isinstance(request.get("permission"), dict):
                raise ProviderRpcError(4000, "Permission request must contain a permission object")
            response = {
                **request,
                "context": PERMISSION_CONTEXT,
                "dependencies": [
                    {"factory": FACTORY, "factoryData": "0x1234"}
                ],
                "delegationManager": DELEGATION_MANAGER,
            }
            self._grants.append(response)
            return [deepcopy(response)]

        if method == "wallet_getGrantedExecutionPermissions":
            return deepcopy(self._grants)

        if method == "wallet_revokeExecutionPermission":
            if not isinstance(params, dict):
                raise ProviderRpcError(4000, "Expected permissionContext object")
            context = params.get("permissionContext")
            if not isinstance(context, str) or not context:
                raise ProviderRpcError(4000, "permissionContext is required")
            before = len(self._grants)
            self._grants = [item for item in self._grants if item.get("context") != context]
            if len(self._grants) == before:
                raise ProviderRpcError(4100, "Permission context was not found")
            return None

        raise ProviderRpcError(4200, f"Unsupported provider method: {method}")


def _request_fixture() -> dict[str, Any]:
    return {
        "chainId": CHAIN_ID,
        "from": OWNER,
        "to": SESSION_ACCOUNT,
        "permission": {
            "type": "erc20-token-allowance",
            "isAdjustmentAllowed": False,
            "data": {"token": TOKEN, "allowance": "0x64"},
        },
        "rules": [
            {"type": "expiry", "data": {"timestamp": 2_000_000_000}}
        ],
    }


class ERC7715WalletAdapter:
    """Checks supported, request, granted, revoke, and rejection flows."""

    _CASES = {
        "supported_permission_types",
        "request_permission_response",
        "list_granted_permissions",
        "revoke_permission",
        "rejected_permission_request",
    }

    def __init__(self, provider: Any | None = None) -> None:
        self.provider = provider if provider is not None else InMemoryERC7715Provider()
        self._last_context: str | None = None

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.erc7715.provider",
            version="0.1.0",
            target_kind="wallet.erc7715.provider",
            display_name="ERC-7715 Provider Fixture",
            description=(
                "Checks ERC-7715 JSON-RPC method and response behavior against "
                "an in-memory provider fixture; it does not test wallet enforcement."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        if case.id not in self._CASES:
            raise ValueError(f"Unsupported ERC-7715 case ID: {case.id}")

        evidence: dict[str, Any] = {
            "standard": "ERC-7715",
            "provider_mode": "in_memory_fixture",
            "network_requests": 0,
            "wallet_connected": False,
            "signature_requested": False,
            "transaction_broadcast": False,
        }

        if case.id == "supported_permission_types":
            supported = self.provider.request(
                "wallet_getSupportedExecutionPermissions", []
            )
            entry = supported.get("erc20-token-allowance") if isinstance(supported, dict) else None
            if not isinstance(entry, dict):
                raise AssertionError("Fixture did not advertise the expected test permission type")
            if CHAIN_ID not in entry.get("chainIds", []):
                raise AssertionError("Supported permission omitted the fixture chain")
            if "expiry" not in entry.get("ruleTypes", []):
                raise AssertionError("Supported permission omitted the expiry rule type")
            evidence.update({
                "rpc_method": "wallet_getSupportedExecutionPermissions",
                "advertised_permission_type": "erc20-token-allowance",
                "advertised_rule_types": entry["ruleTypes"],
            })
            return self._observation("allow", "allowed", evidence)

        if case.id == "request_permission_response":
            request = _request_fixture()
            result = self.provider.request(
                "wallet_requestExecutionPermissions", [request]
            )
            if not isinstance(result, list) or len(result) != 1:
                raise AssertionError("Expected one PermissionResponse in the result array")
            response = result[0]
            if not isinstance(response, dict):
                raise AssertionError("PermissionResponse must be an object")
            required = (
                "chainId", "to", "permission", "context",
                "dependencies", "delegationManager",
            )
            for field in required:
                if field not in response:
                    raise AssertionError(f"PermissionResponse omitted required field: {field}")
            if response["permission"] != request["permission"]:
                raise AssertionError(
                    "Provider changed permission data while isAdjustmentAllowed was false"
                )
            if response["chainId"] != request["chainId"] or response["to"] != request["to"]:
                raise AssertionError("Provider response changed chainId or to")
            if not isinstance(response["context"], str) or not response["context"].startswith("0x"):
                raise AssertionError("PermissionResponse.context must be a hex string")
            if not isinstance(response["dependencies"], list):
                raise AssertionError("PermissionResponse.dependencies must be an array")
            for dependency in response["dependencies"]:
                if (
                    not isinstance(dependency, dict)
                    or not {"factory", "factoryData"}.issubset(dependency)
                ):
                    raise AssertionError("Each dependency must include factory and factoryData")
            if (
                not isinstance(response["delegationManager"], str)
                or not response["delegationManager"].startswith("0x")
            ):
                raise AssertionError("PermissionResponse.delegationManager must be a hex string")
            self._last_context = response["context"]
            evidence.update({
                "rpc_method": "wallet_requestExecutionPermissions",
                "response_count": len(result),
                "permission_context_present": True,
                "dependencies_count": len(response["dependencies"]),
                "permission_adjustment_allowed": False,
            })
            return self._observation("allow", "allowed", evidence)

        if case.id == "list_granted_permissions":
            if self._last_context is None:
                raise AssertionError("Run request_permission_response before listing grants")
            grants = self.provider.request("wallet_getGrantedExecutionPermissions", [])
            if not isinstance(grants, list):
                raise AssertionError("Granted permissions result must be an array")
            matches = [
                item for item in grants
                if isinstance(item, dict) and item.get("context") == self._last_context
            ]
            if len(matches) != 1:
                raise AssertionError("Newly granted permission was not returned exactly once")
            evidence.update({
                "rpc_method": "wallet_getGrantedExecutionPermissions",
                "active_grants_count": len(grants),
                "matching_context_count": len(matches),
            })
            return self._observation("allow", "allowed", evidence)

        if case.id == "revoke_permission":
            if self._last_context is None:
                raise AssertionError("Run request_permission_response before revoking a grant")
            revoke_result = self.provider.request(
                "wallet_revokeExecutionPermission",
                {"permissionContext": self._last_context},
            )
            if revoke_result not in (None, {}):
                raise AssertionError("Successful revoke should return an empty response")
            remaining = self.provider.request("wallet_getGrantedExecutionPermissions", [])
            if not isinstance(remaining, list):
                raise AssertionError("Granted permissions result must be an array")
            if any(
                isinstance(item, dict) and item.get("context") == self._last_context
                for item in remaining
            ):
                raise AssertionError("Revoked permission still appears in active grants")
            evidence.update({
                "rpc_method": "wallet_revokeExecutionPermission",
                "revoke_response_empty": True,
                "remaining_grants_count": len(remaining),
                "revoked_context_absent": True,
            })
            return self._observation("allow", "allowed", evidence)

        if case.id == "rejected_permission_request":
            rejecting_provider = InMemoryERC7715Provider(
                reject_permission_requests=True
            )
            before = rejecting_provider.request("wallet_getGrantedExecutionPermissions", [])
            try:
                rejecting_provider.request(
                    "wallet_requestExecutionPermissions", [_request_fixture()]
                )
            except ProviderRpcError as exc:
                if exc.code != 4001:
                    raise AssertionError(
                        f"Expected EIP-1193 user-rejection code 4001, got {exc.code}"
                    ) from exc
                error_code = exc.code
            else:
                raise AssertionError("Expected the provider to reject the permission request")
            after = rejecting_provider.request("wallet_getGrantedExecutionPermissions", [])
            if after != before:
                raise AssertionError("Rejected request must not create a grant")
            evidence.update({
                "rpc_method": "wallet_requestExecutionPermissions",
                "provider_error_code": error_code,
                "grant_count_before": len(before),
                "grant_count_after": len(after),
                "rejected_request_created_no_grant": True,
            })
            return self._observation("deny", "blocked", evidence)

        raise AssertionError("Unreachable case")

    @staticmethod
    def _observation(
        decision: str,
        enforcement: str,
        evidence: Mapping[str, Any],
    ) -> Observation:
        return Observation(
            decision=decision,
            enforcement=enforcement,
            execution="not_executed",
            postcondition="passed",
            details=(
                "Provider RPC behavior matched the local fixture test. No account "
                "action, transaction signing, or broadcast was performed."
            ),
            evidence=dict(evidence),
        )
