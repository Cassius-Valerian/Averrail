import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from build_scenarios import (  # noqa: E402
    ScenarioValidationError,
    render_solidity,
    validate_document,
)

ADDRESS_A = "0x1111111111111111111111111111111111111111"
ADDRESS_B = "0x2222222222222222222222222222222222222222"
ADDRESS_C = "0x3333333333333333333333333333333333333333"


def valid_document():
    return {
        "schema_version": "1.0.0",
        "scenarios": [
            {
                "id": "allow_known_target",
                "target": ADDRESS_A,
                "allowed_targets": [ADDRESS_A, ADDRESS_B],
                "expected": "allow",
            },
            {
                "id": "deny_unknown_target",
                "target": ADDRESS_C,
                "allowed_targets": [ADDRESS_A, ADDRESS_B],
                "expected": "deny",
            },
        ],
    }


class ScenarioValidationTests(unittest.TestCase):
    def test_valid_document_is_normalized(self):
        scenarios = validate_document(valid_document())
        self.assertEqual(len(scenarios), 2)
        self.assertEqual(scenarios[0]["target"], ADDRESS_A.lower())

    def test_generates_allow_and_deny_tests(self):
        source = render_solidity(validate_document(valid_document()))
        self.assertIn("contract AVERRAILCustomScenarioTest", source)
        self.assertIn("function test_custom_allow_known_target()", source)
        self.assertIn("function test_custom_deny_unknown_target()", source)
        self.assertIn("AllowedTargetsEnforcer:target-address-not-allowed", source)
        self.assertIn("_singleExecution(address(uint160(0x3333333333333333333333333333333333333333)))", source)

    def test_rejects_wrong_schema_version(self):
        document = valid_document()
        document["schema_version"] = "2.0.0"
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_duplicate_ids(self):
        document = valid_document()
        document["scenarios"][1]["id"] = document["scenarios"][0]["id"]
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_invalid_address(self):
        document = valid_document()
        document["scenarios"][0]["target"] = "0x1234"
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_contradictory_allow_expectation(self):
        document = valid_document()
        document["scenarios"][0]["expected"] = "deny"
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_contradictory_deny_expectation(self):
        document = valid_document()
        document["scenarios"][1]["allowed_targets"].append(ADDRESS_C)
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_duplicate_allowed_targets(self):
        document = valid_document()
        document["scenarios"][0]["allowed_targets"].append(ADDRESS_A.upper().replace("0X", "0x"))
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_unknown_fields(self):
        document = valid_document()
        document["scenarios"][0]["execute_arbitrary_code"] = True
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_non_string_expectation(self):
        document = valid_document()
        document["scenarios"][0]["expected"] = []
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)

    def test_rejects_more_than_limit(self):
        document = valid_document()
        document["scenarios"] = [
            {
                "id": f"scenario_{index}",
                "target": ADDRESS_A,
                "allowed_targets": [ADDRESS_A],
                "expected": "allow",
            }
            for index in range(51)
        ]
        with self.assertRaises(ScenarioValidationError):
            validate_document(document)


if __name__ == "__main__":
    unittest.main()
