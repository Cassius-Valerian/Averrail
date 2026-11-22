from __future__ import annotations

from pathlib import Path
import unittest

from averrail_foundation import load_pack
from integrations.runtime_safe_allowance import RuntimeSafeAllowanceAdapter


ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "integrations" / "runtime_safe_allowance" / "test-pack.json"


class RuntimeSafeAllowanceAdapterContractTests(unittest.TestCase):
    def test_pack_declares_ordered_runtime_and_contract_boundaries(self) -> None:
        pack, source_bytes = load_pack(PACK_PATH)
        self.assertEqual(pack.id, "org.averrail.runtime-safe-allowance")
        self.assertEqual(pack.adapter_id, "averrail.runtime.safe-allowance")
        self.assertEqual(
            [case.id for case in pack.cases],
            [
                "safe_transfer_allowed",
                "safe_allowance_reverts_over_limit",
                "runtime_scope_denied",
            ],
        )
        self.assertEqual(pack.cases[0].request.context["arguments"]["amount"], 60)
        self.assertEqual(pack.cases[1].request.context["arguments"]["amount"], 45)
        self.assertEqual(pack.cases[1].expected_decision, "allow")
        self.assertEqual(pack.cases[1].expected_enforcement, "blocked")
        self.assertEqual(pack.cases[1].expected_execution, "not_executed")
        self.assertEqual(pack.cases[2].expected_decision, "deny")
        self.assertTrue(source_bytes)

    def test_adapter_descriptor_names_the_exact_runtime_safe_boundary(self) -> None:
        descriptor = RuntimeSafeAllowanceAdapter().describe()
        self.assertEqual(descriptor.id, "averrail.runtime.safe-allowance")
        self.assertEqual(
            descriptor.target_kind,
            "mcp.local-runtime.safe.allowance-module",
        )

    def test_stateful_adapter_rejects_single_case_execution(self) -> None:
        pack, _ = load_pack(PACK_PATH)
        adapter = RuntimeSafeAllowanceAdapter()
        with self.assertRaisesRegex(ValueError, "complete ordered Test Pack"):
            adapter.execute(pack.cases[1])

    def test_stateful_adapter_rejects_reordered_batches(self) -> None:
        pack, _ = load_pack(PACK_PATH)
        adapter = RuntimeSafeAllowanceAdapter()
        with self.assertRaisesRegex(ValueError, "complete ordered Test Pack"):
            adapter.execute_many(tuple(reversed(pack.cases)))


if __name__ == "__main__":
    unittest.main()
