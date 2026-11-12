import sys
import unittest
from pathlib import Path
from unittest.mock import Mock
SCRIPT_DIR = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
import averrail  # noqa: E402

A = "0x1111111111111111111111111111111111111111"
B = "0x2222222222222222222222222222222222222222"
C = "0x3333333333333333333333333333333333333333"

class GuidedScenarioTests(unittest.TestCase):
    def test_normalizes_uppercase_hex(self):
        self.assertEqual(averrail.normalize_address("0X" + "A"*40, "Address"), "0x" + "a"*40)
    def test_rejects_bad_address_length(self):
        with self.assertRaisesRegex(ValueError, "exactly 40"):
            averrail.normalize_address("0x1234", "Address")
    def test_guided_document_creates_allow_and_deny_cases(self):
        doc = averrail.build_guided_document(A, C)
        self.assertEqual(doc["schema_version"], "1.0.0")
        self.assertEqual(len(doc["scenarios"]), 2)
        self.assertEqual(doc["scenarios"][0]["expected"], "allow")
        self.assertEqual(doc["scenarios"][1]["expected"], "deny")
    def test_guided_document_rejects_same_target(self):
        with self.assertRaisesRegex(ValueError, "must be different"):
            averrail.build_guided_document(A, A)
    def test_guided_document_rejects_bad_address(self):
        with self.assertRaisesRegex(ValueError, "exactly 40"):
            averrail.build_guided_document("0x1234", C)
    def test_demo_uses_deterministic_fixture_addresses(self):
        doc = averrail.build_demo_document()
        self.assertEqual(doc["scenarios"][0]["target"], A)
        self.assertEqual(doc["scenarios"][1]["target"], C)
    def test_guided_flow_passes_generated_document_to_runner(self):
        runner = Mock(return_value=0)
        answers = iter([A, C])
        result = averrail.guided_flow(lambda _: next(answers), lambda _: None, runner)
        self.assertEqual(result, 0)
        doc, name = runner.call_args.args
        self.assertEqual(name, "guided")
        self.assertEqual(doc["scenarios"][1]["expected"], "deny")
    def test_guided_flow_reprompts_identical_addresses(self):
        runner = Mock(return_value=0)
        answers = iter([A, A, B])
        messages = []
        result = averrail.guided_flow(lambda _: next(answers), messages.append, runner)
        self.assertEqual(result, 0)
        self.assertTrue(any("identical" in item for item in messages))
    def test_menu_runs_demo_without_json(self):
        runner = Mock(return_value=0)
        answers = iter(["1"])
        result = averrail.interactive_menu(lambda _: next(answers), lambda _: None, runner)
        self.assertEqual(result, 0)
        self.assertEqual(runner.call_args.args[1], "demo")

if __name__ == "__main__":
    unittest.main()
