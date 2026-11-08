import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REPORT_SCRIPT = REPO_ROOT / "scripts" / "write_run_report.py"


class RunReportTests(unittest.TestCase):
    def run_report(self, root, junit_text, exit_code=0, scenario=None):
        root = Path(root)
        junit_path = root / "run.junit.xml"
        output_path = root / "run.json"
        junit_path.write_text(junit_text, encoding="utf-8")

        command = [
            sys.executable,
            str(REPORT_SCRIPT),
            "--junit", str(junit_path),
            "--output", str(output_path),
            "--upstream-ref", "v1.3.0",
            "--upstream-commit", "a" * 40,
            "--averrail-commit", "b" * 40,
            "--foundry-version", "forge Version: 1.9.0",
            "--exit-code", str(exit_code),
            "--started-at", "2026-11-08T00:00:00Z",
            "--finished-at", "2026-11-08T00:00:05Z",
        ]
        if scenario is not None:
            scenario_path = root / "scenarios.json"
            scenario_path.write_text(
                json.dumps(scenario, indent=2) + "\n",
                encoding="utf-8",
            )
            command.extend([
                "--scenario-file", str(scenario_path),
                "--scenario-name", "team-scenarios.json",
            ])

        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
        report = json.loads(output_path.read_text(encoding="utf-8"))
        return completed, report

    def test_baseline_report_passes_without_scenario_config(self):
        with tempfile.TemporaryDirectory() as directory:
            junit = (
                '<testsuites><testsuite name="baseline">'
                '<testcase classname="AVERRAILTest" name="test_one"/>'
                '<testcase classname="AVERRAILTest" name="test_two"/>'
                '</testsuite></testsuites>'
            )
            result, report = self.run_report(directory, junit)

        self.assertEqual(result.returncode, 0)
        self.assertEqual(report["result"], "passed")
        self.assertEqual(report["test_counts"]["total"], 2)
        self.assertIsNone(report["scenario_config"])

    def test_custom_report_records_hash_name_count_and_ids(self):
        scenario = {
            "schema_version": "1.0.0",
            "scenarios": [
                {"id": "allow_first", "target": "0x1111", "allowed_targets": [], "expected": "allow"},
                {"id": "deny_second", "target": "0x2222", "allowed_targets": [], "expected": "deny"},
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            scenario_text = json.dumps(scenario, indent=2) + "\n"
            expected_hash = hashlib.sha256(scenario_text.encode("utf-8")).hexdigest()
            junit = (
                '<testsuites><testsuite name="custom">'
                '<testcase classname="AVERRAILCustomScenarioTest" name="test_one"/>'
                '</testsuite></testsuites>'
            )
            result, report = self.run_report(directory, junit, scenario=scenario)

        self.assertEqual(result.returncode, 0)
        self.assertEqual(report["scenario_config"]["file_name"], "team-scenarios.json")
        self.assertEqual(report["scenario_config"]["sha256"], expected_hash)
        self.assertEqual(report["scenario_config"]["schema_version"], "1.0.0")
        self.assertEqual(report["scenario_config"]["scenario_count"], 2)
        self.assertEqual(
            report["scenario_config"]["scenario_ids"],
            ["allow_first", "deny_second"],
        )

    def test_failure_is_never_reported_as_passed(self):
        junit = (
            '<testsuites><testsuite name="fail">'
            '<testcase classname="AVERRAILTest" name="test_bad">'
            '<failure message="expected rejection did not happen">trace</failure>'
            '</testcase></testsuite></testsuites>'
        )
        with tempfile.TemporaryDirectory() as directory:
            result, report = self.run_report(directory, junit, exit_code=1)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(report["result"], "failed")
        self.assertEqual(report["test_counts"]["failed"], 1)

    def test_skipped_tests_make_report_incomplete(self):
        junit = (
            '<testsuites><testsuite name="skip">'
            '<testcase classname="AVERRAILTest" name="test_skipped">'
            '<skipped message="not executed"/>'
            '</testcase></testsuite></testsuites>'
        )
        with tempfile.TemporaryDirectory() as directory:
            result, report = self.run_report(directory, junit, exit_code=0)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(report["result"], "incomplete")
        self.assertEqual(report["test_counts"]["skipped"], 1)

    def test_zero_tests_are_never_reported_as_passed(self):
        with tempfile.TemporaryDirectory() as directory:
            result, report = self.run_report(
                directory,
                '<testsuites><testsuite name="empty"/></testsuites>',
                exit_code=0,
            )

        self.assertEqual(result.returncode, 3)
        self.assertEqual(report["result"], "failed")
        self.assertEqual(report["test_counts"]["total"], 0)


if __name__ == "__main__":
    unittest.main()
