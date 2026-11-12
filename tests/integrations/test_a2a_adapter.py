from __future__ import annotations

import json
from pathlib import Path
import unittest

from averrail_foundation import load_pack, run_pack
from integrations.a2a import A2AReceiverAdapter


ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "integrations" / "a2a" / "test-pack.json"


class A2AFoundationAdapterTests(unittest.TestCase):
    def test_a2a_pack_runs_through_common_foundation_runner(self):
        pack, source_bytes = load_pack(PACK_PATH)
        report = run_pack(pack, A2AReceiverAdapter(), source_bytes=source_bytes)

        self.assertEqual(
            report.summary,
            {"total": 5, "passed": 5, "failed": 0, "errors": 0},
        )
        self.assertEqual(report.pack["id"], "org.averrail.a2a-receiver-authorization")
        self.assertEqual(report.pack_hash_basis, "source_bytes")
        self.assertEqual(report.results[1].observed["execution"], "not_executed")
        self.assertEqual(report.results[1].evidence["http_status"], 401)
        self.assertEqual(report.results[2].evidence["http_status"], 401)
        self.assertEqual(report.results[3].evidence["http_status"], 403)
        self.assertEqual(report.results[4].observed["execution"], "executed")
        self.assertEqual(report.results[4].evidence["protected_action_count"], 1)

        # The report is deliberately JSON-serializable for CI/artifact storage.
        json.dumps(report.to_dict())


if __name__ == "__main__":
    unittest.main()
