#!/usr/bin/env python3
"""Validate AVERRAIL contribution attestations without third-party dependencies.

This checks structure and basic semantics only. It does not prove evidence truth,
independent adoption, authorship, or security quality; those require human review.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCHEMA_VERSION = "averrail.contribution-attestation.v0.1"
SCHEMA_VERSION_V2 = "averrail.contribution-attestation.v0.2"
CONTRIBUTOR_ID_RE = re.compile(r"^urn:averrail:contributor:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
ID_RE = re.compile(r"^avc-[0-9a-f]{16}$")
HANDLE_RE = re.compile(r"^[A-Za-z0-9-]{1,39}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
SHA_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
CATEGORIES = {
    "test_pack", "adapter", "integration", "security_research",
    "maintenance", "documentation", "community",
}
CONTRIBUTION_TYPES = {"created", "tested", "adopted", "maintained", "enabled"}
EVIDENCE_KINDS = {
    "pull_request", "issue", "test_report", "release",
    "independent_adoption", "review", "documentation",
}
TOP_LEVEL_KEYS = {
    "schema_version", "id", "contributor", "contribution", "evidence", "verification",
}


def is_https_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc) and not parsed.username and not parsed.password


def is_iso_datetime(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def validate_record(record: Any) -> list[str]:
    """Return validation errors for one attestation object."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["record must be a JSON object"]

    extra = set(record) - TOP_LEVEL_KEYS
    missing = TOP_LEVEL_KEYS - set(record)
    if extra:
        errors.append(f"unsupported top-level fields: {', '.join(sorted(extra))}")
    if missing:
        errors.append(f"missing top-level fields: {', '.join(sorted(missing))}")
    schema_version = record.get("schema_version")
    if not isinstance(schema_version, str) or schema_version not in {SCHEMA_VERSION, SCHEMA_VERSION_V2}:
        errors.append(f"schema_version must be {SCHEMA_VERSION!r} or {SCHEMA_VERSION_V2!r}")

    record_id = record.get("id")
    if not isinstance(record_id, str) or not ID_RE.fullmatch(record_id):
        errors.append("id must match avc- followed by 16 lowercase hexadecimal characters")

    contributor = record.get("contributor")
    if not isinstance(contributor, dict):
        errors.append("contributor must be an object")
    elif schema_version == SCHEMA_VERSION:
        if set(contributor) - {"github_handle", "display_name", "profile_url"}:
            errors.append("contributor contains unsupported fields")
        handle = contributor.get("github_handle")
        if not isinstance(handle, str) or not HANDLE_RE.fullmatch(handle):
            errors.append("contributor.github_handle must be a valid GitHub-style handle")
        profile_url = contributor.get("profile_url")
        if profile_url is not None and (
            not is_https_url(profile_url) or not profile_url.lower().startswith("https://github.com/")
        ):
            errors.append("contributor.profile_url must be an HTTPS GitHub profile URL")
        display_name = contributor.get("display_name")
        if display_name is not None and (
            not isinstance(display_name, str) or not display_name.strip() or len(display_name) > 80
        ):
            errors.append("contributor.display_name must contain 1-80 characters")
    else:
        if set(contributor) - {"contributor_id", "display_name"}:
            errors.append("contributor contains unsupported fields for v0.2")
        contributor_id = contributor.get("contributor_id")
        if not isinstance(contributor_id, str) or not CONTRIBUTOR_ID_RE.fullmatch(contributor_id):
            errors.append("contributor.contributor_id must be a valid AVERRAIL portable contributor ID")
        display_name = contributor.get("display_name")
        if display_name is not None and (
            not isinstance(display_name, str) or not display_name.strip() or len(display_name) > 80
        ):
            errors.append("contributor.display_name must contain 1-80 characters")

    contribution = record.get("contribution")
    contribution_types: set[str] = set()
    if not isinstance(contribution, dict):
        errors.append("contribution must be an object")
    else:
        allowed = {
            "category", "title", "summary", "contribution_types",
            "repository", "artifact_path", "commit_sha",
        }
        if set(contribution) - allowed:
            errors.append("contribution contains unsupported fields")
        for key in allowed:
            if key not in contribution:
                errors.append(f"contribution.{key} is required")

        category = contribution.get("category")
        if not isinstance(category, str) or category not in CATEGORIES:
            errors.append("contribution.category is not a supported category")
        title = contribution.get("title")
        if not isinstance(title, str) or not 5 <= len(title.strip()) <= 120:
            errors.append("contribution.title must contain 5-120 non-blank characters")
        summary = contribution.get("summary")
        if not isinstance(summary, str) or not 20 <= len(summary.strip()) <= 1200:
            errors.append("contribution.summary must contain 20-1200 non-blank characters")

        raw_types = contribution.get("contribution_types")
        if not isinstance(raw_types, list) or not raw_types:
            errors.append("contribution.contribution_types must be a non-empty array")
        else:
            string_types = [item for item in raw_types if isinstance(item, str)]
            if len(string_types) != len(set(string_types)):
                errors.append("contribution.contribution_types must not contain duplicates")
            if len(string_types) != len(raw_types) or any(item not in CONTRIBUTION_TYPES for item in string_types):
                errors.append("contribution.contribution_types contains unsupported values")
            contribution_types = set(string_types)

        repository = contribution.get("repository")
        if schema_version == SCHEMA_VERSION_V2:
            if not is_https_url(repository):
                errors.append("v0.2 contribution.repository must be an HTTPS repository URL")
        elif not isinstance(repository, str) or not REPO_RE.fullmatch(repository):
            errors.append("v0.1 contribution.repository must use owner/repository format")

        artifact_path = contribution.get("artifact_path")
        if not isinstance(artifact_path, str) or not artifact_path.strip():
            errors.append("contribution.artifact_path is required")
        elif (
            artifact_path.startswith(("/", "\\"))
            or "\\" in artifact_path
            or any(part in {"", ".", ".."} for part in artifact_path.split("/"))
            or any(ord(char) < 32 for char in artifact_path)
        ):
            errors.append("contribution.artifact_path must be a safe repository-relative path")

        commit_sha = contribution.get("commit_sha")
        if not isinstance(commit_sha, str) or not SHA_RE.fullmatch(commit_sha):
            errors.append("contribution.commit_sha must be a 40- or 64-character lowercase Git object hash")

    evidence = record.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        errors.append("evidence must be a non-empty array")
        evidence = []
    has_adoption_evidence = False
    for index, item in enumerate(evidence):
        prefix = f"evidence[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        allowed = {"kind", "url", "description", "independent_project", "independent_project_url"}
        if set(item) - allowed:
            errors.append(f"{prefix} contains unsupported fields")
        kind = item.get("kind")
        if not isinstance(kind, str) or kind not in EVIDENCE_KINDS:
            errors.append(f"{prefix}.kind is not supported")
        if kind == "independent_adoption":
            has_adoption_evidence = True
            project = item.get("independent_project")
            if not isinstance(project, str) or len(project.strip()) < 2:
                errors.append(f"{prefix}.independent_project is required for adoption evidence")
            if not is_https_url(item.get("independent_project_url")):
                errors.append(f"{prefix}.independent_project_url must be an HTTPS URL")
        if not is_https_url(item.get("url")):
            errors.append(f"{prefix}.url must be an HTTPS URL")
        description = item.get("description")
        if not isinstance(description, str) or not 8 <= len(description.strip()) <= 400:
            errors.append(f"{prefix}.description must contain 8-400 non-blank characters")

    if "adopted" in contribution_types and not has_adoption_evidence:
        errors.append("an adopted contribution requires independent_adoption evidence")

    verification = record.get("verification")
    if not isinstance(verification, dict):
        errors.append("verification must be an object")
    else:
        reviewer_field = "reviewed_by" if schema_version == SCHEMA_VERSION else "reviewed_by_contributor_id"
        allowed = {"status", reviewer_field, "reviewed_at", "review_url", "checks", "reason"}
        if set(verification) - allowed:
            errors.append("verification contains unsupported fields")
        status = verification.get("status")
        if not isinstance(status, str) or status not in {"submitted", "verified", "rejected"}:
            errors.append("verification.status must be submitted, verified, or rejected")
        elif status == "submitted":
            if set(verification) != {"status"}:
                errors.append("submitted records must not include reviewer fields")
        else:
            reviewer = verification.get(reviewer_field)
            reviewer_valid = (
                isinstance(reviewer, str) and HANDLE_RE.fullmatch(reviewer)
                if schema_version == SCHEMA_VERSION
                else isinstance(reviewer, str) and CONTRIBUTOR_ID_RE.fullmatch(reviewer)
            )
            if not reviewer_valid:
                errors.append(f"verified/rejected records require a valid verification.{reviewer_field}")
            if not is_iso_datetime(verification.get("reviewed_at")):
                errors.append("verified/rejected records require an ISO-8601 verification.reviewed_at")
            if not is_https_url(verification.get("review_url")):
                errors.append("verified/rejected records require an HTTPS verification.review_url")
            if status == "verified":
                checks = verification.get("checks")
                if not isinstance(checks, list) or not checks or any(
                    not isinstance(item, str) or len(item.strip()) < 4 for item in checks
                ):
                    errors.append("verified records require non-empty verification.checks")
                if "reason" in verification:
                    errors.append("verified records must not include verification.reason")
            if status == "rejected":
                reason = verification.get("reason")
                if not isinstance(reason, str) or len(reason.strip()) < 8:
                    errors.append("rejected records require a verification.reason of at least 8 characters")
                if "checks" in verification:
                    errors.append("rejected records must not include verification.checks")

    return errors


