#!/usr/bin/env python3
"""Convert Foundry JUnit XML into a versioned AVERRAIL run report."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--junit", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--upstream-ref", required=True)
    parser.add_argument("--upstream-commit", required=True)
    parser.add_argument("--averrail-commit", required=True)
    parser.add_argument("--foundry-version", required=True)
    parser.add_argument("--exit-code", required=True, type=int)
    parser.add_argument("--started-at", required=True)
    parser.add_argument("--finished-at", required=True)
    args = parser.parse_args()

    junit_path = Path(args.junit)
    output_path = Path(args.output)
    try:
        root = ElementTree.parse(junit_path).getroot()
    except (OSError, ElementTree.ParseError) as exc:
        print(f"AVERRAIL: unable to parse JUnit report: {exc}", file=sys.stderr)
        return 2

    test_cases = root.findall(".//testcase")
    case_rows = []
    failures = errors = skipped = 0
    for case in test_cases:
        failure = case.find("failure")
        error = case.find("error")
        is_skipped = case.find("skipped") is not None
        if failure is not None:
            status = "failed"
            failures += 1
            detail = failure.get("message") or (failure.text or "").strip()
        elif error is not None:
            status = "error"
            errors += 1
            detail = error.get("message") or (error.text or "").strip()
        elif is_skipped:
            status = "skipped"
            skipped += 1
            detail = ""
        else:
            status = "passed"
            detail = ""
        case_rows.append({
            "name": case.get("name", "unnamed"),
            "class": case.get("classname", ""),
            "status": status,
            "detail": detail,
        })

    total = len(test_cases)
    passed = total - failures - errors - skipped
    result = "passed" if args.exit_code == 0 and total > 0 and failures == 0 and errors == 0 and skipped == 0 else ("incomplete" if args.exit_code == 0 and total > 0 and skipped > 0 and failures == 0 and errors == 0 else "failed")
    report = {
        "schema_version": "1.0.0",
        "product": "AVERRAIL",
        "suite": "AVR-001",
        "target": "MetaMask Delegation Framework / AllowedTargetsEnforcer",
        "result": result,
        "timestamps": {
            "started_at_utc": args.started_at,
            "finished_at_utc": args.finished_at,
            "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        },
        "source": {
            "upstream_repository": "https://github.com/MetaMask/delegation-framework",
            "upstream_ref": args.upstream_ref,
            "upstream_commit": args.upstream_commit,
            "averrail_commit": args.averrail_commit,
        },
        "toolchain": {"foundry_version": args.foundry_version},
        "test_counts": {
            "total": total,
            "passed": passed,
            "failed": failures,
            "errors": errors,
            "skipped": skipped,
        },
        "layers": {
            "permission_validation": result,
            "execution_outcome": "not_tested",
            "postcondition_outcome": "not_tested",
        },
        "process": {"exit_code": args.exit_code, "junit_report": junit_path.name},
        "test_cases": case_rows,
        "limitations": [
            "This report describes only the AVR-001 assertions and the stated upstream revision.",
            "A passing permission-validation result does not establish execution success or a postcondition.",
            "This is not a security audit, certification, or guarantee of safety.",
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"AVERRAIL report status: {result} ({passed}/{total} passed)")
    if total == 0:
        print("AVERRAIL: JUnit report contains no test cases; refusing to mark the run as passed.", file=sys.stderr)
        return 3
    return 0 if result == "passed" else 1

if __name__ == "__main__":
    raise SystemExit(main())
