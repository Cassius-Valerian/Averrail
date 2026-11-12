"""Load and validate declarative AVERRAIL test packs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .models import AuthorizationRequest, TestCase, TestPack

SCHEMA_VERSION = "averrail.test-pack.v0.1"
_ALLOWED_DECISIONS = {"allow", "deny"}
_ALLOWED_ENFORCEMENT = {"allowed", "blocked"}
_ALLOWED_EXECUTION = {"executed", "not_executed"}
_ALLOWED_POSTCONDITIONS = {"passed", "failed"}


class PackValidationError(ValueError):
    """Raised when a test pack does not satisfy the v0.1 contract."""


def _required_string(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PackValidationError(f"'{field_name}' must be a non-empty string")
    return value


def _reject_unknown_keys(
    value: Mapping[str, Any],
    allowed: set[str],
    field_name: str,
) -> None:
    unknown = set(value) - allowed
    if unknown:
        names = ", ".join(sorted(str(item) for item in unknown))
        raise PackValidationError(f"{field_name} contains unsupported field(s): {names}")


def validate_pack(data: Mapping[str, Any]) -> TestPack:
    """Validate a mapping and convert it into immutable SDK models."""
    if not isinstance(data, Mapping):
        raise PackValidationError("Test pack root must be a JSON object")
    _reject_unknown_keys(
        data,
        {"schema_version", "id", "version", "title", "target_kind", "adapter_id", "cases"},
        "test pack",
    )

    schema_version = _required_string(data.get("schema_version"), "schema_version")
    if schema_version != SCHEMA_VERSION:
        raise PackValidationError(
            f"Unsupported schema_version '{schema_version}'. Expected '{SCHEMA_VERSION}'."
        )

    pack_id = _required_string(data.get("id"), "id")
    version = _required_string(data.get("version"), "version")
    title = _required_string(data.get("title"), "title")
    target_kind = _required_string(data.get("target_kind"), "target_kind")
    adapter_id = _required_string(data.get("adapter_id"), "adapter_id")

    raw_cases = data.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise PackValidationError("'cases' must be a non-empty array")

    cases: list[TestCase] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(raw_cases):
        prefix = f"cases[{index}]"
        if not isinstance(raw, Mapping):
            raise PackValidationError(f"{prefix} must be an object")
        _reject_unknown_keys(raw, {"id", "description", "request", "expected"}, prefix)

        case_id = _required_string(raw.get("id"), f"{prefix}.id")
        if case_id in seen_ids:
            raise PackValidationError(f"Duplicate test case id '{case_id}'")
        seen_ids.add(case_id)

        description = _required_string(raw.get("description"), f"{prefix}.description")
        request = raw.get("request")
        if not isinstance(request, Mapping):
            raise PackValidationError(f"{prefix}.request must be an object")
        _reject_unknown_keys(
            request,
            {"principal", "action", "resource", "context"},
            f"{prefix}.request",
        )

        context = request.get("context", {})
        if not isinstance(context, Mapping):
            raise PackValidationError(f"{prefix}.request.context must be an object")

        authorization_request = AuthorizationRequest(
            principal=_required_string(request.get("principal"), f"{prefix}.request.principal"),
            action=_required_string(request.get("action"), f"{prefix}.request.action"),
            resource=_required_string(request.get("resource"), f"{prefix}.request.resource"),
            context=dict(context),
        )

        expected = raw.get("expected")
        if not isinstance(expected, Mapping):
            raise PackValidationError(f"{prefix}.expected must be an object")
        _reject_unknown_keys(
            expected,
            {"decision", "enforcement", "execution", "postcondition"},
            f"{prefix}.expected",
        )
        decision = expected.get("decision")
        enforcement = expected.get("enforcement")
        if decision not in _ALLOWED_DECISIONS:
            raise PackValidationError(
                f"{prefix}.expected.decision must be 'allow' or 'deny'"
            )
        if enforcement not in _ALLOWED_ENFORCEMENT:
            raise PackValidationError(
                f"{prefix}.expected.enforcement must be 'allowed' or 'blocked'"
            )
        # Decision and enforcement are separate observations. A policy may allow
        # while a downstream guard blocks, or a deny may fail to stop execution.
        # The pack must be able to assert either dimension independently.

        execution = expected.get("execution")
        if execution is not None and execution not in _ALLOWED_EXECUTION:
            raise PackValidationError(
                f"{prefix}.expected.execution must be 'executed' or 'not_executed'"
            )
        postcondition = expected.get("postcondition")
        if postcondition is not None and postcondition not in _ALLOWED_POSTCONDITIONS:
            raise PackValidationError(
                f"{prefix}.expected.postcondition must be 'passed' or 'failed'"
            )

        cases.append(
            TestCase(
                id=case_id,
                description=description,
                request=authorization_request,
                expected_decision=decision,
                expected_enforcement=enforcement,
                expected_execution=execution,
                expected_postcondition=postcondition,
            )
        )

    return TestPack(
        schema_version=schema_version,
        id=pack_id,
        version=version,
        title=title,
        target_kind=target_kind,
        adapter_id=adapter_id,
        cases=tuple(cases),
    )


def load_pack(path: str | Path) -> tuple[TestPack, bytes]:
    """Read a UTF-8 JSON test pack and return the model plus exact source bytes."""
    source_path = Path(path)
    try:
        raw_bytes = source_path.read_bytes()
    except OSError as exc:
        raise PackValidationError(f"Cannot read test pack '{source_path}': {exc}") from exc

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PackValidationError(f"Test pack is not valid UTF-8 JSON: {exc}") from exc

    return validate_pack(data), raw_bytes
