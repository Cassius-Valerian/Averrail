#!/usr/bin/env python3
"""Summarize pnpm audit findings that actually traverse one workspace package.

pnpm 9's audit command reports the entire workspace lockfile. This script preserves
the full scan separately and filters finding paths to the named workspace project.
It never suppresses or edits advisory IDs.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from typing import Any


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--package-json", required=True)
    parser.add_argument("--project-path", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    source = Path(args.input)
    raw = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("advisories"), dict):
        raise ValueError("pnpm audit output is not a valid JSON advisory report; refusing to call it clean.")

    manifest = json.loads(Path(args.package_json).read_text(encoding="utf-8"))
    prefix = args.project_path.rstrip("/")
    project_advisories: list[dict[str, Any]] = []
    severity = collections.Counter()
    package_versions: set[tuple[str, str]] = set()

    for advisory_key, advisory in raw["advisories"].items():
        matching_findings = []
        for finding in advisory.get("findings", []):
            paths = [
                path
                for path in finding.get("paths", [])
                if path == prefix or path.startswith(prefix + " >")
            ]
            if not paths:
                continue
            version = str(finding.get("version", "UNKNOWN"))
            matching_findings.append({
                "version": version,
                "paths": paths,
            })
            package_versions.add((str(advisory.get("module_name", "UNKNOWN")), version))

        if not matching_findings:
            continue

        level = str(advisory.get("severity", "unknown")).lower()
        severity[level] += 1
        project_advisories.append({
            "advisory_id": str(advisory.get("github_advisory_id") or advisory_key),
            "module_name": advisory.get("module_name"),
            "severity": level,
            "title": advisory.get("title"),
            "url": advisory.get("url"),
            "cves": advisory.get("cves") or [],
            "vulnerable_versions": advisory.get("vulnerable_versions"),
            "patched_versions": advisory.get("patched_versions"),
            "recommendation": advisory.get("recommendation"),
            "cvss": advisory.get("cvss"),
            "findings": matching_findings,
        })

    dependencies = manifest.get("dependencies") or {}
    optional = manifest.get("optionalDependencies") or {}
    dev_dependencies = manifest.get("devDependencies") or {}

    result = {
        "scope": {
            "upstream": "safe-fndn/safe-modules",
            "ref": "allowances/v1.0.0",
            "commit": "c95f03900bff99be090dadb9de1c74b162365485",
            "workspace_project": manifest.get("name"),
            "workspace_project_version": manifest.get("version"),
            "workspace_project_path": prefix,
        },
        "full_workspace_advisory_record_count": len(raw["advisories"]),
        "target_project_advisory_record_count": len(project_advisories),
        "target_project_severity_counts": dict(sorted(severity.items())),
        "unique_affected_package_version_count": len(package_versions),
        "direct_runtime_dependency_count": len(dependencies) + len(optional),
        "direct_dev_dependency_count": len(dev_dependencies),
        "direct_runtime_dependencies": sorted([*dependencies, *optional]),
        "direct_dev_dependencies": sorted(dev_dependencies),
        "target_project_has_declared_runtime_dependencies": bool(dependencies or optional),
        "findings": sorted(
            project_advisories,
            key=lambda item: (
                {"critical": 0, "high": 1, "moderate": 2, "low": 3}.get(item["severity"], 4),
                item["module_name"] or "",
                item["advisory_id"],
            ),
        ),
        "interpretation": (
            "These are published advisory matches on dependency paths that traverse the pinned workspace project. "
            "The pinned Allowance Module package declares its dependencies in devDependencies for local testing/building; "
            "this report does not prove that every advisory is exploitable in AVERRAIL's use. Do not treat the findings "
            "as clean or silently ignore them: review severity, actual code paths, upstream fixes, and whether the "
            "upstream toolchain is acceptable before a production integration or public security claim."
        ),
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print(
        f"Safe Allowance Module dependency audit: {len(project_advisories)} advisory records "
        f"across {len(package_versions)} package/version pairs; "
        f"severity={dict(severity)}. Full-workspace records={len(raw['advisories'])}."
    )
    if dependencies or optional:
        print("The package declares runtime dependencies; review runtime paths explicitly.")
    else:
        print("The package manifest has no direct runtime dependencies; declared dependencies are devDependencies.")
    if project_advisories:
        print("WARNING: known advisories exist in the pinned Safe test/build dependency tree; see the JSON evidence.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"pnpm audit summarizer failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
