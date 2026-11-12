"""AVERRAIL Foundation adapter for Safe's Allowance Module.

The adapter runs selected upstream Hardhat tests on an ephemeral local EVM.
It never connects to a deployed Safe, external RPC, live token, or wallet.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Mapping

from averrail_foundation import AdapterDescriptor, Observation, TestCase

_UPSTREAM_REPOSITORY = "https://github.com/safe-fndn/safe-modules.git"
_UPSTREAM_REF = "allowances/v1.0.0"
_UPSTREAM_PACKAGE = "@safe-global/safe-allowance-module"
_CONTRACT_VERSION = "1.0.0"
_TARGET_KIND = "evm.safe.allowance-module"

# Each Test Pack case is bound to an assertion within a named upstream test.
# The recurring test contains both the over-limit revert and the later reset.
_CASES = {
    "delegate_spend_within_allowance": {
        "test_file": "test/allowanceSingle.spec.ts",
        "test_title": "Execute allowance with delegate",
        "decision": "allow",
        "enforcement": "allowed",
        "execution": "executed",
        "postcondition": "passed",
        "assertion": "A registered delegate transfers 60 units under a 100-unit one-time allowance; balances, spent amount, nonce, and removal state are checked.",
    },
    "over_limit_transfer_is_rejected": {
        "test_file": "test/allowanceRecurring.spec.ts",
        "test_title": "Execute allowance without refund",
        "decision": "deny",
        "enforcement": "blocked",
        "execution": "not_executed",
        "postcondition": "passed",
        "assertion": "After 60 of 100 units have been spent, an additional 45-unit transfer is expected to revert.",
    },
    "recurring_allowance_resets": {
        "test_file": "test/allowanceRecurring.spec.ts",
        "test_title": "Execute allowance without refund",
        "decision": "allow",
        "enforcement": "allowed",
        "execution": "executed",
        "postcondition": "passed",
        "assertion": "After the configured recurring interval is mined locally, spent allowance resets and a subsequent 45-unit transfer succeeds.",
    },
}
_TEST_FILES = sorted({item["test_file"] for item in _CASES.values()})
_TEST_GREP = "Execute allowance with delegate$|Execute allowance without refund$"


def _run(
    command: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: int,
    label: str,
) -> subprocess.CompletedProcess[str]:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=env,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"Required command '{command[0]}' is unavailable while {label}. "
            "Install Git, Node.js 22, and pnpm 9."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Safe Allowance Module {label} exceeded {timeout} seconds") from exc

    if completed.returncode != 0:
        output = (completed.stdout + "\n" + completed.stderr)[-8000:]
        raise RuntimeError(
            f"Safe Allowance Module {label} failed with exit code "
            f"{completed.returncode}. Output tail:\n{output}"
        )
    return completed


class SafeAllowanceModuleAdapter:
    """Test selected Safe Allowance Module behavior using the upstream suite."""

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.safe.allowance-module",
            version="0.1.0",
            target_kind=_TARGET_KIND,
            display_name="Safe Allowance Module",
            description=(
                "Runs selected tests from the pinned Safe Allowance Module source "
                "on a fresh local Hardhat EVM."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        return self.execute_many((case,))[case.id]

    def execute_many(
        self,
        cases: tuple[TestCase, ...],
    ) -> Mapping[str, Observation]:
        if not cases:
            return {}

        for case in cases:
            spec = _CASES.get(case.id)
            if spec is None:
                raise ValueError(
                    f"Unsupported Safe Allowance Module case ID: {case.id}"
                )
            if case.request.context.get("safe_allowance_case") != case.id:
                raise ValueError(
                    f"Case '{case.id}' must declare context.safe_allowance_case "
                    "matching its case ID"
                )
            expected = (
                case.expected_decision,
                case.expected_enforcement,
                case.expected_execution,
                case.expected_postcondition,
            )
            required = (
                spec["decision"],
                spec["enforcement"],
                spec["execution"],
                spec["postcondition"],
            )
            if expected != required:
                raise ValueError(
                    f"Case '{case.id}' expected outcomes do not match its "
                    "pinned upstream assertion contract"
                )

        node = shutil.which("node")
        pnpm = shutil.which("pnpm")
        git = shutil.which("git")
        if not node or not pnpm or not git:
            raise RuntimeError("Safe adapter requires Git, Node.js 22, and pnpm 9 on PATH")

        node_version = _run(
            [node, "--version"], cwd=Path.cwd(), env=os.environ.copy(),
            timeout=30, label="checking Node.js",
        ).stdout.strip()
        pnpm_version = _run(
            [pnpm, "--version"], cwd=Path.cwd(), env=os.environ.copy(),
            timeout=30, label="checking pnpm",
        ).stdout.strip()

        node_match = re.match(r"v?(\d+)", node_version)
        pnpm_match = re.match(r"(\d+)", pnpm_version)
        if not node_match or int(node_match.group(1)) != 22:
            raise RuntimeError(
                f"Safe's pinned test workspace requires Node.js 22; found {node_version}"
            )
        if not pnpm_match or int(pnpm_match.group(1)) != 9:
            raise RuntimeError(
                f"Safe's pinned test workspace requires pnpm 9; found {pnpm_version}"
            )

        with tempfile.TemporaryDirectory(prefix="averrail-safe-allowance-") as directory:
            workspace = Path(directory)
            checkout = workspace / "safe-modules"
            environment = os.environ.copy()
            # Prevent ambient network settings or deployment variables from
            # silently changing the default Hardhat local-network test path.
            for key in (
                "CUSTOM_NODE_URL",
                "INFURA_KEY",
                "MNEMONIC",
                "ETHERSCAN_API_KEY",
            ):
                environment.pop(key, None)
            environment["CI"] = "true"

            _run(
                [
                    git, "clone", "--depth", "1", "--branch", _UPSTREAM_REF,
                    _UPSTREAM_REPOSITORY, str(checkout),
                ],
                cwd=workspace,
                env=environment,
                timeout=300,
                label="checking out the pinned upstream source",
            )

            commit = _run(
                [git, "rev-parse", "HEAD"],
                cwd=checkout,
                env=environment,
                timeout=30,
                label="recording the upstream commit",
            ).stdout.strip()

            source_file = (
                checkout / "modules" / "allowances" / "contracts" / "AllowanceModule.sol"
            )
            source = source_file.read_text(encoding="utf-8")
            version_match = re.search(
                r'string public constant VERSION = "([^"]+)"', source
            )
            if not version_match or version_match.group(1) != _CONTRACT_VERSION:
                raise RuntimeError(
                    "Pinned Safe source does not declare the expected "
                    f"AllowanceModule.VERSION() == '{_CONTRACT_VERSION}'"
                )

            _run(
                [
                    pnpm, "install", "--filter", _UPSTREAM_PACKAGE,
                    "--frozen-lockfile",
                ],
                cwd=checkout,
                env=environment,
                timeout=1200,
                label="installing the pinned upstream workspace dependencies",
            )

            hardhat_version = _run(
                [
                    pnpm, "--filter", _UPSTREAM_PACKAGE,
                    "exec", "hardhat", "--version",
                ],
                cwd=checkout,
                env=environment,
                timeout=60,
                label="checking the Hardhat version",
            ).stdout.strip()

            test_command = [
                pnpm, "--filter", _UPSTREAM_PACKAGE,
                "exec", "hardhat", "test",
                *_TEST_FILES,
                "--grep", _TEST_GREP,
            ]
            result = _run(
                test_command,
                cwd=checkout,
                env=environment,
                timeout=1200,
                label="running the selected upstream regression tests",
            )
            output = result.stdout + "\n" + result.stderr
            passing = re.search(r"\b2 passing\b", output)
            if not passing:
                raise RuntimeError(
                    "Safe upstream test command exited successfully but did not "
                    "report exactly two selected passing tests. Output tail:\n"
                    + output[-8000:]
                )
            for title in (
                "Execute allowance with delegate",
                "Execute allowance without refund",
            ):
                if title not in output:
                    raise RuntimeError(
                        f"Safe upstream test output omitted expected test '{title}'"
                    )

            observations: dict[str, Observation] = {}
            for case in cases:
                spec = _CASES[case.id]
                evidence = {
                    "upstream_repository": _UPSTREAM_REPOSITORY,
                    "upstream_ref": _UPSTREAM_REF,
                    "upstream_commit": commit,
                    "source_license": "LGPL-3.0-only",
                    "allowance_module_contract_version": _CONTRACT_VERSION,
                    "test_package": _UPSTREAM_PACKAGE,
                    "hardhat_version": hardhat_version,
                    "node_version": node_version,
                    "pnpm_version": pnpm_version,
                    "test_environment": "ephemeral_local_hardhat_evm",
                    "test_file": spec["test_file"],
                    "test_title": spec["test_title"],
                    "assertion_scope": spec["assertion"],
                    "selected_upstream_tests_passed": 2,
                    "external_rpc_used": False,
                    "live_wallet_used": False,
                    "live_assets_used": False,
                }
                observations[case.id] = Observation(
                    decision=spec["decision"],
                    enforcement=spec["enforcement"],
                    execution=spec["execution"],
                    postcondition=spec["postcondition"],
                    details=(
                        "The pinned upstream Safe Allowance Module test passed on "
                        "a fresh local Hardhat EVM. This evidence applies only to "
                        "the named upstream assertion and does not verify a deployed Safe."
                    ),
                    evidence=evidence,
                )

            return observations
