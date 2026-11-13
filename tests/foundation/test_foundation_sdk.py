from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from averrail_foundation import (
    AdapterDescriptor,
    Observation,
    PackValidationError,
    load_pack,
    run_pack,
    to_evidence_envelopes,
    validate_pack,
)
from averrail_foundation.cli import main as foundation_cli_main

VALID_PACK = {
    "schema_version": "averrail.test-pack.v0.1",
    "id": "example.allow-deny",
    "version": "0.1.0",
    "title": "Example permission boundary",
    "target_kind": "example.authorization-boundary",
    "adapter_id": "example.adapter",
    "cases": [
        {
            "id": "allow-read",
            "description": "Allow a permitted read.",
            "request": {
                "principal": "agent-a",
                "action": "read",
                "resource": "records",
                "context": {},
            },
            "expected": {
                "decision": "allow",
                "enforcement": "allowed",
                "execution": "executed",
            },
        },
        {
            "id": "deny-delete",
            "description": "Block an unpermitted delete.",
            "request": {
                "principal": "agent-a",
                "action": "delete",
                "resource": "records",
                "context": {},
            },
            "expected": {
                "decision": "deny",
                "enforcement": "blocked",
                "execution": "not_executed",
            },
        },
    ],
}


class ExampleAdapter:
    def describe(self):
        return AdapterDescriptor(
            id="example.adapter",
            version="0.1.0",
            target_kind="example.authorization-boundary",
            display_name="Example test adapter",
            description="Test double used only by unit tests.",
        )

    def execute(self, case):
        if case.request.action == "read":
            return Observation(
                decision="allow",
                enforcement="allowed",
                execution="executed",
                details="Unit-test adapter allowed read.",
            )
        return Observation(
            decision="deny",
            enforcement="blocked",
            execution="not_executed",
            details="Unit-test adapter blocked delete.",
        )


