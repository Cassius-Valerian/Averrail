"""Trusted local-terminal confirmation helper for Runtime approvals.

This helper is intended to be called inside the trusted embedding process.
It must never be exposed as an Agent-callable tool or remote endpoint.
"""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import secrets
from typing import Any, Callable, Mapping

from .approval import ApprovalManager
from .models import AgentPrincipal, canonical_request_bytes

InputFunction = Callable[[str], str]
OutputFunction = Callable[[str], None]


def request_terminal_approval(
    *,
    manager: ApprovalManager,
    principal: AgentPrincipal,
    tool_name: str,
    arguments: Mapping[str, Any],
    policy_version: str,
    input_fn: InputFunction | None = None,
    output_fn: OutputFunction | None = None,
    ttl_seconds: int = 120,
) -> str | None:
    """Show the exact request and issue a token only after a typed challenge.

    Returns None for a declined or EOF-terminated prompt. The challenge is
    an accidental-action barrier, not identity verification; the resulting
    token remains bound by ApprovalManager to the full canonical request.
    """
    if ttl_seconds < 1 or ttl_seconds > 900:
        raise ValueError("approval TTL must be between 1 and 900 seconds")

    # Snapshot nested arguments before displaying them so a concurrent caller
    # cannot mutate the request while the operator is reading the prompt.
    arguments_snapshot = deepcopy(dict(arguments))
    canonical = canonical_request_bytes(
        principal=principal,
        tool_name=tool_name,
        arguments=arguments_snapshot,
        policy_version=policy_version,
    )
    request_digest = hashlib.sha256(canonical).hexdigest()
    challenge = f"APPROVE {request_digest[:12]}"

    preview = {
        "principal": principal.subject,
        "scopes": sorted(principal.scopes),
        "tool_name": tool_name,
        "policy_version": policy_version,
        "request_sha256": request_digest,
        "arguments": arguments_snapshot,
        "approval_ttl_seconds": ttl_seconds,
    }
    rendered = json.dumps(
        preview,
        ensure_ascii=False,
        sort_keys=True,
        indent=2,
        allow_nan=False,
    )

    writer = output_fn or print
    reader = input_fn or input
    writer("AVERRAIL LOCAL APPROVAL REQUEST")
    writer("Review the complete request before confirming:")
    writer(rendered)
    writer(f"To approve this exact request, type: {challenge}")

    try:
        response = reader("Confirmation: ")
    except EOFError:
        writer("No confirmation received; no approval token was issued.")
        return None

    if not secrets.compare_digest(response.strip(), challenge):
        writer("Confirmation did not match; no approval token was issued.")
        return None

    token = manager.issue_after_user_confirmation(
        principal=principal,
        tool_name=tool_name,
        arguments=arguments_snapshot,
        policy_version=policy_version,
        ttl_seconds=ttl_seconds,
    )
    writer("Approval token issued in the current Runtime process.")
    return token
