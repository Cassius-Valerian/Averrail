# Creating AVERRAIL Extensions (Foundation SDK v0.1)

**Status: experimental contract.** The v0.1 SDK is an authoring preview, not a stable plugin ABI.

An extension has two parts:

- A **Test Pack** is declarative JSON. It describes authorization requests and expected observations.
- An **Adapter** is trusted Python code that connects those test cases to one real permission boundary.

A pack never contains Python, Solidity, shell commands, or import paths. The CLI only loads adapter code when the developer explicitly supplies a local `module:ClassName` argument.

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

The command creates a starter pack with one allow case and one deny case. Edit the principal, action, resource, context, and expected behavior for the exact policy boundary you intend to verify.

Validate it:

```bash
PYTHONPATH=sdk python -m averrail_foundation validate packs/readonly-agent.json
```

The schema is `averrail.test-pack.v0.1`. Expected **decision** and **enforcement** are deliberately independent. For example, a policy may deny a request while a downstream enforcement point mistakenly allows it. A pack must be able to express that mismatch so the runner can report a failure.

Optional `expected.execution` and `expected.postcondition` assertions let the author verify whether an operation ran and whether its resulting state was correct. Omit a dimension when the target cannot expose it; an unknown observation is not proof of a successful denial.

## 2. Scaffold an adapter

Generate a starter file:

```bash
PYTHONPATH=sdk python -m averrail_foundation adapter-init \
  --id example.adapter \
  --target-kind example.authorization-boundary \
  --class-name ExampleAdapter \
  --output examples/adapters/example_adapter.py
```

The scaffold intentionally raises `NotImplementedError`. It is not a functioning integration. Implement the two-method contract:

- `describe()` returns a stable adapter ID, adapter version, target kind, display name, and description.
- `execute(test_case)` exercises the actual target in a controlled test environment and returns an `Observation`.

Minimal shape:

```python
from averrail_foundation import AdapterDescriptor, Observation

class ExampleAdapter:
    def describe(self):
        return AdapterDescriptor(
            id="example.adapter",
            version="0.1.0",
            target_kind="example.authorization-boundary",
            display_name="Example adapter",
            description="Tests a named local permission boundary.",
        )

    def execute(self, case):
        # Exercise the real target. Observe the enforcement boundary and,
        # when available, whether the protected action actually ran.
        raise NotImplementedError
```

An adapter must not claim a real target was tested until it performs a reproducible test against that target.

## 3. Run the pack

The adapter is loaded only from an explicit CLI argument:

```bash
PYTHONPATH=sdk:.:examples/adapters python -m averrail_foundation run \
  packs/readonly-agent.json \
  --adapter example_adapter:ExampleAdapter \
  --output reports/readonly-agent.json
```

The module containing the adapter is executable Python code. Only run adapters you wrote or reviewed and trust. AVERRAIL does not automatically import code named by a test pack.

A non-zero exit code indicates one or more failed/error test cases. The JSON evidence report is still written so the results can be inspected.

The report records the exact test-pack source SHA-256, adapter identity and version, per-case expected and observed outcomes, and summary counts. Target-specific versions, fixture identifiers, and environment details should be placed in the adapter's evidence fields. Do not include secrets or personal data.

## 4. Evidence dimensions

Each result distinguishes:

- **Decision:** allow, deny, not evaluated, or error.
- **Enforcement:** allowed, blocked, or not observed.
- **Execution:** executed, not executed, or unknown.
- **Postcondition:** passed, failed, or not checked.

The runner compares only the dimensions explicitly asserted by the pack. A mismatch between policy decision and enforcement is a valid test scenario, not a schema error.

## 5. Safety and trust model

- Test packs are data only; they cannot execute code.
- Adapters are executable code, loaded only through an explicit local CLI argument.
- Use local fixtures, isolated test services, or test environments with no real-world side effects.
- Do not put production credentials, signing keys, recovery phrases, or personal data in packs or reports.
- Do not connect experimental adapters to real accounts or irreversible operations.
- Third-party adapter discovery, sandboxing, automated installation, hosted runners, and an extension marketplace are not implemented in v0.1.

## 6. Current limitations

- The Python SDK contract is experimental and may change.
- Adapters use a synchronous `execute(case)` method; async targets currently need an adapter-managed bridge.
- No general adapter registry or extension marketplace.
- No automatic adapter discovery or sandboxing.
- A pack is bound to one declared adapter ID and target kind.
- A case is a single request; multi-step workflows and reusable setup/teardown are not yet defined.
- No cross-adapter pack compatibility guarantee.
- No claim of audit, certification, or universal agent safety.

## 7. Contribution checklist

Before proposing an adapter or pack:

1. Name the exact system/version and permission boundary.
2. Pin dependencies and the target implementation where practical.
3. Provide reproducible allow and deny cases.
4. Demonstrate that a denied operation did not execute where execution is observable.
5. Preserve exact pack input and useful environment/tool metadata.
6. Document what the test does not prove.
7. Keep credentials and real-world side effects out of the default test path.
