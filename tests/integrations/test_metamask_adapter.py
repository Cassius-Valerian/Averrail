from __future__ import annotations

from pathlib import Path
import unittest

from averrail_foundation import load_pack, run_pack
from integrations.metamask_delegation import MetaMaskAllowedTargetsAdapter


ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "integrations" / "metamask_delegation" / "test-pack.json"


class MetaMaskFoundationAdapterTests(unittest.TestCase):
    def test_allowed_targets_pack_runs_through_foundation_runner(self):
        pack, source_bytes = load_pack(PACK_PATH)
        report = run_pack(
            pack,
            MetaMaskAllowedTargetsAdapter(),
            source_bytes=source_bytes,
        )

        self.assertEqual(
            report.summary,
            {"total": 2, "passed": 2, "failed": 0, "errors": 0},
            "\\n".join(
                f"{row.case_id}: {row.details}; evidence={row.evidence}"
                for row in report.results
            ),
        )
        self.assertEqual(
            report.pack["id"],
            "org.averrail.metamask-allowed-targets-enforcer",
        )
        self.assertEqual(report.pack_hash_basis, "source_bytes")
        self.assertEqual(len(report.pack_sha256), 64)

        for result in report.results:
            self.assertEqual(result.status, "passed")
            self.assertEqual(result.observed["execution"], "unknown")
            self.assertEqual(result.observed["postcondition"], "not_checked")
            self.assertEqual(
                result.evidence["upstream_ref"],
                "v1.3.0",
            )
            self.assertEqual(
                result.evidence["permission_validation"],
                "passed",
            )
            self.assertEqual(
                result.evidence["execution_outcome"],
                "not_tested",
            )
            self.assertEqual(
                result.evidence["postcondition_outcome"],
                "not_tested",
            )


if __name__ == "__main__":
    unittest.main()
