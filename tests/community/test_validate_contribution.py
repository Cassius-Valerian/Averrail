from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_contribution import validate_record


def valid_record() -> dict:
    return {
        "schema_version": "averrail.contribution-attestation.v0.1",
        "id": "avc-0123456789abcdef",
        "contributor": {
            "github_handle": "example-builder",
            "profile_url": "https://github.com/example-builder"
        },
        "contribution": {
            "category": "test_pack",
            "title": "Add a reproducible MCP boundary test",
            "summary": "Adds one deterministic test case and documents the exact local command and expected result.",
            "contribution_types": ["created", "tested"],
            "repository": "example/project",
            "artifact_path": "tests/mcp/test_boundary.py",
            "commit_sha": "a" * 40
        },
        "evidence": [
            {
                "kind": "pull_request",
                "url": "https://github.com/example/project/pull/12",
                "description": "Pull request containing the test and its review discussion."
            },
            {
                "kind": "test_report",
                "url": "https://github.com/example/project/actions/runs/123",
                "description": "CI report showing the test command completed successfully."
            }
        ],
        "verification": {"status": "submitted"}
    }


class ContributionValidationTests(unittest.TestCase):
    def test_accepts_valid_submitted_record(self) -> None:
        self.assertEqual(validate_record(valid_record()), [])

    def test_rejects_invalid_category(self) -> None:
        record = valid_record()
        record["contribution"]["category"] = "line_count"
        self.assertTrue(any("category" in error for error in validate_record(record)))

    def test_rejects_path_traversal(self) -> None:
        record = valid_record()
        record["contribution"]["artifact_path"] = "../secrets.txt"
        self.assertTrue(any("safe repository-relative path" in error for error in validate_record(record)))

    def test_rejects_unverified_adoption_claim(self) -> None:
        record = valid_record()
        record["contribution"]["contribution_types"].append("adopted")
        self.assertTrue(any("independent_adoption evidence" in error for error in validate_record(record)))

    def test_adoption_requires_separate_project_evidence(self) -> None:
        record = valid_record()
        record["contribution"]["contribution_types"].append("adopted")
        record["evidence"].append({
            "kind": "independent_adoption",
            "url": "https://github.com/other/project/blob/main/README.md",
            "description": "Independent project documents the integration in its setup guide.",
            "independent_project": "other/project",
            "independent_project_url": "https://github.com/other/project"
        })
        self.assertEqual(validate_record(record), [])

    def test_verified_record_requires_review_metadata(self) -> None:
        record = valid_record()
        record["verification"] = {"status": "verified"}
        self.assertTrue(any("reviewed_by" in error for error in validate_record(record)))

    def test_accepts_verified_record_with_review_evidence(self) -> None:
        record = valid_record()
        record["verification"] = {
            "status": "verified",
            "reviewed_by": "maintainer",
            "reviewed_at": "2026-11-11T12:00:00Z",
            "review_url": "https://github.com/example/project/pull/12",
            "checks": ["Reproduced the test in CI", "Reviewed the exact target boundary"]
        }
        self.assertEqual(validate_record(record), [])

    def test_rejects_extra_top_level_reward_fields(self) -> None:
        record = valid_record()
        record["token_balance"] = 1000
        self.assertTrue(any("unsupported top-level fields" in error for error in validate_record(record)))

    def test_rejects_http_evidence_url(self) -> None:
        record = valid_record()
        record["evidence"][0]["url"] = "http://example.com/pr"
        self.assertTrue(any("HTTPS URL" in error for error in validate_record(record)))

    def test_cli_accepts_empty_registry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "validate_contribution.py"), directory],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("No contribution records found", result.stdout)

    def test_cli_rejects_duplicate_attestation_ids(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("one.json", "two.json"):
                (root / name).write_text(json.dumps(valid_record()), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "validate_contribution.py"), directory],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("duplicate attestation id", result.stderr)


if __name__ == "__main__":
    unittest.main()
