"""Deterministic deny-by-default policy evaluation."""

from __future__ import annotations

import hashlib
from typing import Iterable, Mapping

from .models import AgentPrincipal, PolicyDecision, ToolRule, canonical_request_bytes


class PolicyEngine:
    """Evaluate exact tool rules without delegating decisions to an LLM."""

    def __init__(
        self,
        *,
        version: str,
        rules: Iterable[ToolRule],
        max_argument_bytes: int = 65_536,
    ) -> None:
        if not version or not version.strip():
            raise ValueError("policy version must be non-empty")
        if max_argument_bytes < 1:
            raise ValueError("max_argument_bytes must be positive")
        rule_map: dict[str, ToolRule] = {}
        for rule in rules:
            if rule.tool_name in rule_map:
                raise ValueError(f"duplicate policy rule for tool '{rule.tool_name}'")
            rule_map[rule.tool_name] = rule
        self.version = version
        self._rules: Mapping[str, ToolRule] = rule_map
        self.max_argument_bytes = max_argument_bytes

    def rule_for(self, tool_name: str) -> ToolRule | None:
        """Return the exact configured rule; callers must still evaluate arguments."""
        return self._rules.get(tool_name)

    def is_discoverable(self, principal: AgentPrincipal, tool_name: str) -> bool:
        """Whether this principal may see a tool in tools/list.

        This is a presentation filter, not authorization. Every call is still
        evaluated by execute() at the protected operation boundary.
        """
        rule = self._rules.get(tool_name)
        if rule is None or not rule.enabled:
            return False
        if rule.allowed_principals is not None and principal.subject not in rule.allowed_principals:
            return False
        return rule.required_scopes.issubset(principal.scopes)

    def evaluate(
        self,
        principal: AgentPrincipal,
        tool_name: str,
        arguments: Mapping[str, object],
    ) -> PolicyDecision:
        try:
            encoded = canonical_request_bytes(
                principal=principal,
                tool_name=tool_name,
                arguments=arguments,
                policy_version=self.version,
                max_argument_bytes=self.max_argument_bytes,
            )
            request_sha256 = hashlib.sha256(encoded).hexdigest()
        except (TypeError, ValueError):
            return PolicyDecision(
                status="deny",
                reason="invalid_or_oversized_request",
                policy_version=self.version,
                request_sha256="invalid",
            )

        rule = self._rules.get(tool_name)
        if rule is None:
            return PolicyDecision("deny", "no_matching_rule", self.version, request_sha256)
        if not rule.enabled:
            return PolicyDecision("deny", "tool_disabled", self.version, request_sha256)
        if rule.allowed_principals is not None and principal.subject not in rule.allowed_principals:
            return PolicyDecision("deny", "principal_not_allowed", self.version, request_sha256)
        missing_scopes = rule.required_scopes - principal.scopes
        if missing_scopes:
            return PolicyDecision("deny", "required_scope_missing", self.version, request_sha256)
        if rule.approval_required:
            return PolicyDecision(
                "approval_required",
                "user_approval_required",
                self.version,
                request_sha256,
            )
        return PolicyDecision("allow", "policy_allowed", self.version, request_sha256)
