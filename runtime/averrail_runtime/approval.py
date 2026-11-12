"""Request-bound, expiring, single-use local approval grants."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import secrets
import threading
import time
from typing import Any, Callable, Mapping

from .models import AgentPrincipal, canonical_request_bytes


@dataclass(slots=True)
class _ApprovalRecord:
    principal_id: str
    request_sha256: str
    policy_version: str
    expires_at: float
    consumed: bool = False


class ApprovalManager:
    """In-memory approval grants for one local Runtime process.

    The caller must invoke issue_after_user_confirmation only after a trusted
    local user interface or operator has actually confirmed the request.
    """

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._records: dict[str, _ApprovalRecord] = {}
        self._lock = threading.Lock()

    def issue_after_user_confirmation(
        self,
        *,
        principal: AgentPrincipal,
        tool_name: str,
        arguments: Mapping[str, Any],
        policy_version: str,
        ttl_seconds: int = 120,
    ) -> str:
        if ttl_seconds < 1 or ttl_seconds > 900:
            raise ValueError("approval TTL must be between 1 and 900 seconds")
        encoded = canonical_request_bytes(
            principal=principal,
            tool_name=tool_name,
            arguments=arguments,
            policy_version=policy_version,
        )
        digest = hashlib.sha256(encoded).hexdigest()
        token = secrets.token_urlsafe(32)
        record = _ApprovalRecord(
            principal_id=principal.subject,
            request_sha256=digest,
            policy_version=policy_version,
            expires_at=self._clock() + ttl_seconds,
        )
        with self._lock:
            self._records[token] = record
        return token

    def consume(
        self,
        token: str,
        *,
        principal: AgentPrincipal,
        tool_name: str,
        arguments: Mapping[str, Any],
        policy_version: str,
    ) -> bool:
        if not token:
            return False
        try:
            encoded = canonical_request_bytes(
                principal=principal,
                tool_name=tool_name,
                arguments=arguments,
                policy_version=policy_version,
            )
        except (TypeError, ValueError):
            return False
        digest = hashlib.sha256(encoded).hexdigest()
        with self._lock:
            record = self._records.get(token)
            if record is None or record.consumed:
                return False
            if self._clock() >= record.expires_at:
                record.consumed = True
                return False
            if (
                record.principal_id != principal.subject
                or record.policy_version != policy_version
                or not secrets.compare_digest(record.request_sha256, digest)
            ):
                return False
            record.consumed = True
            return True
