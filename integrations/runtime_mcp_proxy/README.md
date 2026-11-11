# AVERRAIL Runtime MCP Proxy Conformance Pack

**Status:** experimental Foundation integration, version 0.1.0.

This integration uses the existing Foundation SDK to test the AVERRAIL Runtime's MCP-to-MCP proxy as a real target.

## What it verifies

- an authorized Agent can discover the public tool allowed by its policy;
- the Runtime forwards an allowed request to a configured downstream MCP Server exactly once;
- the downstream structured tool result is preserved;
- a principal without the required scope is denied before downstream dispatch;
- a principal outside a tool's explicit allowlist is denied even when it has the required scope;
- an unmapped tool is denied;
- a missing bearer credential is rejected with HTTP 401.

The downstream MCP Server runs in-process as a harmless fixture. No external MCP endpoint, wallet, signing key, real account, or real asset is used.

## Run

From the repository root:

    python -m pip install -r runtime/requirements.txt
    PYTHONPATH=runtime:sdk:. python -m averrail_foundation validate integrations/runtime_mcp_proxy/test-pack.json
    PYTHONPATH=runtime:sdk:. python -m averrail_foundation run       integrations/runtime_mcp_proxy/test-pack.json       --adapter integrations.runtime_mcp_proxy.adapter:RuntimeMCPProxyConformanceAdapter       --output reports/runtime-mcp-proxy.json

The pack is data-only. The explicitly selected adapter is trusted executable local Python code.

## Limits

A passing run verifies this Runtime build and its local fixture configuration under the named test conditions. It is not a production OAuth test, a wallet integration test, a contract audit, a security certification, or proof that a process cannot bypass the proxy through a separate direct network path.
