from __future__ import annotations

import json
from pathlib import Path
import unittest

from averrail_foundation import load_pack, run_pack
from integrations.erc7715_wallet import ERC7715WalletAdapter
from integrations.erc7715_wallet.adapter import (
    InMemoryERC7715Provider,
    ProviderRpcError,
)

ROOT = Path(__file__).resolve().parents[2]
PACK_PATH = ROOT / "integrations" / "erc7715_wallet" / "test-pack.json"


class ERC7715WalletProviderAdapterTests(unittest.TestCase):
    def test_pack_runs_all_provider_cases_through_foundation(self):
        pack, source_bytes = load_pack(PACK_PATH)
        adapter = ERC7715WalletAdapter()
        report = run_pack(pack, adapter, source_bytes=source_bytes)

        self.assertEqual(report.summary, {
            "total": 5,
            "passed": 5,
            "failed": 0,
            "errors": 0,
        })
        self.assertEqual(report.pack_hash_basis, "source_bytes")
        self.assertEqual(
            [item.status for item in report.results],
            ["passed", "passed", "passed", "passed", "passed"],
        )
        self.assertTrue(
            all(item.observed["execution"] == "not_executed" for item in report.results)
        )
        self.assertTrue(
            all(item.evidence["provider_mode"] == "in_memory_fixture" for item in report.results)
        )
        self.assertEqual(
            [item.evidence.get("rpc_method") for item in report.results],
            [
                "wallet_getSupportedExecutionPermissions",
                "wallet_requestExecutionPermissions",
                "wallet_getGrantedExecutionPermissions",
                "wallet_revokeExecutionPermission",
                "wallet_requestExecutionPermissions",
            ],
        )

    def test_provider_cannot_adjust_non_adjustable_permission(self):
        class AdjustingProvider(InMemoryERC7715Provider):
            def request(self, method, params=None):
                result = super().request(method, params)
                if method == "wallet_requestExecutionPermissions":
                    result[0]["permission"]["data"]["allowance"] = "0x65"
                return result

        pack, _ = load_pack(PACK_PATH)
        adapter = ERC7715WalletAdapter(provider=AdjustingProvider())
        with self.assertRaisesRegex(
            AssertionError,
            "changed permission data while isAdjustmentAllowed was false",
        ):
            adapter.execute(pack.cases[1])

    def test_provider_rejection_uses_eip1193_user_rejection_code(self):
        provider = InMemoryERC7715Provider(reject_permission_requests=True)
        with self.assertRaises(ProviderRpcError) as raised:
            provider.request(
                "wallet_requestExecutionPermissions",
                [{
                    "chainId": "0x1",
                    "to": "0x2222222222222222222222222222222222222222",
                    "permission": {
                        "type": "erc20-token-allowance",
                        "isAdjustmentAllowed": False,
                        "data": {},
                    },
                }],
            )
        self.assertEqual(raised.exception.code, 4001)

    def test_unknown_provider_method_is_rejected(self):
        provider = InMemoryERC7715Provider()
        with self.assertRaises(ProviderRpcError) as raised:
            provider.request("wallet_unknownMethod", [])
        self.assertEqual(raised.exception.code, 4200)

    def test_test_pack_is_strict_json_and_has_five_cases(self):
        raw = json.loads(PACK_PATH.read_text(encoding="utf-8"))
        self.assertEqual(raw["schema_version"], "averrail.test-pack.v0.1")
        self.assertEqual(len(raw["cases"]), 5)
        self.assertEqual(raw["adapter_id"], "averrail.erc7715.provider")


if __name__ == "__main__":
    unittest.main()
