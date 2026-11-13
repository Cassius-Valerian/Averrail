"""Export Foundation run reports as versioned unified evidence envelopes."""

from __future__ import annotations

import uuid
from typing import Any

from .models import RunReport, TestPack

EVIDENCE_ENVELOPE_VERSION = "averrail.evidence-envelope.v0.1"
_ENVELOPE_NAMESPACE = uuid.UUID("6f9b8d7a-4bb0-4f95-b3d6-12a7ad17b0b1")


def to_evidence_envelopes(
    report: RunReport,
    pack: TestPack,
) -> list[dict[str, Any]]:
    """Convert each case result into one portable, normalized evidence record.

    Request context is deliberately excluded: it may contain fixture credentials,
    tokens, or other adapter-specific values. The exact Test Pack hash and adapter
    identity are retained as provenance instead.
    """
    if report.pack.get("id") != pack.id:
        raise ValueError("Run report and Test Pack IDs do not match")
    if report.pack.get("version") != pack.version:
        raise ValueError("Run report and Test Pack versions do not match")

    cases = {case.id: case for case in pack.cases}
    result_ids = [result.case_id for result in report.results]
    if set(result_ids) != set(cases) or len(result_ids) != len(cases):
        raise ValueError("Run report results do not match the Test Pack case IDs")

    envelopes: list[dict[str, Any]] = []
    for result in report.results:
        case = cases[result.case_id]
        observed = {
            "decision": result.observed.get("decision", "error"),
            "enforcement": result.observed.get("enforcement", "not_observed"),
            "execution": result.observed.get("execution", "unknown"),
            "postcondition": result.observed.get("postcondition", "not_checked"),
        }
        record_id = str(
            uuid.uuid5(
                _ENVELOPE_NAMESPACE,
                f"{report.run_id}:{result.case_id}",
            )
        )
        envelope: dict[str, Any] = {
            "schema_version": EVIDENCE_ENVELOPE_VERSION,
            "record_id": record_id,
            "record_type": "conformance_case",
            "occurred_at_utc": report.recorded_at_utc,
            "source": {
                "system": "averrail_foundation",
                "component": "runner",
                "version": report.schema_version,
                "record_id": report.run_id,
            },
            "correlation": {
                "id": report.run_id,
                "run_id": report.run_id,
                "case_id": result.case_id,
            },
            "subject": {
                "principal_id": case.request.principal,
            },
            "target": {
                "kind": pack.target_kind,
                "id": case.request.resource,
                "action": case.request.action,
                "version": pack.version,
            },
            "observations": observed,
            "expectations": dict(result.expected),
            "assessment": {
                "status": result.status,
            },
            "provenance": {
                "producer": {
                    "id": str(report.adapter.get("id", "unknown")),
                    "version": str(report.adapter.get("version", "unknown")),
                },
                "artifact": {
                    "kind": "test_pack",
                    "id": pack.id,
                    "version": pack.version,
                    "sha256": report.pack_sha256,
                    "hash_basis": report.pack_hash_basis,
                },
            },
            "details": result.details,
            "evidence": dict(result.evidence),
        }
        envelopes.append(envelope)
    return envelopes
