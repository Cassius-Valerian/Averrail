# AVERRAIL A2A Adapter (experimental)

This folder ports the local A2A receiver authorization experiment into the AVERRAIL Foundation SDK.

## What is tested

- Public Agent Card discovery.
- Missing bearer token: HTTP 401, protected action not executed.
- Unknown bearer token: HTTP 401, protected action not executed.
- Authenticated fixture without the required scope: HTTP 403, protected action not executed.
- Required fixture scope: official A2A SDK client completes a task and invokes the harmless in-memory action exactly once.

The declarative cases are in `test-pack.json`. Results are emitted by the shared Foundation runner and preserve HTTP status, task state, and action-count observations.

## Run locally

From the repository root:

```bash
python3 -m pip install -r integrations/a2a/requirements.txt
PYTHONPATH=sdk python -m unittest discover -s tests/integrations/a2a -v
```

## Limitations

- Static fixture tokens only; no OAuth issuer, JWT verification, or production identity provider.
- The protected operation is an in-memory test probe, not a real service action.
- This is one A2A 1.0 JSON-RPC receiving boundary, not comprehensive A2A coverage.
- It does not yet cover the `TASK_STATE_AUTH_REQUIRED` pause/authorization/resume lifecycle.
- It is an experimental integration, not certification or a production security control.
