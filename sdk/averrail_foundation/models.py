"""Data contracts shared by AVERRAIL test packs and adapters."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal, Mapping

Decision = Literal["allow", "deny", "not_evaluated", "error"]
Enforcement = Literal["allowed", "blocked", "not_observed"]
Execution = Literal["executed", "not_executed", "unknown"]
Postcondition = Literal["passed", "failed", "not_checked"]


@dataclass(frozen=True)
class AuthorizationRequest:
    principal: str
    action: str
    resource: str
    context: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TestCase:
    id: str
    description: str
    request: AuthorizationRequest
    expected_decision: Literal["allow", "deny"]
    expected_enforcement: Literal["allowed", "blocked"]
    expected_execution: Literal["executed", "not_executed"] | None = None
    expected_postcondition: Literal["passed", "failed"] | None = None


@dataclass(frozen=True)
class TestPack:
    schema_version: str
    id: str
    version: str
    title: str
    target_kind: str
    adapter_id: str
    cases: tuple[TestCase, ...]


@dataclass(frozen=True)
class AdapterDescriptor:
    id: str
    version: str
    target_kind: str
    display_name: str
    description: str


@dataclass(frozen=True)
class Observation:
    """What the adapter actually observed at the tested boundary."""

    decision: Decision
    enforcement: Enforcement
    execution: Execution = "unknown"
    postcondition: Postcondition = "not_checked"
    details: str = ""
    evidence: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    status: Literal["passed", "failed", "error"]
    expected: Mapping[str, str]
    observed: Mapping[str, str]
    details: str = ""
    evidence: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RunReport:
    schema_version: str
    run_id: str
    recorded_at_utc: str
    pack: Mapping[str, Any]
    adapter: Mapping[str, str]
    summary: Mapping[str, int]
    results: tuple[CaseResult, ...]
    pack_sha256: str
    pack_hash_basis: Literal["source_bytes", "canonical_model"]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-ready representation with stable field names."""
        return asdict(self)
