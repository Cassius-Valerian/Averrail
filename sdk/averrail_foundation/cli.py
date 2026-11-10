"""Command-line helpers for creating and validating test packs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .packs import PackValidationError, load_pack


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="averrail-foundation")
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create a starter declarative test pack")
    init.add_argument("--id", required=True, dest="pack_id")
    init.add_argument("--title", required=True)
    init.add_argument("--target-kind", required=True)
    init.add_argument("--adapter-id", required=True)
    init.add_argument("--output", default="test-pack.json")

    validate = commands.add_parser("validate", help="validate a test-pack JSON file")
    validate.add_argument("path")

    args = parser.parse_args(argv)
    if args.command == "init":
        destination = Path(args.output)
        if destination.exists():
            print(f"Refusing to overwrite existing file: {destination}", file=sys.stderr)
            return 2
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(
                _template(args.pack_id, args.title, args.target_kind, args.adapter_id),
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"Created starter test pack: {destination}")
        print("Review every case and replace the example values before using it.")
        return 0

    try:
        pack, raw_bytes = load_pack(args.path)
    except PackValidationError as exc:
        print(f"Invalid test pack: {exc}", file=sys.stderr)
        return 1

    print(f"Valid test pack: {pack.id} ({pack.version})")
    print(f"Target: {pack.target_kind} via adapter {pack.adapter_id}")
    print(f"Cases: {len(pack.cases)}")
    print(f"Source bytes: {len(raw_bytes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
