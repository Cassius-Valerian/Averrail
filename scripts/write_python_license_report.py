#!/usr/bin/env python3
"""Write an evidence-first license inventory for installed Python distributions.

The report preserves package metadata, classifiers, and hashes/snippets of bundled
license files. It does not infer or grant legal permission from missing metadata.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

LICENSE_NAME_RE = re.compile(r"^(?:licen[cs]e|copying|notice)(?:[._ -].*)?$", re.IGNORECASE)
MAX_LICENSE_FILE_BYTES = 2_000_000
MAX_SNIPPET_CHARS = 1200


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def license_file_evidence(dist: metadata.Distribution) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for item in dist.files or ():
        relative = str(item).replace("\\", "/")
        name = Path(relative).name
        if not LICENSE_NAME_RE.match(name):
            continue
        try:
            path = Path(dist.locate_file(item))
            if not path.is_file() or path.stat().st_size > MAX_LICENSE_FILE_BYTES:
                continue
            raw = path.read_bytes()
            text = raw.decode("utf-8", errors="replace")
            result.append({
                "path": relative,
                "size_bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "snippet": text[:MAX_SNIPPET_CHARS],
                "snippet_truncated": len(text) > MAX_SNIPPET_CHARS,
            })
        except (OSError, ValueError):
            continue
        if len(result) >= 8:
            break
    return result


def package_record(dist: metadata.Distribution) -> dict[str, Any]:
    md = dist.metadata
    name = md.get("Name") or "UNKNOWN"
    version = md.get("Version") or "UNKNOWN"
    license_expression = md.get("License-Expression")
    raw_license = md.get("License")
    classifiers = [
        value for value in (md.get_all("Classifier") or [])
        if value.lower().startswith("license ::")
    ]
    files = license_file_evidence(dist)
    return {
        "name": name,
        "version": version,
        "license_expression": license_expression or None,
        "license_metadata": raw_license.strip() if raw_license and raw_license.strip() else None,
        "license_classifiers": classifiers,
        "license_file_evidence": files,
        "license_status": (
            "metadata-declared" if license_expression or (raw_license and raw_license.strip()) or classifiers
            else "needs-manual-review" if files
            else "unknown-no-license-metadata-or-file"
        ),
        "home_page": md.get("Home-page"),
        "project_urls": md.get_all("Project-URL") or [],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    records = [package_record(dist) for dist in metadata.distributions()]
    records.sort(key=lambda row: (row["name"].lower(), row["version"]))
    if not records:
        raise RuntimeError("No installed Python distributions found; refusing to write empty report.")

    unknown = [row for row in records if row["license_status"] == "unknown-no-license-metadata-or-file"]
    manual = [row for row in records if row["license_status"] == "needs-manual-review"]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "python": sys.version,
        "distribution_count": len(records),
        "needs_manual_review_count": len(manual),
        "unknown_license_count": len(unknown),
        "distributions": records,
        "needs_manual_review": [
            {"name": r["name"], "version": r["version"], "license_files": r["license_file_evidence"]}
            for r in manual
        ],
        "unknown_license_distributions": [
            {"name": r["name"], "version": r["version"]}
            for r in unknown
        ],
        "note": "Metadata and bundled license files are evidence, not legal determinations. Review ambiguous, non-SPDX, or missing license information before redistribution.",
    }
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"Wrote {len(records)} Python package records; "
        f"{len(manual)} require license-text review and {len(unknown)} have no license metadata/file."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"license inventory failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
