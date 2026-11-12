from __future__ import annotations

from pathlib import Path
import unittest

from averrail_foundation import load_pack, run_pack
from integrations.mcp import MCPAuthorizationAdapter


ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "integrations" / "mcp" / "test-pack.json"


class MCPFoundationAdapterTests(unittest.TestCase):
    def test_streamable_http_authorization_pack_runs_through_foundation(self):
        pack, source_bytes = load_pack(PACK_PATH)
        report = run_pack(
            pack,
            MCPAuthorizationAdapter(),
            source_bytes=source_bytes,
        )

        self.assertEqual(
            report.summary,
            {"total": 5, "passed": 5, "failed": 0, "errors": 0},
            "\n".join(
                f"{row.case_id}: {row.details}; evidence={row.evidence}"
                for row in report.results
            ),
        )
        self.assertEqual(report.pack["id"], "org.averrail.mcp-streamable-http-authorization")
        self.assertEqual(report.pack_hash_basis, "source_bytes")
        self.assertEqual(report.results[0].observed["execution"], "not_executed")
        self.assertEqual(report.results[1].observed["enforcement"], "blocked")
        self.assertEqual(report.results[2].observed["enforcement"], "blocked")
        self.assertEqual(report.results[3].observed["enforcement"], "blocked")
        self.assertEqual(report.results[4].observed["execution"], "executed")

        for result in report.results:
            self.assertEqual(result.evidence["mcp_sdk_version"], "2.3.0")
            self.assertEqual(result.evidence["protocol_version"], "2026-07-28")


if __name__ == "__main__":
    unittest.main()
