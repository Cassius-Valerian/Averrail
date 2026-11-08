import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_task_manifest import ManifestError, validate_manifest


EXAMPLE = json.loads((ROOT / "examples" / "task-manifest.v0.1.json").read_text(encoding="utf-8"))


class TaskManifestTests(unittest.TestCase):
    def test_example_manifest_is_valid(self):
        result = validate_manifest(copy.deepcopy(EXAMPLE))
        self.assertTrue(result["valid"])
        self.assertEqual(result["protocol_version"], "0.1.0")
        self.assertEqual(result["permission_scope"]["max_invocations"], 12)

    def test_unknown_top_level_field_is_rejected(self):
        data = copy.deepcopy(EXAMPLE)
        data["unreviewed_permission"] = True
        with self.assertRaisesRegex(ManifestError, "unsupported fields"):
            validate_manifest(data)

    def test_expiry_must_follow_creation(self):
        data = copy.deepcopy(EXAMPLE)
        data["expires_at"] = data["created_at"]
        with self.assertRaisesRegex(ManifestError, "later than"):
            validate_manifest(data)

    def test_requester_and_provider_must_differ(self):
        data = copy.deepcopy(EXAMPLE)
        data["provider"]["identity_ref"] = data["requester"]["identity_ref"]
        with self.assertRaisesRegex(ManifestError, "different identities"):
            validate_manifest(data)

    def test_unknown_authorization_field_is_rejected(self):
        data = copy.deepcopy(EXAMPLE)
        data["authorization"]["unrestricted"] = True
        with self.assertRaisesRegex(ManifestError, "unsupported fields"):
            validate_manifest(data)

    def test_invocation_limit_is_bounded(self):
        data = copy.deepcopy(EXAMPLE)
        data["authorization"]["max_invocations"] = 1001
        with self.assertRaisesRegex(ManifestError, "from 1 to 1000"):
            validate_manifest(data)

    def test_duplicate_tools_are_rejected(self):
        data = copy.deepcopy(EXAMPLE)
        data["authorization"]["allowed_tools"].append(
            data["authorization"]["allowed_tools"][0]
        )
        with self.assertRaisesRegex(ManifestError, "duplicates"):
            validate_manifest(data)

    def test_self_parent_is_rejected(self):
        data = copy.deepcopy(EXAMPLE)
        data["delegation"]["parent_task_id"] = data["task_id"]
        with self.assertRaisesRegex(ManifestError, "own parent"):
            validate_manifest(data)

    def test_unknown_evidence_type_is_rejected(self):
        data = copy.deepcopy(EXAMPLE)
        data["evidence_required"].append("trust_me")
        with self.assertRaisesRegex(ManifestError, "unsupported evidence"):
            validate_manifest(data)


if __name__ == "__main__":
    unittest.main()
