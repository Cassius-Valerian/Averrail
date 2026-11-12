# MCP Streamable HTTP authorization adapter (experimental)

**Status: experimental Foundation adapter.** This is a local resource-server test fixture, not a production OAuth deployment.

## Exact target

- SDK: official Model Context Protocol Python SDK `mcp==2.3.0`
- Transport: Streamable HTTP at `/mcp`
- Protocol revision used by this test: `2026-07-28`
- Authorization behavior: SDK-provided bearer-token verification, required-scope middleware, and OAuth Protected Resource Metadata route.
- Test resource: `http://127.0.0.1:8000/mcp`

## What the pack checks

1. The Protected Resource Metadata endpoint is publicly discoverable and advertises the configured issuer and scope.
2. Missing bearer token is rejected (401).
3. Unknown bearer token is rejected (401).
4. A recognized token without the required scope is rejected (403).
5. A recognized token with the required scope can invoke the protected tool exactly once.

The adapter uses the official SDK's `TokenVerifier` interface and a local static token fixture. This exercises the real SDK HTTP resource-server boundary, not a hand-written authorization middleware.

## Run locally

Requirements: Python 3.11 or newer.

```bash
python -m pip install -r integrations/mcp/requirements.txt
PYTHONPATH=sdk:. python -m averrail_foundation validate integrations/mcp/test-pack.json
PYTHONPATH=sdk:. python -m averrail_foundation run \
  integrations/mcp/test-pack.json \
  --adapter integrations.mcp:MCPAuthorizationAdapter \
  --output reports/mcp-foundation.json
```

## Limitations

- Static tokens are test fixtures, not OAuth access tokens issued by a production authorization server.
- No login, consent, token issuance, JWT signature verification, or remote token introspection is implemented.
- The MCP tool records one harmless event in memory; no external action or side effect occurs.
- The tests exercise the named Streamable HTTP resource-server boundary, not STDIO transport.
- The adapter tests one MCP SDK server configuration and does not certify the MCP specification or another server implementation.
- The SDK's authorization hooks require the server implementation to provide a correct TokenVerifier; this adapter does not test the correctness of a production verifier.
