#!/usr/bin/env python3
"""Unified local developer commands for AVERRAIL (Python standard library only)."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
SUITES = ("core", "runtime", "runtime-safe", "a2a", "mcp", "metamask", "safe")


@dataclass(frozen=True)
class Step:
    label: str
    command: tuple[str, ...] | None = None
    python_paths: tuple[str, ...] = ()
    environment: tuple[tuple[str, str], ...] = ()


def build_pythonpath(*relative_paths: str) -> str:
    entries = [str((ROOT / item).resolve()) for item in relative_paths]
    existing = os.environ.get("PYTHONPATH")
    if existing:
        entries.append(existing)
    return os.pathsep.join(entries)


def step(label: str, *command: str, paths: tuple[str, ...] = (),
         env: tuple[tuple[str, str], ...] = ()) -> Step:
    return Step(label, tuple(command), paths, env)


def build_suite_plan(suite: str) -> tuple[Step, ...]:
    if suite == "core":
        return (
            step("Python CLI and report tests", PYTHON, "-m", "unittest", "discover", "-s", "tests/python", "-v", paths=("sdk",)),
            step("Foundation SDK contract tests", PYTHON, "-m", "unittest", "discover", "-s", "tests/foundation", "-v", paths=("sdk",)),
            step("Contribution protocol tests", PYTHON, "-m", "unittest", "discover", "-s", "tests/community", "-v"),
            step("Contribution registry validation", PYTHON, "scripts/validate_contribution.py", "community/registry/records"),
            step("ERC-7715 adapter tests", PYTHON, "-m", "unittest", "tests.integrations.test_erc7715_wallet_adapter", "-v", paths=("sdk", ".")),
            step(
                "ERC-7715 conformance pack",
                PYTHON, "-m", "averrail_foundation", "run",
                "integrations/erc7715_wallet/test-pack.json",
                "--adapter", "integrations.erc7715_wallet:ERC7715WalletAdapter",
                "--output", "reports/dev/erc7715-provider.json",
                "--evidence-output", "reports/dev/erc7715-provider.evidence.json",
                paths=("sdk", "."),
            ),
            Step("Validate every bundled Test Pack"),
        )
    if suite == "runtime":
        return (
            step("Runtime unit and MCP gateway tests", PYTHON, "-m", "unittest", "discover", "-s", "tests/runtime", "-v", paths=("runtime", "sdk", ".")),
            step("Runtime MCP proxy conformance pack", PYTHON, "-m", "averrail_foundation", "run", "integrations/runtime_mcp_proxy/test-pack.json", "--adapter", "integrations.runtime_mcp_proxy.adapter:RuntimeMCPProxyConformanceAdapter", "--output", "reports/dev/runtime-mcp-proxy.json", paths=("runtime", "sdk", ".")),
            step("Runtime ERC-7715 Provider Bridge conformance pack", PYTHON, "-m", "averrail_foundation", "run", "integrations/runtime_erc7715/test-pack.json", "--adapter", "integrations.runtime_erc7715.adapter:RuntimeERC7715BridgeConformanceAdapter", "--output", "reports/dev/runtime-erc7715-bridge.json", "--evidence-output", "reports/dev/runtime-erc7715-bridge.evidence.json", paths=("runtime", "sdk", ".")),
        )
    if suite == "runtime-safe":
        return (
            step(
                "Runtime -> Safe Allowance Module local-EVM end-to-end conformance",
                PYTHON, "-m", "averrail_foundation", "run",
                "integrations/runtime_safe_allowance/test-pack.json",
                "--adapter", "integrations.runtime_safe_allowance:RuntimeSafeAllowanceAdapter",
                "--output", "reports/dev/runtime-safe-allowance.json",
                "--evidence-output", "reports/dev/runtime-safe-allowance.evidence.json",
                paths=("runtime", "sdk", "."),
            ),
        )
    if suite == "a2a":
        return (
            step("A2A receiver adapter tests", PYTHON, "-m", "unittest", "tests.integrations.test_a2a_adapter", "-v", paths=("sdk", ".")),
            step("A2A conformance pack", PYTHON, "-m", "averrail_foundation", "run", "integrations/a2a/test-pack.json", "--adapter", "integrations.a2a:A2AReceiverAdapter", "--output", "reports/dev/a2a-receiver.json", paths=("sdk", ".")),
        )
    if suite == "mcp":
        return (
            step("MCP Streamable HTTP adapter tests", PYTHON, "-m", "unittest", "tests.integrations.test_mcp_adapter", "-v", paths=("sdk", ".")),
            step("MCP Streamable HTTP conformance pack", PYTHON, "-m", "averrail_foundation", "run", "integrations/mcp/test-pack.json", "--adapter", "integrations.mcp:MCPAuthorizationAdapter", "--output", "reports/dev/mcp-streamable-http.json", paths=("sdk", ".")),
        )
    if suite == "metamask":
        return (
            step("MetaMask adapter tests", PYTHON, "-m", "unittest", "tests.integrations.test_metamask_adapter", "-v", paths=("sdk", ".")),
            step("MetaMask Foundation conformance pack", PYTHON, "-m", "averrail_foundation", "run", "integrations/metamask_delegation/test-pack.json", "--adapter", "integrations.metamask_delegation:MetaMaskAllowedTargetsAdapter", "--output", "reports/dev/metamask-foundation.json", paths=("sdk", ".")),
            step("AVR-001 seven-case baseline", PYTHON, "scripts/averrail.py", "baseline", env=(("AVERRAIL_REPORT_DIR", "reports/dev/avr-001-baseline"),)),
        )
    if suite == "safe":
        return (
            step("Safe Allowance Module conformance pack", PYTHON, "-m", "averrail_foundation", "run", "integrations/safe_allowance/test-pack.json", "--adapter", "integrations.safe_allowance:SafeAllowanceModuleAdapter", "--output", "reports/dev/safe-allowance.json", paths=("sdk", ".")),
        )
    raise ValueError(f"Unknown test suite: {suite}")


def module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def command_output(command: str) -> str | None:
    executable = shutil.which(command)
    if not executable:
        return None
    try:
        result = subprocess.run([executable, "--version"], cwd=ROOT, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    return result.stdout.strip().splitlines()[0] if result.stdout.strip() else "unknown"


def major_version(value: str | None) -> int | None:
    match = re.search(r"v?(\d+)", value or "")
    return int(match.group(1)) if match else None


def show_doctor() -> int:
    checks = (
        ("Python", sys.version.split()[0]),
        ("Git", command_output("git")),
        ("Foundry forge", command_output("forge")),
        ("Node.js", command_output("node")),
        ("pnpm", command_output("pnpm")),
        ("MCP SDK", "installed" if module_available("mcp") else "not installed"),
        ("A2A SDK", "installed" if module_available("a2a") else "not installed"),
        ("httpx", "installed" if module_available("httpx") else "not installed"),
        ("httpx2", "installed" if module_available("httpx2") else "not installed"),
    )
    print("AVERRAIL local environment")
    print(f"Repository: {ROOT}")
    print(f"Python executable: {PYTHON}\n")
    for name, value in checks:
        print(f"{name:<18} {value or 'not installed'}")
    print("\nCore suite: Python standard library only.")
    print("Runtime/MCP: runtime/requirements.txt")
    print("Runtime + Safe E2E: runtime/requirements.txt + Git + Node.js 22 + pnpm 9")
    print("A2A: integrations/a2a/requirements.txt")
    print("MetaMask: Git + Foundry")
    print("Safe adapter: Git + Node.js 22 + pnpm 9")
    return 0


def check_prerequisites(suite: str) -> list[str]:
    missing: list[str] = []
    if suite in {"runtime", "runtime-safe", "mcp"}:
        for name in ("mcp", "httpx2"):
            if not module_available(name):
                missing.append(f"{name} is missing; run: python scripts/averrail_dev.py install --suite {suite}")
    if suite == "runtime-safe":
        for name in ("git", "node", "pnpm"):
            if not shutil.which(name):
                missing.append(f"{name} is required on PATH")
        node_major = major_version(command_output("node"))
        pnpm_major = major_version(command_output("pnpm"))
        if node_major is not None and node_major != 22:
            missing.append(f"Runtime Safe E2E requires Node.js 22; found {node_major}")
        if pnpm_major is not None and pnpm_major != 9:
            missing.append(f"Runtime Safe E2E requires pnpm 9; found {pnpm_major}")
    if suite == "a2a":
        for name in ("a2a", "httpx"):
            if not module_available(name):
                missing.append(f"{name} is missing; run: python scripts/averrail_dev.py install --suite a2a")
    if suite == "metamask":
        for name in ("git", "forge"):
            if not shutil.which(name):
                missing.append(f"{name} is required on PATH")
    if suite == "safe":
        for name in ("git", "node", "pnpm"):
            if not shutil.which(name):
                missing.append(f"{name} is required on PATH")
        node_major, pnpm_major = major_version(command_output("node")), major_version(command_output("pnpm"))
        if node_major is not None and node_major != 22:
            missing.append(f"Safe adapter requires Node.js 22; found {node_major}")
        if pnpm_major is not None and pnpm_major != 9:
            missing.append(f"Safe adapter requires pnpm 9; found {pnpm_major}")
    return missing


def run_command(item: Step) -> bool:
    environment = os.environ.copy()
    if item.python_paths:
        environment["PYTHONPATH"] = build_pythonpath(*item.python_paths)
    environment.update(dict(item.environment))
    if item.command is None:
        return validate_test_packs()
    print(f"\n==> {item.label}\n    {' '.join(item.command)}", flush=True)
    try:
        result = subprocess.run(item.command, cwd=ROOT, env=environment, check=False)
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return False
    passed = result.returncode == 0
    print(f"{'PASS' if passed else 'FAIL'}: {item.label}", flush=True)
    return passed


def validate_test_packs() -> bool:
    packs = [ROOT / "examples/foundation/minimal-allow-deny.json"]
    packs.extend(sorted((ROOT / "integrations").glob("*/test-pack.json")))
    missing = [path for path in packs if not path.is_file()]
    if missing:
        for path in missing:
            print(f"Missing Test Pack: {path.relative_to(ROOT)}", file=sys.stderr)
        return False
    env = os.environ.copy()
    env["PYTHONPATH"] = build_pythonpath("sdk", ".")
    passed = True
    print("\n==> Validate bundled Test Packs", flush=True)
    for path in packs:
        relative = path.relative_to(ROOT).as_posix()
        print(f"    {relative}", flush=True)
        try:
            result = subprocess.run(
                [PYTHON, "-m", "averrail_foundation", "validate", relative],
                cwd=ROOT, env=env, check=False,
            )
        except OSError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            passed = False
            continue
        passed = passed and result.returncode == 0
    print(f"{'PASS' if passed else 'FAIL'}: bundled Test Pack validation", flush=True)
    return passed


def run_suite(suite: str) -> bool:
    missing = check_prerequisites(suite)
    if missing:
        print(f"\nCannot run suite '{suite}':", file=sys.stderr)
        for item in missing:
            print(f"  - {item}", file=sys.stderr)
        return False
    print(f"\n######## AVERRAIL suite: {suite} ########", flush=True)
    passed = True
    for item in build_suite_plan(suite):
        if not run_command(item):
            passed = False
    print(f"\n{'PASS' if passed else 'FAIL'}: suite '{suite}'", flush=True)
    return passed


def install_dependencies(suite: str) -> int:
    if suite in {"runtime", "runtime-safe"}:
        requirements = ("runtime/requirements.txt",)
    elif suite == "mcp":
        requirements = ("integrations/mcp/requirements.txt",)
    elif suite == "a2a":
        requirements = ("integrations/a2a/requirements.txt",)
    else:
        requirements = ("runtime/requirements.txt", "integrations/a2a/requirements.txt")
    command = [PYTHON, "-m", "pip", "install"]
    for path in requirements:
        command.extend(("-r", path))
    return 0 if run_command(Step(f"Install optional Python packages for {suite}", tuple(command))) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="averrail-dev", description="Unified local AVERRAIL developer commands.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="show local tool and Python package availability")
    commands.add_parser("validate", help="validate all bundled Test Packs and contribution records")
    install = commands.add_parser("install", help="install optional Python dependencies")
    install.add_argument("--suite", choices=("runtime", "runtime-safe", "a2a", "mcp", "all"), default="all")
    test = commands.add_parser("test", help="run tests by component")
    test.add_argument("--suite", choices=(*SUITES, "all"), default="core")
    demo = commands.add_parser("demo", help="run the complete local Agent-to-Runtime walkthrough")
    demo.add_argument("--interactive-approval", action="store_true",
                      help="require a typed local approval challenge for the harmless preview tool")
    demo.add_argument("--port", type=int, default=0,
                      help="use an available loopback port (default: choose one automatically)")
    demo.add_argument("--database", help="new SQLite evidence path; existing files are never overwritten")
    demo.add_argument("--output", help="new offline HTML evidence path; existing files are never overwritten")
    demo.add_argument("--llm", action="store_true",
                      help="use a local OpenAI-compatible model endpoint instead of the deterministic client")
    demo.add_argument("--model", help="model name served by AVERRAIL_LLM_BASE_URL")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            return show_doctor()
        if args.command == "validate":
            valid_packs = validate_test_packs()
            valid_records = run_command(step("Contribution registry validation", PYTHON, "scripts/validate_contribution.py", "community/registry/records"))
            return 0 if valid_packs and valid_records else 1
        if args.command == "install":
            return install_dependencies(args.suite)
        if args.command == "test":
            suites = SUITES if args.suite == "all" else (args.suite,)
            results = [(suite, run_suite(suite)) for suite in suites]
            failed = [suite for suite, passed in results if not passed]
            if failed:
                print("Failed suites: " + ", ".join(failed), file=sys.stderr)
                return 1
            print("\nAll requested AVERRAIL suites passed.", flush=True)
            return 0
        if args.command == "demo":
            missing = check_prerequisites("runtime")
            if missing:
                print("\nCannot run the Runtime demo:", file=sys.stderr)
                for item in missing:
                    print("  - " + item, file=sys.stderr)
                return 1
            command = [PYTHON, "runtime/examples/run_local_demo.py", "--port", str(args.port)]
            if args.interactive_approval:
                command.append("--interactive-approval")
            if args.llm:
                command.append("--llm")
            if args.model:
                command.extend(("--model", args.model))
            if args.database:
                command.extend(("--database", args.database))
            if args.output:
                command.extend(("--output", args.output))
            return 0 if run_command(
                Step("One-command local Agent -> MCP -> Runtime -> Evidence demo",
                     tuple(command), python_paths=("runtime",))
            ) else 1
    except KeyboardInterrupt:
        print("\nAVERRAIL developer command cancelled.", file=sys.stderr)
        return 130
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