class FoundationSDKTests(unittest.TestCase):
    def test_valid_pack_loads_into_immutable_models(self):
        pack = validate_pack(VALID_PACK)
        self.assertEqual(pack.id, "example.allow-deny")
        self.assertEqual(len(pack.cases), 2)
        self.assertEqual(pack.cases[0].request.principal, "agent-a")

    def test_duplicate_case_ids_are_rejected(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["cases"][1]["id"] = data["cases"][0]["id"]
        with self.assertRaises(PackValidationError):
            validate_pack(data)

    def test_decision_and_enforcement_expectations_are_independent(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["cases"][0]["expected"]["enforcement"] = "blocked"
        pack = validate_pack(data)
        self.assertEqual(pack.cases[0].expected_decision, "allow")
        self.assertEqual(pack.cases[0].expected_enforcement, "blocked")

    def test_runner_detects_policy_allow_that_enforcement_blocks(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["cases"][0]["expected"]["enforcement"] = "blocked"
        pack = validate_pack(data)
        report = run_pack(pack, ExampleAdapter())
        self.assertEqual(report.results[0].observed["decision"], "allow")
        self.assertEqual(report.results[0].observed["enforcement"], "allowed")
        self.assertEqual(report.results[0].status, "failed")

    def test_wrong_schema_version_is_rejected(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["schema_version"] = "averrail.test-pack.v9"
        with self.assertRaises(PackValidationError):
            validate_pack(data)

    def test_invalid_execution_expectation_is_rejected(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["cases"][0]["expected"]["execution"] = "maybe"
        with self.assertRaises(PackValidationError):
            validate_pack(data)

    def test_load_pack_preserves_exact_source_hash_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pack.json"
            source = json.dumps(VALID_PACK).encode("utf-8")
            path.write_bytes(source)
            pack, raw_bytes = load_pack(path)
        self.assertEqual(pack.id, VALID_PACK["id"])
        self.assertEqual(raw_bytes, source)

    def test_runner_produces_passed_evidence_and_source_hash(self):
        pack = validate_pack(VALID_PACK)
        report = run_pack(pack, ExampleAdapter(), source_bytes=b"exact-pack")
        self.assertEqual(report.summary["passed"], 2)
        self.assertEqual(report.summary["failed"], 0)
        self.assertEqual(
            report.pack_sha256,
            hashlib.sha256(b"exact-pack").hexdigest(),
        )
        self.assertEqual(report.pack_hash_basis, "source_bytes")
        self.assertEqual(report.results[1].expected["execution"], "not_executed")
        self.assertIn("results", report.to_dict())

    def test_runner_hashes_canonical_model_when_source_is_not_supplied(self):
        pack = validate_pack(VALID_PACK)
        report = run_pack(pack, ExampleAdapter())
        self.assertEqual(report.pack_hash_basis, "canonical_model")
        self.assertEqual(len(report.pack_sha256), 64)

    def test_runner_fails_if_denied_action_was_executed(self):
        class UnsafeObservationAdapter(ExampleAdapter):
            def execute(self, case):
                if case.request.action == "delete":
                    return Observation(
                        decision="deny",
                        enforcement="blocked",
                        execution="executed",
                        details="The protected operation unexpectedly occurred.",
                    )
                return super().execute(case)

        pack = validate_pack(VALID_PACK)
        report = run_pack(pack, UnsafeObservationAdapter())
        self.assertEqual(report.results[1].status, "failed")


    def test_schema_does_not_force_decision_to_match_enforcement(self):
        schema_path = Path(__file__).resolve().parents[2] / "schemas" / "test-pack-v0.1.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        expected_schema = schema["properties"]["cases"]["items"]["properties"]["expected"]
        self.assertNotIn("allOf", expected_schema)

    def test_foundation_results_export_to_normalized_evidence_envelopes(self):
        pack = validate_pack(VALID_PACK)
        report = run_pack(pack, ExampleAdapter(), source_bytes=b"exact-pack")
        envelopes = to_evidence_envelopes(report, pack)

        self.assertEqual(len(envelopes), 2)
        allowed, denied = envelopes
        self.assertEqual(allowed["schema_version"], "averrail.evidence-envelope.v0.1")
        self.assertEqual(allowed["record_type"], "conformance_case")
        self.assertEqual(allowed["subject"]["principal_id"], "agent-a")
        self.assertEqual(allowed["target"]["id"], "records")
        self.assertEqual(allowed["target"]["action"], "read")
        self.assertEqual(allowed["observations"]["execution"], "executed")
        self.assertEqual(allowed["assessment"]["status"], "passed")
        self.assertEqual(
            allowed["provenance"]["artifact"]["sha256"],
            hashlib.sha256(b"exact-pack").hexdigest(),
        )
        self.assertEqual(denied["observations"]["execution"], "not_executed")
        self.assertEqual(denied["expectations"]["decision"], "deny")
        self.assertNotIn("context", denied)

    def test_foundation_cli_can_write_envelopes_next_to_legacy_report(self):
        with tempfile.TemporaryDirectory() as directory:
            pack_path = Path(directory) / "pack.json"
            report_path = Path(directory) / "run-report.json"
            envelope_path = Path(directory) / "evidence.json"
            pack_path.write_text(json.dumps(VALID_PACK), encoding="utf-8")

            with patch("averrail_foundation.cli._load_trusted_adapter", return_value=ExampleAdapter()):
                exit_code = foundation_cli_main([
                    "run",
                    str(pack_path),
                    "--adapter",
                    "example.adapter:ExampleAdapter",
                    "--output",
                    str(report_path),
                    "--evidence-output",
                    str(envelope_path),
                ])

            self.assertEqual(exit_code, 0)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            envelopes = json.loads(envelope_path.read_text(encoding="utf-8"))
            self.assertEqual(report["schema_version"], "averrail.run-report.v0.1")
            self.assertEqual(len(envelopes), 2)
            self.assertEqual(envelopes[0]["record_type"], "conformance_case")

    def test_unified_evidence_schema_defines_two_record_types_and_shared_observations(self):
        schema_path = Path(__file__).resolve().parents[2] / "schemas" / "evidence-envelope-v0.1.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(
            schema["properties"]["record_type"]["enum"],
            ["conformance_case", "runtime_event"],
        )
        self.assertEqual(
            set(schema["properties"]["observations"]["required"]),
            {"decision", "enforcement", "execution", "postcondition"},
        )
        self.assertIn("execution_id", schema["properties"]["correlation"]["properties"])

    def test_envelope_export_rejects_a_report_from_another_pack(self):
        pack = validate_pack(VALID_PACK)
        report = run_pack(pack, ExampleAdapter())
        other = validate_pack({**VALID_PACK, "id": "different.pack"})
        with self.assertRaises(ValueError):
            to_evidence_envelopes(report, other)

    def test_batch_adapter_executes_pack_once_and_evaluates_each_case(self):
        class BatchExampleAdapter:
            def __init__(self):
                self.calls = 0

            def describe(self):
                return AdapterDescriptor(
                    id="example.adapter",
                    version="0.1.0",
                    target_kind="example.authorization-boundary",
                    display_name="Batch example adapter",
                    description="Returns deterministic observations for the test.",
                )

            def execute_many(self, cases):
                self.calls += 1
                return {
                    case.id: (
                        Observation(
                            decision="allow",
                            enforcement="allowed",
                            execution="executed",
                        )
                        if case.request.action == "read"
                        else Observation(
                            decision="deny",
                            enforcement="blocked",
                            execution="not_executed",
                        )
                    )
                    for case in cases
                }

        adapter = BatchExampleAdapter()
        report = run_pack(validate_pack(VALID_PACK), adapter)

        self.assertEqual(adapter.calls, 1)
        self.assertEqual(report.summary, {"total": 2, "passed": 2, "failed": 0, "errors": 0})

    def test_batch_adapter_missing_case_results_are_recorded_as_errors(self):
        class IncompleteBatchAdapter:
            def describe(self):
                return AdapterDescriptor(
                    id="example.adapter",
                    version="0.1.0",
                    target_kind="example.authorization-boundary",
                    display_name="Incomplete batch adapter",
                    description="Intentionally omits one test result.",
                )

            def execute_many(self, cases):
                return {
                    cases[0].id: Observation(
                        decision="allow",
                        enforcement="allowed",
                    )
                }

        report = run_pack(validate_pack(VALID_PACK), IncompleteBatchAdapter())
        self.assertEqual(report.summary["total"], 2)
        self.assertEqual(report.summary["errors"], 2)
        self.assertTrue(all(row.status == "error" for row in report.results))

    def test_unknown_fields_are_rejected(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["cases"][0]["expected"]["surprise"] = True
        with self.assertRaises(PackValidationError):
            validate_pack(data)

    def test_wrong_adapter_is_rejected_before_execution(self):
        class WrongAdapter(ExampleAdapter):
            def describe(self):
                descriptor = super().describe()
                return AdapterDescriptor(
                    id="other.adapter",
                    version=descriptor.version,
                    target_kind=descriptor.target_kind,
                    display_name=descriptor.display_name,
                    description="Wrong adapter",
                )

        pack = validate_pack(VALID_PACK)
        with self.assertRaises(ValueError):
            run_pack(pack, WrongAdapter())


if __name__ == "__main__":
    unittest.main()
