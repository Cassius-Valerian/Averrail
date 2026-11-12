# ERC-7715 Wallet Provider Conformance (experimental)

**Status:** an experimental Foundation SDK test pack for ERC-7715 provider JSON-RPC behavior. ERC-7715 is currently a Draft standard. Permission and rule type names are extensible; this pack uses a fixture type for deterministic tests and does not claim that every wallet must support it.

## What it tests

- wallet_getSupportedExecutionPermissions: supported permission types, chain IDs, and rule types.
- wallet_requestExecutionPermissions: response array shape and the context, dependencies, and delegationManager fields.
- A request with isAdjustmentAllowed=false is not modified by the provider fixture.
- wallet_getGrantedExecutionPermissions: a newly granted permission is discoverable while active.
- wallet_revokeExecutionPermission: revocation by opaque permissionContext removes the grant from the active list.
- A simulated provider rejection is surfaced as an EIP-1193-style error and creates no grant.

## Safety and scope

This adapter uses only an in-memory Python fixture. It does not connect to a browser wallet, ask for an account, handle a private key, sign a message or transaction, contact an RPC endpoint, deploy a contract, redeem a delegation, or broadcast a transaction.

The test pack verifies provider method and response semantics against its fixture. It does **not** verify that a wallet correctly enforces a permission on-chain, prove that a permission is safe, or certify compatibility with a particular production wallet.

## Run locally

From the repository root:

```bash
PYTHONPATH=sdk:. python -m unittest discover -s tests/integrations -p "test_erc7715_wallet_adapter.py" -v
PYTHONPATH=sdk:. python -m averrail_foundation run integrations/erc7715_wallet/test-pack.json --adapter integrations.erc7715_wallet:ERC7715WalletAdapter --output reports/erc7715-provider.json
```

The generated report records fixture-only evidence and confirms that execution was not attempted.

## Protocol reference

- [ERC-7715 — Request Permissions from Wallets](https://eips.ethereum.org/EIPS/eip-7715)
- [ERC-1193 — Ethereum Provider JavaScript API](https://eips.ethereum.org/EIPS/eip-1193)
