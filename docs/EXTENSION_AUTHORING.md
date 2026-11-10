# Creating AVERRAIL Extensions (Foundation SDK v0.1)

**Status: experimental contract.** The v0.1 SDK is a first authoring foundation, not a stable plugin ABI.

AVERRAIL extensions are split into two parts:

- A **Test Pack** is declarative JSON. It describes authorization requests and expected decisions/enforcement outcomes.
- An **Adapter** is trusted Python code that connects those test cases to a real permission boundary.

A test pack never contains executable Python, Solidity, shell commands, or dynamic imports. The runner never loads adapter code named by an untrusted pack.

## 1. Create a test pack

From the repository root:

```bash
PYTHONPATH=sdk python -m averrail_foundation init \
  --id com.example.readonly-agent \
  --title "Read-only Agent Permission Checks" \
  --target-kind example.authorization-boundary \
  --adapter-id example.adapter \
  --output packs/readonly-agent.json
```

The command creates a starter pack containing one allow case and one deny case. Edit the principal, action, resource, context, and expected behavior to match the policy you intend to verify.

Validate it:

```bash
PYTHONPATH=sdk python -m averrail_foundation validate packs/readonly-agent.json
```

The initial schema is `averrail.test-pack.v0.1`. It deliberately supports explicit authorization requests with expected `allow/allowed` or `deny/blocked` outcomes. An optional `expected.execution` assertion can require that an action did or did not execute; `expected.postcondition` can require a postcondition check. These fields are optional because some targets expose a permission decision but do not expose execution or resulting state to the test adapter.

## 2. Implement an adapter

An adapter is ordinary Python code implementing two methods:

- `describe()` returns a stable adapter ID, version, target kind, display name, and description.
- `execute(test_case)` sends the case to the real test target and returns an `Observation`.

Minimal structure:

```python
from averrail_foundation import AdapterDescriptor, Observation

class MyAdapter:
    def describe(self):
        return AdapterDescriptor(
            id="example.adapter",
            version="0.1.0",
            target_kind="example.authorization-boundary",
            display_name="Example adapter",
            description="Connects test cases to my local test target.",
        )

    def execute(self, case):
        # Call the real target in an isolated test environment.
        # Do not infer success from a policy decision alone:
        # observe whether the enforcement point actually allowed or blocked.
        raise NotImplementedError
```

The example above is a shape, not a working adapter. An adapter must not claim a real target was tested until it performs a reproducible test against that target.

## 3. Run and serialize evidence

A trusted caller passes an adapter instance into the common runner:

```python
import json
from averrail_foundation import load_pack, run_pack

pack, source_bytes = load_pack("packs/readonly-agent.json")
report = run_pack(pack, MyAdapter(), source_bytes=source_bytes)

with open("report.json", "w", encoding="utf-8") as output:
    json.dump(report.to_dict(), output, indent=2)
```

The runner checks adapter identity and target compatibility before executing cases. Each result distinguishes:

- **Decision:** allow, deny, not evaluated, or error.
- **Enforcement:** allowed, blocked, or not observed.
- **Execution:** executed, not executed, or unknown.
- **Postcondition:** passed, failed, or not checked.

Foundation SDK v0.1 compares only the dimensions explicitly asserted by the test pack. This avoids treating an unknown execution outcome as proof that a denied action did not occur.

## 4. Safety and trust model

- Test packs are data only; they cannot execute code.
- Adapters are executable code and must be reviewed and run as trusted code.
- Use local fixtures, test accounts, test chains, or isolated sandboxes.
- Do not put production tokens, private keys, seed phrases, or personal data in packs or reports.
- Do not connect an experimental adapter to real assets or perform irreversible actions.
- Third-party adapter discovery, signing, sandboxing, and automated installation are not implemented in v0.1.

## 5. Current limitations

- Python SDK contract is experimental and may change before 1.0.
- No general adapter registry or extension marketplace.
- No automatic adapter loading.
- No cross-adapter pack compatibility guarantee.
- One pack is bound to one declared adapter ID and target kind.
- No claim of audit, certification, or universal agent safety.

## 6. Extension contribution checklist

Before proposing an adapter or pack:

1. Name the exact system/version and permission boundary.
2. Provide reproducible allow and deny cases.
3. Demonstrate that denial prevents the protected action from executing where execution is observable.
4. Preserve test inputs and tool/version metadata.
5. Document what the test does not prove.
6. Keep credentials and real-world side effects out of the default test path.
