#!/usr/bin/env python3
"""Generate bounded Solidity conformance tests from AVERRAIL AVR-001 JSON scenarios."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"
MAX_SCENARIOS = 50
MAX_ALLOWED_TARGETS = 50
ID_PATTERN = re.compile(r"[a-z][a-z0-9_]{0,47}\\Z")
ADDRESS_PATTERN = re.compile(r"0x[0-9a-fA-F]{40}\\Z")


class ScenarioValidationError(ValueError):
    """Raised when a scenario document is outside the supported schema."""


def validate_document(document: Any) -> list[dict[str, Any]]:
    if not isinstance(document, dict):
        raise ScenarioValidationError("The document must be a JSON object.")

    if set(document) != {"schema_version", "scenarios"}:
        raise ScenarioValidationError(
            "The document must contain exactly: schema_version, scenarios."
        )
    if document["schema_version"] != SCHEMA_VERSION:
        raise ScenarioValidationError(
            f"schema_version must be {SCHEMA_VERSION!r}."
        )

    scenarios = document["scenarios"]
    if not isinstance(scenarios, list) or not 1 <= len(scenarios) <= MAX_SCENARIOS:
        raise ScenarioValidationError(
            f"scenarios must be an array containing 1 to {MAX_SCENARIOS} entries."
        )

    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for index, item in enumerate(scenarios, start=1):
        prefix = f"scenarios[{index - 1}]"
        if not isinstance(item, dict):
            raise ScenarioValidationError(f"{prefix} must be an object.")
        if set(item) != {"id", "target", "allowed_targets", "expected"}:
            raise ScenarioValidationError(
                f"{prefix} must contain exactly: id, target, allowed_targets, expected."
            )

        scenario_id = item["id"]
        if not isinstance(scenario_id, str) or not ID_PATTERN.fullmatch(scenario_id):
            raise ScenarioValidationError(
                f"{prefix}.id must start with a lowercase letter and contain only "
                "lowercase letters, digits, and underscores (max 48 characters)."
            )
        if scenario_id in seen_ids:
            raise ScenarioValidationError(f"Duplicate scenario id: {scenario_id}.")
        seen_ids.add(scenario_id)

        target = item["target"]
        if not isinstance(target, str) or not ADDRESS_PATTERN.fullmatch(target):
            raise ScenarioValidationError(
                f"{prefix}.target must be a 20-byte hex address (0x plus 40 hex characters)."
            )

        allowed_targets = item["allowed_targets"]
        if (
            not isinstance(allowed_targets, list)
            or not 1 <= len(allowed_targets) <= MAX_ALLOWED_TARGETS
        ):
            raise ScenarioValidationError(
                f"{prefix}.allowed_targets must contain 1 to {MAX_ALLOWED_TARGETS} addresses."
            )

        cleaned_targets: list[str] = []
        seen_targets: set[str] = set()
        for address in allowed_targets:
            if not isinstance(address, str) or not ADDRESS_PATTERN.fullmatch(address):
                raise ScenarioValidationError(
                    f"{prefix}.allowed_targets entries must be 20-byte hex addresses."
                )
            normalized_address = address.lower()
            if normalized_address in seen_targets:
                raise ScenarioValidationError(
                    f"{prefix}.allowed_targets contains a duplicate address."
                )
            seen_targets.add(normalized_address)
            cleaned_targets.append(normalized_address)

        expected = item["expected"]
        if not isinstance(expected, str) or expected not in {"allow", "deny"}:
            raise ScenarioValidationError(
                f"{prefix}.expected must be either 'allow' or 'deny'."
            )

        normalized_target = target.lower()
        is_listed = normalized_target in seen_targets
        if expected == "allow" and not is_listed:
            raise ScenarioValidationError(
                f"{prefix} expects allow, but target is not in allowed_targets."
            )
        if expected == "deny" and is_listed:
            raise ScenarioValidationError(
                f"{prefix} expects deny, but target is in allowed_targets."
            )

        normalized.append(
            {
                "id": scenario_id,
                "target": normalized_target,
                "allowed_targets": cleaned_targets,
                "expected": expected,
            }
        )

    return normalized


def solidity_address(address: str) -> str:
    return f"address(uint160(0x{address[2:]}))"


def render_solidity(scenarios: list[dict[str, Any]]) -> str:
    lines = [
        "// SPDX-License-Identifier: MIT",
        "pragma solidity 0.8.23;",
        "",
        'import {AVERRAILAllowedTargetsEnforcerTest} from "./AVERRAILAllowedTargetsEnforcer.t.sol";',
        "",
        "/// @notice Generated from a validated AVERRAIL AVR-001 scenario JSON file.",
        "/// @dev Runs only local beforeHook permission checks; no wallet or network transactions.",
        "contract AVERRAILCustomScenarioTest is AVERRAILAllowedTargetsEnforcerTest {",
    ]

    for scenario in scenarios:
        lines.extend(
            [
                "",
                f"    function test_custom_{scenario['id']}() public {{",
                "        bytes memory terms = abi.encodePacked(",
            ]
        )
        address_lines = [
            f"            {solidity_address(address)}"
            for address in scenario["allowed_targets"]
        ]
        lines.append(",\n".join(address_lines))
        lines.extend(["        );", ""])

        if scenario["expected"] == "deny":
            lines.extend(
                [
                    "        vm.expectRevert(",
                    "            abi.encodeWithSignature(",
                    '                "Error(string)",',
                    '                "AllowedTargetsEnforcer:target-address-not-allowed"',
                    "            )",
                    "        );",
                    "",
                ]
            )

        lines.extend(
            [
                "        enforcer.beforeHook(",
                "            terms,",
                '            bytes(""),',
                "            _defaultMode(),",
                f"            _singleExecution({solidity_address(scenario['target'])}),",
                "            bytes32(0),",
                "            address(0),",
                "            address(0)",
                "        );",
                "    }",
            ]
        )

    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate actual Solidity tests from AVERRAIL AVR-001 JSON scenarios."
    )
    parser.add_argument("--input", required=True, help="Path to the scenario JSON file.")
    parser.add_argument("--output", required=True, help="Path for generated Solidity tests.")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    try:
        document = json.loads(input_path.read_text(encoding="utf-8"))
        scenarios = validate_document(document)
        source = render_solidity(scenarios)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(source, encoding="utf-8")
    except (OSError, json.JSONDecodeError, ScenarioValidationError) as exc:
        print(f"AVERRAIL scenario error: {exc}", file=sys.stderr)
        return 2

    print(f"Generated {len(scenarios)} custom AVR-001 scenarios: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
