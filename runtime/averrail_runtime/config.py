"""Strict TOML loader for local AVERRAIL Runtime policy configuration."""

from __future__ import annotations

from pathlib import Path
import tomllib
from typing import Any

from .policy import PolicyEngine
from .models import ToolRule


class PolicyConfigError(ValueError):
    """Raised when a local Runtime policy file is invalid or ambiguous."""


_ALLOWED_ROOT_KEYS = {"runtime", "tools"}
_ALLOWED_RUNTIME_KEYS = {"version", "max_argument_bytes"}
_ALLOWED_TOOL_KEYS = {
    "tool_name",
    "required_scopes",
    "allowed_principals",
    "approval_required",
    "enabled",
}


def _object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PolicyConfigError(f"{label} must be a TOML table")
    return value


def _string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PolicyConfigError(f"{label} must be a non-empty string")
    return value.strip()


def _string_set(value: Any, label: str) -> frozenset[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise PolicyConfigError(f"{label} must be an array of non-empty strings")
    if len(set(value)) != len(value):
        raise PolicyConfigError(f"{label} must not contain duplicates")
    return frozenset(item.strip() for item in value)


def load_policy_config(path: str | Path) -> PolicyEngine:
    """Load an exact, deny-by-default policy from a local TOML file.

    Supported shape:

        [runtime]
        version = "local-policy-v1"
        max_argument_bytes = 65536

        [[tools]]
        tool_name = "example.read"
        required_scopes = ["example:read"]
        allowed_principals = ["sample-agent"]
        approval_required = false
        enabled = true

    Unknown keys and implicit type coercions are rejected so an operator's
    policy cannot silently change meaning after a typo.
    """
    config_path = Path(path).expanduser()
    try:
        with config_path.open("rb") as handle:
            document = tomllib.load(handle)
    except FileNotFoundError as exc:
        raise PolicyConfigError(f"policy file does not exist: {config_path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise PolicyConfigError(f"invalid TOML in {config_path}: {exc}") from exc
    except OSError as exc:
        raise PolicyConfigError(f"cannot read policy file {config_path}: {exc}") from exc

    unknown_root = set(document) - _ALLOWED_ROOT_KEYS
    if unknown_root:
        raise PolicyConfigError(f"unknown top-level key(s): {', '.join(sorted(unknown_root))}")

    runtime = _object(document.get("runtime", {}), "[runtime]")
    unknown_runtime = set(runtime) - _ALLOWED_RUNTIME_KEYS
    if unknown_runtime:
        raise PolicyConfigError(f"unknown [runtime] key(s): {', '.join(sorted(unknown_runtime))}")

    version = _string(runtime.get("version", "local-policy-v1"), "[runtime].version")
    max_bytes = runtime.get("max_argument_bytes", 65_536)
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise PolicyConfigError("[runtime].max_argument_bytes must be a positive integer")

    tools_data = document.get("tools")
    if not isinstance(tools_data, list) or not tools_data:
        raise PolicyConfigError("at least one [[tools]] table is required")

    rules: list[ToolRule] = []
    seen_names: set[str] = set()
    for index, raw_rule in enumerate(tools_data):
        label = f"[[tools]] entry {index + 1}"
        item = _object(raw_rule, label)
        unknown_tool = set(item) - _ALLOWED_TOOL_KEYS
        if unknown_tool:
            raise PolicyConfigError(f"{label} has unknown key(s): {', '.join(sorted(unknown_tool))}")

        tool_name = _string(item.get("tool_name"), f"{label}.tool_name")
        if tool_name in seen_names:
            raise PolicyConfigError(f"duplicate tool_name: {tool_name}")
        seen_names.add(tool_name)

        required_scopes = _string_set(item.get("required_scopes", []), f"{label}.required_scopes")
        raw_principals = item.get("allowed_principals")
        allowed_principals = None if raw_principals is None else _string_set(
            raw_principals, f"{label}.allowed_principals"
        )
        approval_required = item.get("approval_required", False)
        enabled = item.get("enabled", True)
        if not isinstance(approval_required, bool):
            raise PolicyConfigError(f"{label}.approval_required must be a boolean")
        if not isinstance(enabled, bool):
            raise PolicyConfigError(f"{label}.enabled must be a boolean")

        try:
            rules.append(
                ToolRule(
                    tool_name=tool_name,
                    required_scopes=required_scopes,
                    allowed_principals=allowed_principals,
                    approval_required=approval_required,
                    enabled=enabled,
                )
            )
        except ValueError as exc:
            raise PolicyConfigError(f"{label}: {exc}") from exc

    try:
        return PolicyEngine(
            version=version,
            rules=rules,
            max_argument_bytes=max_bytes,
        )
    except ValueError as exc:
        raise PolicyConfigError(str(exc)) from exc
