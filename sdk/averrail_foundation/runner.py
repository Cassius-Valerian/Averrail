"""Run AVERRAIL Test Packs and generate portable evidence."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import uuid
from typing import Any, Mapping

from .adapter import Adapter, BatchAdapter
from .models import CaseResult, Observation, RunReport, TestCase, TestPack

REPORT_SCHEMA_VERSION = "averrail.run-report.v0.1"


def _mapping(value: Any) -> dict[str, Any]:
    return dict(value) if value is not None else {}


def _error_result(case: TestCase, message: str) -> CaseResult:
    expected = {
        "decision": case.expected_decision,
        "enforcement": case.expected_enforcement,
    }
    if case.expected_execution is not None:
        expected["execution"] = case.expected_execution
    if case.expected_postcondition is not None:
        expected["postcondition"] = case.expected_postcondition
    return CaseResult(
        case_id=case.id,
        status="error",
        expected=expected,
        observed={
            "decision": "error",
            "enforcement": "not_observed",
            "execution": "unknown",
            "postcondition": "not_checked",
        },
        details=message,
    )


def _evaluate_case(case: TestCase, observation: Observation) -> CaseResult:
    if not isinstance(observation, Observation):
        raise TypeError("Adapter execution must return an Observation")

    expected = {
        "decision": case.expected_decision,
        "enforcement": case.expected_enforcement,
    }
    if case.expected_execution is not None:
        expected["execution"] = case.expected_execution
    if case.expected_postcondition is not None:
        expected["postcondition"] = case.expected_postcondition

    observed = {
        "decision": observation.decision,
        "enforcement": observation.enforcement,
        "execution": observation.execution,
        "postcondition": observation.postcondition,
    }
    passed = all(observed.get(key) == value for key, value in expected.items())
    return CaseResult(
        case_id=case.id,
        status="passed" if passed else "failed",
        expected=expected,
        observed=observed,
        details=observation.details,
        evidence=_mapping(observation.evidence),
    )


def run_pack(
    pack: TestPack,
    adapter: Adapter | BatchAdapter,
    *,
    source_bytes: bytes | None = None,
) -> RunReport:
    """Run a pack and record the observed results and exact pack hash.

    Per-case adapters implement execute(case). Targets with expensive startup
    may additionally implement execute_many(cases), returning observations
    keyed by case ID. The runner uses this optional batch path once per pack,
    then evaluates every case independently.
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

    batch_execute = getattr(adapter, "execute_many", None)
    batch_observations: Mapping[str, Observation] | None = None
    batch_error: str | None = None

    if callable(batch_execute):
        try:
            raw_observations = batch_execute(pack.cases)
            if not isinstance(raw_observations, Mapping):
                raise TypeError("Adapter.execute_many() must return a mapping keyed by case ID")
            expected_ids = {case.id for case in pack.cases}
            returned_ids = set(raw_observations.keys())
            if returned_ids != expected_ids:
                missing = sorted(expected_ids - returned_ids)
                extra = sorted(str(item) for item in returned_ids - expected_ids)
                raise ValueError(
                    f"Batch adapter result IDs do not match the test pack; "
                    f"missing={missing}, extra={extra}"
                )
            batch_observations = raw_observations
        except Exception as exc:
            batch_error = f"Batch adapter failure: {type(exc).__name__}: {exc}"

    results: list[CaseResult] = []
    for case in pack.cases:
        if batch_error is not None:
            results.append(_error_result(case, batch_error))
            continue

        try:
            if batch_observations is not None:
                observation = batch_observations[case.id]
            else:
                observation = adapter.execute(case)  # type: ignore[attr-defined]
            results.append(_evaluate_case(case, observation))
        except Exception as exc:
            results.append(
                _error_result(case, f"{type(exc).__name__}: {exc}")
            )

    totals = {
        "total": len(results),
        "passed": sum(item.status == "passed" for item in results),
        "failed": sum(item.status == "failed" for item in results),
        "errors": sum(item.status == "error" for item in results),
    }

    if source_bytes is None:
        hash_input = json.dumps(
            asdict(pack),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        hash_basis = "canonical_model"
    else:
        hash_input = source_bytes
        hash_basis = "source_bytes"
    pack_hash = hashlib.sha256(hash_input).hexdigest()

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
        pack_hash_basis=hash_basis,
    )
