#!/usr/bin/env python3
"""Validate an AVERRAIL Task Manifest v0.1 using only the Python standard library."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

TASK_ID = re.compile(r"^task_[a-z0-9]{8,32}$")
IDENTITY_REF = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9:_./-]{2,127}$")
CAPABILITY = re.compile(r"^[a-z][a-z0-9]*(\.[a-z][a-z0-9_-]*)+$")
SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
EVIDENCE = {
    "acceptance", "execution_log", "permission_decision",
    "result_summary", "postcondition",
}


class ManifestError(ValueError):
    """Raised when a task manifest violates the v0.1 contract."""


def require_object(value: Any, name: str, required: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ManifestError(f"{name} must be an object")
    missing = required - value.keys()
    extra = value.keys() - required
    if missing:
        raise ManifestError(f"{name} missing fields: {', '.join(sorted(missing))}")
    if extra:
        raise ManifestError(f"{name} has unsupported fields: {', '.join(sorted(extra))}")
    return value


def parse_timestamp(value: Any, name: str) -> datetime:
    if not isinstance(value, str):
        raise ManifestError(f"{name} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ManifestError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ManifestError(f"{name} must include a timezone")
    return parsed


def validate_manifest(data: Any) -> dict[str, Any]:
    top = require_object(data, "manifest", {
        "protocol_version", "task_id", "created_at", "expires_at",
        "requester", "provider", "capability", "input",
        "authorization", "delegation", "evidence_required",
    })

    if top["protocol_version"] != "0.1.0":
        raise ManifestError("protocol_version must be '0.1.0'")
    if not isinstance(top["task_id"], str) or not TASK_ID.fullmatch(top["task_id"]):
        raise ManifestError("task_id has an invalid format")

    created = parse_timestamp(top["created_at"], "created_at")
    expires = parse_timestamp(top["expires_at"], "expires_at")
    if expires <= created:
        raise ManifestError("expires_at must be later than created_at")

    parties = []
    for name in ("requester", "provider"):
        party = require_object(top[name], name, {"identity_ref", "role"})
        identity = party["identity_ref"]
        if not isinstance(identity, str) or not IDENTITY_REF.fullmatch(identity):
            raise ManifestError(f"{name}.identity_ref has an invalid format")
        if party["role"] not in {"agent", "human", "organization"}:
            raise ManifestError(f"{name}.role is unsupported")
        parties.append(identity)
    if parties[0] == parties[1]:
        raise ManifestError("requester and provider must be different identities")

    capability = require_object(top["capability"], "capability", {"name", "version"})
    if not isinstance(capability["name"], str) or not CAPABILITY.fullmatch(capability["name"]):
        raise ManifestError("capability.name has an invalid format")
    if not isinstance(capability["version"], str) or not SEMVER.fullmatch(capability["version"]):
        raise ManifestError("capability.version must use numeric semantic versioning")

    input_data = require_object(top["input"], "input", {"content_type", "payload"})
    if input_data["content_type"] != "application/json":
        raise ManifestError("input.content_type must be application/json")
    if not isinstance(input_data["payload"], dict):
        raise ManifestError("input.payload must be an object")

    auth = require_object(top["authorization"], "authorization", {
        "allowed_tools", "allowed_resources", "max_invocations",
    })
    for field, maximum in (("allowed_tools", 30), ("allowed_resources", 30)):
        values = auth[field]
        if not isinstance(values, list) or len(values) > maximum:
            raise ManifestError(f"authorization.{field} must be an array of at most {maximum} items")
        if any(not isinstance(item, str) or not item or len(item) > (100 if field == "allowed_tools" else 200) for item in values):
            raise ManifestError(f"authorization.{field} contains an invalid item")
        if len(values) != len(set(values)):
            raise ManifestError(f"authorization.{field} must not contain duplicates")
    calls = auth["max_invocations"]
    if isinstance(calls, bool) or not isinstance(calls, int) or not 1 <= calls <= 1000:
        raise ManifestError("authorization.max_invocations must be an integer from 1 to 1000")

    delegation = require_object(top["delegation"], "delegation", {"parent_task_id", "chain"})
    parent = delegation["parent_task_id"]
    if parent is not None and (not isinstance(parent, str) or not TASK_ID.fullmatch(parent)):
        raise ManifestError("delegation.parent_task_id has an invalid format")
    if parent == top["task_id"]:
        raise ManifestError("a task cannot be its own parent")
    chain = delegation["chain"]
    if not isinstance(chain, list) or len(chain) > 8:
        raise ManifestError("delegation.chain must be an array of at most 8 identities")
    if any(not isinstance(item, str) or not IDENTITY_REF.fullmatch(item) for item in chain):
        raise ManifestError("delegation.chain contains an invalid identity reference")
    if len(chain) != len(set(chain)):
        raise ManifestError("delegation.chain must not contain duplicates")

    evidence = top["evidence_required"]
    if not isinstance(evidence, list) or not 1 <= len(evidence) <= 5:
        raise ManifestError("evidence_required must contain 1 to 5 items")
    if any(item not in EVIDENCE for item in evidence):
        raise ManifestError("evidence_required contains an unsupported evidence type")
    if len(evidence) != len(set(evidence)):
        raise ManifestError("evidence_required must not contain duplicates")

    return {
        "valid": True,
        "protocol_version": "0.1.0",
        "task_id": top["task_id"],
        "requester": parties[0],
        "provider": parties[1],
        "capability": capability["name"],
        "expires_at": expires.isoformat(),
        "permission_scope": {
            "allowed_tools": len(auth["allowed_tools"]),
            "allowed_resources": len(auth["allowed_resources"]),
            "max_invocations": calls,
        },
        "delegation_depth": len(chain),
        "evidence_required": evidence,
        "limitations": [
            "Validation checks manifest structure only.",
            "Identity references are not authenticated.",
            "A valid manifest does not constitute provider acceptance or authorize execution.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an AVERRAIL Task Manifest v0.1.")
    parser.add_argument("manifest", help="Path to a JSON manifest.")
    args = parser.parse_args()
    try:
        data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        result = validate_manifest(data)
    except (OSError, json.JSONDecodeError, ManifestError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
