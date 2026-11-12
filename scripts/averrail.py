#!/usr/bin/env python3
"""Guided command-line entry point for AVERRAIL AVR-001."""
from __future__ import annotations
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable
from build_scenarios import ScenarioValidationError, validate_document

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "run-avr-001.sh"
ADDRESS_PATTERN = re.compile(r"0x[0-9a-fA-F]{40}\Z")
DEMO_ALLOWED_TARGET = "0x1111111111111111111111111111111111111111"
DEMO_BLOCKED_TARGET = "0x3333333333333333333333333333333333333333"

def normalize_address(value: str, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a 20-byte hexadecimal address.")
    candidate = value.strip()
    if candidate[:2].lower() == "0x":
        candidate = "0x" + candidate[2:]
    if not ADDRESS_PATTERN.fullmatch(candidate):
        raise ValueError(f"{label} must start with 0x and contain exactly 40 hexadecimal characters.")
    return candidate.lower()

def build_guided_document(allowed_target: str, blocked_target: str) -> dict:
    allowed = normalize_address(allowed_target, "Allowed target")
    blocked = normalize_address(blocked_target, "Blocked target")
    if allowed == blocked:
        raise ValueError("The allowed and blocked target addresses must be different.")
    document = {"schema_version":"1.0.0","scenarios":[
        {"id":"allow_configured_target","target":allowed,"allowed_targets":[allowed],"expected":"allow"},
        {"id":"deny_unlisted_target","target":blocked,"allowed_targets":[allowed],"expected":"deny"},
    ]}
    validate_document(document)
    return document

def build_demo_document() -> dict:
    return build_guided_document(DEMO_ALLOWED_TARGET, DEMO_BLOCKED_TARGET)

def run_suite(document: dict | None, report_name: str) -> int:
    if not RUNNER.is_file():
        print(f"AVERRAIL: runner not found: {RUNNER}", file=sys.stderr)
        return 2
    environment = os.environ.copy()
    environment.pop("AVERRAIL_SCENARIOS_FILE", None)
    environment.setdefault("AVERRAIL_REPORT_DIR", str(Path("reports") / report_name))
    if document is None:
        print("\nAVERRAIL AVR-001 — baseline conformance suite")
        try:
            return subprocess.run(["bash", str(RUNNER)], cwd=ROOT, env=environment, check=False).returncode
        except OSError as exc:
            print(f"AVERRAIL: could not start the test runner: {exc}", file=sys.stderr)
            return 2
    try:
        validate_document(document)
    except ScenarioValidationError as exc:
        print(f"AVERRAIL: invalid generated scenario: {exc}", file=sys.stderr)
        return 2
    print("\nAVERRAIL will run against the pinned MetaMask enforcer in a temporary local Foundry EVM.")
    print("No wallet connection, private key, signature, or mainnet transaction is used.")
    try:
        with tempfile.TemporaryDirectory(prefix="averrail-scenarios-") as temporary:
            scenario_path = Path(temporary) / "guided-scenarios.json"
            scenario_path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
            environment["AVERRAIL_SCENARIOS_FILE"] = str(scenario_path)
            return subprocess.run(["bash", str(RUNNER)], cwd=ROOT, env=environment, check=False).returncode
    except OSError as exc:
        print(f"AVERRAIL: could not start the test runner: {exc}", file=sys.stderr)
        return 2

def prompt_address(label: str, input_fn: Callable[[str], str], output_fn: Callable[[str], None]) -> str:
    while True:
        try:
            return normalize_address(input_fn(label), "Address")
        except ValueError as exc:
            output_fn(str(exc))

def guided_flow(input_fn=input, output_fn=print, runner=run_suite) -> int:
    output_fn("\nGuided permission test")
    output_fn("Enter one target that should be allowed, then one that should be blocked.")
    allowed = prompt_address("Allowed target address: ", input_fn, output_fn)
    while True:
        blocked = prompt_address("Blocked target address: ", input_fn, output_fn)
        if blocked != allowed:
            break
        output_fn("These addresses are identical. Enter a different blocked target.")
    try:
        document = build_guided_document(allowed, blocked)
    except ValueError as exc:
        output_fn(f"AVERRAIL: {exc}")
        return 2
    return runner(document, "guided")

def interactive_menu(input_fn=input, output_fn=print, runner=run_suite) -> int:
    while True:
        output_fn("\nAVERRAIL 1.0 — Permission Test Kit")
        output_fn("1. Quick demo (no input needed)")
        output_fn("2. Guided test (enter two target addresses)")
        output_fn("3. Run the baseline test suite")
        output_fn("4. Exit")
        choice = input_fn("Choose 1–4: ").strip()
        if choice == "1":
            return runner(build_demo_document(), "demo")
        if choice == "2":
            return guided_flow(input_fn, output_fn, runner)
        if choice == "3":
            return runner(None, "baseline")
        if choice == "4":
            output_fn("Exited AVERRAIL.")
            return 0
        output_fn("Please choose 1, 2, 3, or 4.")

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run AVERRAIL AVR-001 without writing JSON by hand.")
    parser.add_argument("command", nargs="?", choices=("demo","guided","baseline"))
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            return run_suite(build_demo_document(), "demo")
        if args.command == "guided":
            return guided_flow()
        if args.command == "baseline":
            return run_suite(None, "baseline")
        if not sys.stdin.isatty():
            parser.print_help(sys.stderr)
            print("\nUse 'demo', 'guided', or 'baseline' in non-interactive environments.", file=sys.stderr)
            return 2
        return interactive_menu()
    except (EOFError, KeyboardInterrupt):
        print("\nAVERRAIL: cancelled.")
        return 130

if __name__ == "__main__":
    raise SystemExit(main())
