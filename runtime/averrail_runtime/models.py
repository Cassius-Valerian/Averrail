"""Stable internal value objects for the Runtime v0.1 execution boundary."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import math
from typing import Any, Literal, Mapping


@dataclass(frozen=True, slots=True)
class AgentPrincipal:
    """Identity established by the transport verifier, not by tool arguments."""

    subject: str
    scopes: frozenset[str] = field(default_factory=frozenset)
    credential_id: str = ""

    def __post_init__(self) -> None:
        if not self.subject or not self.subject.strip() or len(self.subject) > 512:
            raise ValueError("principal subject must be a non-empty string of at most 512 characters")
        if any(not scope or not scope.strip() for scope in self.scopes):
            raise ValueError("principal scopes must be non-empty strings")


@dataclass(frozen=True, slots=True)
class ToolRule:
    """One exact-name rule. Unlisted tools are denied."""

    tool_name: str
    required_scopes: frozenset[str] = field(default_factory=frozenset)
    allowed_principals: frozenset[str] | None = None
    approval_required: bool = False
    enabled: bool = True

    def __post_init__(self) -> None:
        if not self.tool_name or not self.tool_name.strip() or len(self.tool_name) > 256:
            raise ValueError("tool_name must be a non-empty string of at most 256 characters")
        if self.allowed_principals is not None and not self.allowed_principals:
            raise ValueError("allowed_principals must be None or a non-empty set")


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    status: Literal["allow", "deny", "approval_required"]
    reason: str
    policy_version: str
    request_sha256: str


@dataclass(frozen=True, slots=True)
class GatewayResult:
    status: Literal[
        "executed",
        "denied",
        "approval_required",
        "execution_failed",
    ]
    decision: Literal["allow", "deny", "approval_required"]
    reason: str
    executed: bool
    request_sha256: str
    output: Any = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "decision": self.decision,
            "reason": self.reason,
            "executed": self.executed,
            "request_sha256": self.request_sha256,
            "output": self.output,
        }


def _validate_json_value(value: Any) -> None:
    """Reject Python-only values and non-string object keys before hashing."""
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite numbers are not valid JSON values")
        return
    if isinstance(value, list):
        for item in value:
            _validate_json_value(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("JSON object keys must be strings")
            _validate_json_value(item)
        return
    raise ValueError(f"unsupported JSON value type: {type(value).__name__}")


def canonical_request_bytes(
    *,
    principal: AgentPrincipal,
    tool_name: str,
    arguments: Mapping[str, Any],
    policy_version: str,
    max_argument_bytes: int = 65_536,
) -> bytes:
    """Serialize the authorization-relevant request deterministically."""

    if not isinstance(tool_name, str) or not tool_name.strip() or len(tool_name) > 256:
        raise ValueError("tool_name must be a non-empty string of at most 256 characters")
    if not isinstance(arguments, Mapping):
        raise ValueError("arguments must be a JSON object")
    argument_object = dict(arguments)
    _validate_json_value(argument_object)
    encoded_arguments = json.dumps(
        argument_object,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    if len(encoded_arguments) > max_argument_bytes:
        raise ValueError("tool arguments exceed the configured size limit")
    payload = {
        "principal": principal.subject,
        "scopes": sorted(principal.scopes),
        "tool_name": tool_name,
        "arguments": json.loads(encoded_arguments.decode("utf-8")),
        "policy_version": policy_version,
    }
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
