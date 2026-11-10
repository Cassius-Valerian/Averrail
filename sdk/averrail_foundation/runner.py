"""Small synchronous runner shared by all AVERRAIL adapters."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import uuid
from typing import Any

from .adapter import Adapter
from .models import CaseResult, Observation, RunReport, TestPack

REPORT_SCHEMA_VERSION = "averrail.run-report.v0.1"


def _mapping(value: Any) -> dict[str, Any]:
    return dict(value) if value is not None else {}


def run_pack(
    pack: TestPack,
    adapter: Adapter,
    *,
    source_bytes: bytes | None = None,
) -> RunReport:
    """Run a pack against a matching adapter and produce portable evidence.

    This runner deliberately does not load plugins by name or execute code
    embedded in a pack. The caller supplies an already trusted adapter object.
    """
    descriptor = adapter.describe()
    if descriptor.id != pack.adapter_id:
        raise ValueError(
            f"Pack requires adapter '{pack.adapter_id}', got '{descriptor.id}'"
        )
    if descriptor.target_kind != pack.target_kind:
        raise ValueError(
            f"Pack targets '{pack.target_kind}', adapter supports '{descriptor.target_kind}'"
        )

    results: list[CaseResult] = []
    for case in pack.cases:
        expected = {
            "decision": case.expected_decision,
            "enforcement": case.expected_enforcement,
        }
        if case.expected_execution is not None:
            expected["execution"] = case.expected_execution
        if case.expected_postcondition is not None:
            expected["postcondition"] = case.expected_postcondition

        try:
            observation = adapter.execute(case)
            if not isinstance(observation, Observation):
                raise TypeError("Adapter.execute() must return an Observation")
            observed = {
                "decision": observation.decision,
                "enforcement": observation.enforcement,
                "execution": observation.execution,
                "postcondition": observation.postcondition,
            }
            passed = all(observed.get(key) == value for key, value in expected.items())
            results.append(
                CaseResult(
                    case_id=case.id,
                    status="passed" if passed else "failed",
                    expected=expected,
                    observed=observed,
                    details=observation.details,
                    evidence=_mapping(observation.evidence),
                )
            )
        except Exception as exc:  # Adapter failures are recorded as evidence.
            results.append(
                CaseResult(
                    case_id=case.id,
                    status="error",
                    expected=expected,
                    observed={
                        "decision": "error",
                        "enforcement": "not_observed",
                        "execution": "unknown",
                        "postcondition": "not_checked",
                    },
                    details=f"{type(exc).__name__}: {exc}",
                )
            )

    totals = {
        "total": len(results),
        "passed": sum(item.status == "passed" for item in results),
        "failed": sum(item.status == "failed" for item in results),
        "errors": sum(item.status == "error" for item in results),
    }
    if source_bytes is None:
        source_bytes = b""
    pack_hash = hashlib.sha256(source_bytes).hexdigest()

    return RunReport(
        schema_version=REPORT_SCHEMA_VERSION,
        run_id=str(uuid.uuid4()),
        recorded_at_utc=datetime.now(timezone.utc).isoformat(),
        pack={
            "id": pack.id,
            "version": pack.version,
            "title": pack.title,
            "target_kind": pack.target_kind,
            "case_count": len(pack.cases),
        },
        adapter={
            "id": descriptor.id,
            "version": descriptor.version,
            "target_kind": descriptor.target_kind,
            "display_name": descriptor.display_name,
        },
        summary=totals,
        results=tuple(results),
        pack_sha256=pack_hash,
    )
