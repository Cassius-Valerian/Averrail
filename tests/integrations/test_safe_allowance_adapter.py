from __future__ import annotations

from pathlib import Path
import unittest

from averrail_foundation import load_pack, run_pack
from integrations.safe_allowance import SafeAllowanceModuleAdapter


ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "integrations" / "safe_allowance" / "test-pack.json"


class SafeAllowanceFoundationAdapterTests(unittest.TestCase):
    def test_allowance_pack_runs_through_common_foundation_runner(self):
        pack, source_bytes = load_pack(PACK_PATH)
        report = run_pack(
            pack,
            SafeAllowanceModuleAdapter(),
            source_bytes=source_bytes,
        )

        self.assertEqual(
            report.summary,
            {"total": 3, "passed": 3, "failed": 0, "errors": 0},
            "\\n".join(
                f"{row.case_id}: {row.details}; evidence={row.evidence}"
                for row in report.results
            ),
        )
        self.assertEqual(report.pack["id"], "org.averrail.safe-allowance-module")
        self.assertEqual(report.pack_hash_basis, "source_bytes")
        self.assertEqual(report.results[1].observed["decision"], "deny")
        self.assertEqual(report.results[1].observed["execution"], "not_executed")

        for result in report.results:
            self.assertEqual(result.evidence["upstream_ref"], "allowances/v1.0.0")
            self.assertEqual(result.evidence["allowance_module_contract_version"], "1.0.0")
            self.assertEqual(result.evidence["test_environment"], "ephemeral_local_hardhat_evm")
            self.assertFalse(result.evidence["external_rpc_used"])
            self.assertFalse(result.evidence["live_wallet_used"])
            self.assertFalse(result.evidence["live_assets_used"])


if __name__ == "__main__":
    unittest.main()
