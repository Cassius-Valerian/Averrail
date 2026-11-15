"""Execution gateway: policy and approval checks before connector dispatch."""

from __future__ import annotations

from copy import deepcopy
import inspect
import uuid
from typing import Any, Awaitable, Callable, Mapping, Protocol

from .approval import ApprovalManager
from .evidence import SQLiteEvidenceStore
from .models import AgentPrincipal, GatewayResult
from .policy import PolicyEngine


class ExecutionConnector(Protocol):
    async def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Any:
        """Execute one explicitly registered operation."""


ToolHandler = Callable[[Mapping[str, Any]], Any | Awaitable[Any]]


class FunctionConnector:
    """Explicit allowlisted local handlers; intended for local integrations/tests."""

    def __init__(self, handlers: Mapping[str, ToolHandler]) -> None:
        self._handlers = dict(handlers)

    async def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Any:
        handler = self._handlers.get(tool_name)
        if handler is None:
            raise KeyError(f"connector has no registered tool '{tool_name}'")
        result = handler(dict(arguments))
        if inspect.isawaitable(result):
            return await result
        return result


class ExecutionGateway:
    """The PEP: a connector is never invoked before policy/approval succeeds."""

    def __init__(
        self,
        *,
        policy: PolicyEngine,
        connector: ExecutionConnector,
        evidence: SQLiteEvidenceStore,
        approvals: ApprovalManager | None = None,
    ) -> None:
        self.policy = policy
        self.connector = connector
        self.evidence = evidence
        self.approvals = approvals

    async def execute(
        self,
        *,
        principal: AgentPrincipal,
        tool_name: str,
        arguments: Mapping[str, Any],
        approval_token: str | None = None,
    ) -> GatewayResult:
        execution_id = str(uuid.uuid4())
        # Detach nested request data from caller-owned mutable objects before
        # authorization. Async connectors may not dispatch until after an await.
        try:
            request_arguments = deepcopy(dict(arguments)) if isinstance(arguments, Mapping) else arguments
        except (TypeError, ValueError):
            # Let PolicyEngine reject unsupported values through its normal
            # fail-closed validation path.
            request_arguments = arguments
        decision = self.policy.evaluate(principal, tool_name, request_arguments)
        digest = decision.request_sha256
        if decision.status == "deny":
            self._record(
                execution_id=execution_id,
                event_type="decision",
                principal=principal,
                tool_name=tool_name,
                digest=digest,
                decision="deny",
                reason=decision.reason,
                execution_status="not_started",
            )
            return GatewayResult("denied", "deny", decision.reason, False, digest)

        approval_was_consumed = False
        if decision.status == "approval_required":
            if self.approvals is None or not approval_token:
                self._record(
                    execution_id=execution_id,
                    event_type="approval_required",
                    principal=principal,
                    tool_name=tool_name,
                    digest=digest,
                    decision="approval_required",
                    reason=decision.reason,
                    execution_status="not_started",
                )
                return GatewayResult(
                    "approval_required",
                    "approval_required",
                    decision.reason,
                    False,
                    digest,
                )
            if not self.approvals.consume(
                approval_token,
                principal=principal,
                tool_name=tool_name,
                arguments=request_arguments,
                policy_version=self.policy.version,
            ):
                self._record(
                    execution_id=execution_id,
                    event_type="approval_rejected",
                    principal=principal,
                    tool_name=tool_name,
                    digest=digest,
                    decision="deny",
                    reason="invalid_expired_or_replayed_approval",
                    execution_status="not_started",
                )
                return GatewayResult(
                    "denied",
                    "deny",
                    "invalid_expired_or_replayed_approval",
                    False,
                    digest,
                )
            approval_was_consumed = True

        allow_reason = "policy_allowed_with_approval" if approval_was_consumed else decision.reason
        # Persist authorization and dispatch intent before any downstream side effect.
        self._record(
            execution_id=execution_id,
            event_type="decision",
            principal=principal,
            tool_name=tool_name,
            digest=digest,
            decision="allow",
            reason=allow_reason,
            execution_status="not_started",
        )
        self._record(
            execution_id=execution_id,
            event_type="execution_started",
            principal=principal,
            tool_name=tool_name,
            digest=digest,
            decision="allow",
            reason="connector_dispatch",
            execution_status="started",
        )
        try:
            output = await self.connector.execute(tool_name, request_arguments)
        except Exception as exc:
            self._record(
                execution_id=execution_id,
                event_type="execution_finished",
                principal=principal,
                tool_name=tool_name,
                digest=digest,
                decision="allow",
                reason=type(exc).__name__,
                execution_status="failed",
            )
            return GatewayResult(
                "execution_failed",
                "allow",
                "downstream_execution_failed",
                False,
                digest,
            )

        self._record(
            execution_id=execution_id,
            event_type="execution_finished",
            principal=principal,
            tool_name=tool_name,
            digest=digest,
            decision="allow",
            reason="connector_returned",
            execution_status="executed",
        )
        return GatewayResult("executed", "allow", allow_reason, True, digest, output)

    def _record(
        self,
        *,
        execution_id: str,
        event_type: str,
        principal: AgentPrincipal,
        tool_name: str,
        digest: str,
        decision: str,
        reason: str,
        execution_status: str,
    ) -> None:
        self.evidence.append(
            execution_id=execution_id,
            event_type=event_type,
            principal_id=principal.subject,
            tool_name=tool_name,
            request_sha256=digest,
            policy_version=self.policy.version,
            decision=decision,
            reason=reason,
            execution_status=execution_status,
        )
