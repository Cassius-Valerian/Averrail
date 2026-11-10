from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from averrail_foundation import (
    AdapterDescriptor,
    Observation,
    PackValidationError,
    load_pack,
    run_pack,
    validate_pack,
)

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
            "expected": {"decision": "allow", "enforcement": "allowed"},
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
            "expected": {"decision": "deny", "enforcement": "blocked"},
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

    def test_inconsistent_expected_decision_is_rejected(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["cases"][0]["expected"]["enforcement"] = "blocked"
        with self.assertRaises(PackValidationError):
            validate_pack(data)

    def test_wrong_schema_version_is_rejected(self):
        data = json.loads(json.dumps(VALID_PACK))
        data["schema_version"] = "averrail.test-pack.v9"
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

    def test_runner_produces_passed_evidence(self):
        pack = validate_pack(VALID_PACK)
        report = run_pack(pack, ExampleAdapter(), source_bytes=b"exact-pack")
        self.assertEqual(report.summary["passed"], 2)
        self.assertEqual(report.summary["failed"], 0)
        self.assertEqual(report.pack_sha256, "b6c8c4e5f72e7a8b5e9e8c7f0f6b15b3d5e26b6b8a3d1e3d2a0e6d8b8e5e4a21"[:64])
        self.assertIn("results", report.to_dict())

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
