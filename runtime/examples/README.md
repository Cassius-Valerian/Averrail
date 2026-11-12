# Local Runtime demo

This demo runs an authenticated MCP Streamable HTTP app on loopback and exposes the AVERRAIL gateway tool. The only downstream operation is a harmless in-process echo handler.

From the repository root:

    python -m pip install -r runtime/requirements.txt
    export AVERRAIL_DEMO_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    PYTHONPATH=runtime python runtime/examples/serve_local_demo.py

Configure an MCP client to connect to http://127.0.0.1:8765/mcp using the bearer token held in AVERRAIL_DEMO_TOKEN. Invoke the MCP tool averrail_execute with arguments:

    {"tool_name":"demo_echo","arguments":{"message":"hello"}}

The Runtime should return an executed result and create averrail-runtime-demo.sqlite3 in the current working directory.

This is a local integration demonstration only. Do not reuse the token in another environment, expose the listener to a network, or connect real wallets/assets. The example does not implement OAuth login or an approval UI.