def collect_json_files(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(f"path does not exist: {path}")
        if path.is_dir():
            files.extend(sorted(path.rglob("*.json")))
        elif path.suffix.lower() == ".json":
            files.append(path)
        else:
            raise ValueError(f"expected a JSON file or directory: {path}")
    return sorted(set(files))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate AVERRAIL contribution attestation JSON records.")
    parser.add_argument("paths", nargs="+", help="attestation JSON files or directories containing records")
    args = parser.parse_args(argv)
    try:
        files = collect_json_files([Path(item) for item in args.paths])
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if not files:
        print("No contribution records found; the registry is ready for its first submission.")
        return 0

    seen_ids: dict[str, Path] = {}
    failures = 0
    for path in files:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            print(f"{path}: cannot read valid UTF-8 JSON: {exc}", file=sys.stderr)
            failures += 1
            continue
        errors = validate_record(record)
        if isinstance(record, dict):
            record_id = record.get("id")
            if isinstance(record_id, str):
                if record_id in seen_ids:
                    errors.append(f"duplicate attestation id also used in {seen_ids[record_id]}")
                else:
                    seen_ids[record_id] = path
        if errors:
            failures += 1
            for error in errors:
                print(f"{path}: {error}", file=sys.stderr)
        else:
            print(f"OK {path}")
    if failures:
        print(f"Validation failed: {failures} record(s) need attention.", file=sys.stderr)
        return 1
    print(f"Validated {len(files)} contribution record(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
