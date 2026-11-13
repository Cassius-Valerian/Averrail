"""Create, validate, and run developer-authored AVERRAIL test packs."""

from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path
import sys

from .packs import PackValidationError, load_pack
from .runner import run_pack
from .evidence import to_evidence_envelopes


def _template(pack_id: str, title: str, target_kind: str, adapter_id: str) -> dict:
    return {
        "schema_version": "averrail.test-pack.v0.1",
        "id": pack_id,
        "version": "0.1.0",
        "title": title,
        "target_kind": target_kind,
        "adapter_id": adapter_id,
        "cases": [
            {
                "id": "allow-authorized-request",
                "description": "An explicitly authorized request should be allowed.",
                "request": {
                    "principal": "example-agent",
                    "action": "read",
                    "resource": "example-resource",
                    "context": {},
                },
                "expected": {"decision": "allow", "enforcement": "allowed"},
            },
            {
                "id": "deny-unauthorized-request",
                "description": "A request outside the granted permissions should be blocked.",
                "request": {
                    "principal": "example-agent",
                    "action": "delete",
                    "resource": "example-resource",
                    "context": {},
                },
                "expected": {"decision": "deny", "enforcement": "blocked"},
            },
        ],
    }


def _adapter_template(adapter_id: str, target_kind: str, class_name: str) -> str:
    return f'''"""Developer-owned AVERRAIL adapter scaffold.

Replace the placeholder with a reproducible test of the named permission
boundary. Do not connect this scaffold to production credentials or assets.
"""

from averrail_foundation import AdapterDescriptor, Observation


class {class_name}:
    """Trusted local adapter for {adapter_id}."""

    def describe(self):
        return AdapterDescriptor(
            id={adapter_id!r},
            version="0.1.0",
            target_kind={target_kind!r},
            display_name="My AVERRAIL adapter",
            description="Replace this description with the exact tested boundary.",
        )

    def execute(self, case):
        # TODO: Exercise the real target in a local fixture or isolated test
        # environment. Observe the enforcement point and protected action;
        # do not infer execution from an allow/deny decision alone.
        raise NotImplementedError("Implement this adapter against a real test target.")
'''


def _write_new_file(destination: Path, content: str) -> int:
    if destination.exists():
        print(f"Refusing to overwrite existing file: {destination}", file=sys.stderr)
        return 2
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    print(f"Created: {destination}")
    return 0


def _load_trusted_adapter(spec: str):
    """Load an adapter only from an explicit CLI-supplied Python import path.

    Test-pack JSON never selects or imports executable code. The user must
    explicitly choose a local module:Class, and that module is trusted code.
    """
    module_name, separator, class_name = spec.partition(":")
    if not separator or not module_name.strip() or not class_name.strip():
        raise ValueError("Adapter must use the explicit format 'python.module:ClassName'")

    module = importlib.import_module(module_name)
    adapter_type = getattr(module, class_name)
    if not callable(adapter_type):
        raise TypeError(f"Adapter '{spec}' is not constructible")
    return adapter_type()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="averrail-foundation")
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create a starter declarative test pack")
    init.add_argument("--id", required=True, dest="pack_id")
    init.add_argument("--title", required=True)
    init.add_argument("--target-kind", required=True)
    init.add_argument("--adapter-id", required=True)
    init.add_argument("--output", default="test-pack.json")

    adapter_init = commands.add_parser(
        "adapter-init", help="create a trusted Python adapter scaffold"
    )
    adapter_init.add_argument("--id", required=True, dest="adapter_id")
    adapter_init.add_argument("--target-kind", required=True)
    adapter_init.add_argument("--class-name", default="MyAdapter")
    adapter_init.add_argument("--output", default="adapter.py")

    validate = commands.add_parser("validate", help="validate a test-pack JSON file")
    validate.add_argument("path")

    run = commands.add_parser(
        "run", help="run a test pack against an explicitly selected trusted adapter"
    )
    run.add_argument("path")
    run.add_argument(
        "--adapter",
        required=True,
        help="local trusted Python import path, for example integrations.a2a:A2AReceiverAdapter",
    )
    run.add_argument("--output", default="reports/averrail-run.json")
    run.add_argument(
        "--evidence-output",
        help="optional JSON array of unified evidence envelopes (v0.1)",
    )

    args = parser.parse_args(argv)

    if args.command == "init":
        destination = Path(args.output)
        return _write_new_file(
            destination,
            json.dumps(
                _template(args.pack_id, args.title, args.target_kind, args.adapter_id),
                indent=2,
            )
            + "\n",
        )

    if args.command == "adapter-init":
        if not args.class_name.isidentifier():
            print("--class-name must be a valid Python identifier", file=sys.stderr)
            return 2
        destination = Path(args.output)
        return _write_new_file(
            destination,
            _adapter_template(args.adapter_id, args.target_kind, args.class_name),
        )

    try:
        pack, raw_bytes = load_pack(args.path)
    except PackValidationError as exc:
        print(f"Invalid test pack: {exc}", file=sys.stderr)
        return 1

    if args.command == "validate":
        print(f"Valid test pack: {pack.id} ({pack.version})")
        print(f"Target: {pack.target_kind} via adapter {pack.adapter_id}")
        print(f"Cases: {len(pack.cases)}")
        print(f"Source bytes: {len(raw_bytes)}")
        return 0

    try:
        adapter = _load_trusted_adapter(args.adapter)
        report = run_pack(pack, adapter, source_bytes=raw_bytes)
    except Exception as exc:
        print(f"Could not run test pack: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    if args.evidence_output:
        evidence_path = Path(args.evidence_output)
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        envelopes = to_evidence_envelopes(report, pack)
        evidence_path.write_text(
            json.dumps(envelopes, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"Unified evidence: {evidence_path} ({len(envelopes)} records)")

    print(f"Test pack: {pack.id} ({pack.version})")
    print(f"Adapter: {pack.adapter_id}")
    print(
        "Results: "
        f"{report.summary['passed']} passed, "
        f"{report.summary['failed']} failed, "
        f"{report.summary['errors']} errors "
        f"of {report.summary['total']}"
    )
    print(f"Evidence: {output_path}")
    return 0 if report.summary["failed"] == 0 and report.summary["errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
