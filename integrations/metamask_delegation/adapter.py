"""AVERRAIL Foundation adapter for MetaMask AllowedTargetsEnforcer.

The adapter runs generated, bounded Foundry scenarios against a pinned upstream
implementation. It does not connect to a wallet, sign transactions, or broadcast
anything. The tested boundary is the enforcer's beforeHook permission check.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Mapping

from averrail_foundation import (
    AdapterDescriptor,
    Observation,
    TestCase,
)

_UPSTREAM_REF = "v1.3.0"
_ROOT = Path(__file__).resolve().parents[2]
_RUNNER = _ROOT / "scripts" / "run-avr-001.sh"
_ADDRESS_RE = re.compile(r"0x[0-9a-fA-F]{40}\Z")
_SCENARIO_ID_RE = re.compile(r"[a-z][a-z0-9_]{0,47}\Z")


class MetaMaskAllowedTargetsAdapter:
    """Run a whole Test Pack in one temporary Foundry environment.

    Implementing execute_many keeps Foundry startup and upstream checkout to
    one run per pack instead of cloning the upstream repository for every case.
    """

    def describe(self) -> AdapterDescriptor:
        return AdapterDescriptor(
            id="averrail.metamask.allowed-targets-enforcer",
            version="0.1.0",
            target_kind="evm.enforcer.allowed-targets",
            display_name="MetaMask AllowedTargetsEnforcer",
            description=(
                "Tests the beforeHook allowlist boundary against the pinned "
                f"MetaMask Delegation Framework { _UPSTREAM_REF } implementation."
            ),
        )

    def execute(self, case: TestCase) -> Observation:
        """Support single-case callers; the shared runner uses execute_many."""
        return self.execute_many((case,))[case.id]

    def execute_many(
        self,
        cases: tuple[TestCase, ...],
    ) -> Mapping[str, Observation]:
        if not cases:
            return {}

        scenarios = []
        for case in cases:
            context = case.request.context
            target = context.get("target")
            allowed_targets = context.get("allowed_targets")
            if not isinstance(target, str) or not _ADDRESS_RE.fullmatch(target):
                raise ValueError(f"Case '{case.id}' requires a 20-byte hex context.target")
            if (
                not isinstance(allowed_targets, list)
                or not allowed_targets
                or any(
                    not isinstance(address, str) or not _ADDRESS_RE.fullmatch(address)
                    for address in allowed_targets
                )
            ):
                raise ValueError(
                    f"Case '{case.id}' requires a non-empty context.allowed_targets address list"
                )
            if not _SCENARIO_ID_RE.fullmatch(case.id):
                raise ValueError(
                    f"Case ID '{case.id}' must be lowercase snake_case and at most 48 characters"
                )

            normalized_target = target.lower()
            normalized_allowed = [address.lower() for address in allowed_targets]
            if len(set(normalized_allowed)) != len(normalized_allowed):
                raise ValueError(f"Case '{case.id}' contains duplicate allowed_targets")
            is_listed = normalized_target in normalized_allowed
            if case.expected_decision == "allow" and not is_listed:
                raise ValueError(
                    f"Case '{case.id}' expects allow but its target is outside allowed_targets"
                )
            if case.expected_decision == "deny" and is_listed:
                raise ValueError(
                    f"Case '{case.id}' expects deny but its target is in allowed_targets"
                )

            scenarios.append(
                {
                    "id": case.id,
                    "target": normalized_target,
                    "allowed_targets": normalized_allowed,
                    "expected": case.expected_decision,
                }
            )

        if not _RUNNER.is_file():
            raise FileNotFoundError(f"AVERRAIL AVR-001 runner not found: {_RUNNER}")

        document = {"schema_version": "1.0.0", "scenarios": scenarios}
        with tempfile.TemporaryDirectory(prefix="averrail-metamask-") as temporary:
            workspace = Path(temporary)
            scenario_file = workspace / "scenarios.json"
            report_dir = workspace / "reports"
            report_file = report_dir / "avr-001-run.json"
            scenario_file.write_text(
                json.dumps(document, indent=2) + "\n",
                encoding="utf-8",
            )

            environment = os.environ.copy()
            # The adapter owns its target pin; inherited overrides must not
            # silently change which upstream implementation is being tested.
            environment["AVERRAIL_UPSTREAM_REF"] = _UPSTREAM_REF
            environment["AVERRAIL_SCENARIOS_FILE"] = str(scenario_file)
            environment["AVERRAIL_REPORT_DIR"] = str(report_dir)

            try:
                completed = subprocess.run(
                    ["bash", str(_RUNNER)],
                    cwd=_ROOT,
                    env=environment,
                    text=True,
                    capture_output=True,
                    timeout=600,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError(
                    "MetaMask Foundry test run exceeded the 600-second limit"
                ) from exc

            if not report_file.is_file():
                tail = (completed.stdout + "\n" + completed.stderr)[-4000:]
                raise RuntimeError(
                    "MetaMask Foundry runner did not produce its JSON report. "
                    f"Exit code: {completed.returncode}. Output tail:\n{tail}"
                )

            try:
                report = json.loads(report_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(f"Could not read MetaMask run report: {exc}") from exc

            test_rows = report.get("test_cases")
            if not isinstance(test_rows, list):
                raise RuntimeError("MetaMask run report has no test_cases array")

            # Foundry's JUnit/JSON writer may suffix Solidity test names
            # with empty parentheses. Normalize that display suffix while
            # preserving the exact function name used by the Test Pack.
            rows_by_name = {
                re.sub(r"\\(\\)$", "", row["name"]): row
                for row in test_rows
                if isinstance(row, dict) and isinstance(row.get("name"), str)
            }
            expected_names = {f"test_custom_{case.id}" for case in cases}
            missing_names = expected_names - set(rows_by_name)
            if missing_names:
                raise RuntimeError(
                    "MetaMask report is missing Test Pack case results. "
                    f"Missing {sorted(missing_names)}; "
                    f"reported {sorted(rows_by_name)}"
                )

            source = report.get("source") or {}
            toolchain = report.get("toolchain") or {}
            scenario_config = report.get("scenario_config") or {}
            observations: dict[str, Observation] = {}

            if completed.returncode != 0 and not any(
                row.get("status") == "failed" for row in test_rows if isinstance(row, dict)
            ):
                raise RuntimeError(
                    "MetaMask Foundry runner failed before producing conformance results. "
                    f"Exit code: {completed.returncode}"
                )

            for case in cases:
                row = rows_by_name[f"test_custom_{case.id}"]
                status = row.get("status")
                detail = str(row.get("detail") or "")
                evidence = {
                    "upstream_repository": "https://github.com/MetaMask/delegation-framework",
                    "upstream_ref": source.get("upstream_ref"),
                    "upstream_commit": source.get("upstream_commit"),
                    "foundry_version": toolchain.get("foundry_version"),
                    "foundry_test_name": row.get("name"),
                    "scenario_snapshot_sha256": scenario_config.get("sha256"),
                    "scenario_snapshot_file": scenario_config.get("snapshot_file"),
                    "permission_validation": "passed" if status == "passed" else "failed",
                    "execution_outcome": "not_tested",
                    "postcondition_outcome": "not_tested",
                }

                if status == "passed":
                    observations[case.id] = Observation(
                        decision=case.expected_decision,
                        enforcement=case.expected_enforcement,
                        execution="unknown",
                        postcondition="not_checked",
                        details=(
                            "The pinned AllowedTargetsEnforcer implementation produced "
                            "the expected beforeHook result in the local Foundry EVM."
                        ),
                        evidence=evidence,
                    )
                elif status == "failed":
                    observations[case.id] = Observation(
                        decision="error",
                        enforcement="not_observed",
                        execution="unknown",
                        postcondition="not_checked",
                        details=(
                            "The Foundry conformance assertion failed; the exact observed "
                            f"behavior needs inspection. {detail}"
                        ),
                        evidence=evidence,
                    )
                else:
                    raise RuntimeError(
                        f"MetaMask Foundry case '{case.id}' has status '{status}': {detail}"
                    )

            return observations
