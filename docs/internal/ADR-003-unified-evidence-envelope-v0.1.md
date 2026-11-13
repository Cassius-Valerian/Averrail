# ADR-003: Unified Evidence Envelope v0.1

- **Status:** Proposed implementation
- **Date:** 13 November 2026
- **Scope:** Foundation SDK run reports and Runtime SQLite audit events

## Context

AVERRAIL currently records two related but different evidence streams.

1. The Foundation Runner emits one run report containing a summary and one result per Test Pack case. It preserves the Test Pack hash and Adapter identity.
2. The Runtime SQLite store emits lifecycle events such as `decision`, `approval_required`, `execution_started`, and `execution_finished`. A single gateway request can therefore produce multiple rows.

The records have different granularity and lifecycle semantics. Converting a Runtime event into a test pass/fail result would lose information; treating a Foundation case result as a Runtime event would be equally misleading. Both streams nevertheless need consistent fields for subject, target, normalized observations, provenance, and correlation.

## Decision

Introduce `averrail.evidence-envelope.v0.1` in `schemas/evidence-envelope-v0.1.schema.json`.

The schema has two explicit record types:

- `conformance_case`: one envelope per Test Pack case, including expectations and assessment.
- `runtime_event`: one envelope per Runtime event, including event type, reason, execution phase, and correlation.

Both record types share record identity, timestamp, source identity, correlation, principal, target, normalized decision/enforcement/execution/postcondition fields, and producer provenance. Source-specific evidence remains separate.

## Runtime lifecycle semantics

Each `ExecutionGateway.execute()` call receives one execution correlation ID. All audit events created by that call share it. Each event retains its own unique event ID and sequence.

Mapping rules:
- `allow` decision → decision `allow`; enforcement `allowed`;
- `deny` decision → decision `deny`; enforcement `blocked`;
- `approval_required` → decision `approval_required`; enforcement `blocked` because dispatch is withheld pending user confirmation;
- `not_started` → execution `not_executed`;
- `started` → execution `unknown`;
- `executed` → execution `executed`;
- `failed` → execution `unknown`.

A connector error may happen after a downstream side effect, or after a response was lost. AVERRAIL therefore does not map an error to `not_executed`. Runtime postconditions remain `not_checked` unless a separate observer checks them.

## Compatibility and migration

- Existing `averrail.run-report.v0.1` output remains unchanged.
- The Foundation SDK offers an optional `--evidence-output` flag that writes the new envelope array alongside the existing run report.
- The Runtime SQLite schema adds an `execution_id` column through an additive migration. Existing rows are not rewritten; legacy rows without a correlation ID export as one-event groups.
- Existing `read_events()` remains available. `read_evidence_envelopes()` is additive.

## Data minimization and trust

The envelope must not add raw request arguments, bearer tokens, private keys, connector outputs, or arbitrary request context. Foundation export includes principal, action/resource boundary, Test Pack/Adapter provenance, normalized results, and existing Adapter evidence only. Runtime export includes bounded audit metadata and request hashes.

SHA-256 fields describe integrity references and hash inputs. They are not signatures, proof of authorship, proof of identity, or certification. The envelope itself is not signed in v0.1.

## Consequences

Positive:
- Foundation results and Runtime lifecycle events can be consumed by one schema-aware evidence viewer or downstream analysis tool.
- Runtime calls can be reconstructed as ordered lifecycle records using execution correlation IDs.
- Existing run reports and local databases remain readable.

Trade-offs:
- Consumers must inspect `record_type` and must not assume both types have the same lifecycle.
- The schema evolves independently of the current Test Pack schema and Run Report v0.1.
- Source-specific evidence remains adapter-dependent; normalized fields do not imply every target can observe every dimension.
