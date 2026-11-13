"""Append-only Runtime evidence and unified-envelope export."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
import sqlite3
import threading
import uuid
from typing import Any

EVIDENCE_ENVELOPE_VERSION = "averrail.evidence-envelope.v0.1"
_RUNTIME_VERSION = "0.2.0"
_REQUEST_HASH_RE = re.compile(r"^[0-9a-f]{64}$")


class SQLiteEvidenceStore:
    """Store bounded event metadata; never persist arguments or bearer tokens.

    The execution_id column is added in-place when opening an older v0.2
    database. Existing events remain readable and are assigned their own
    event ID as a one-event correlation group during export.
    """

    def __init__(self, path: str | Path = "averrail-runtime-evidence.sqlite3") -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._connection = sqlite3.connect(self.path, check_same_thread=False)
        self._connection.execute("PRAGMA busy_timeout = 5000")
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS runtime_events (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                timestamp_utc TEXT NOT NULL,
                event_type TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                request_sha256 TEXT NOT NULL,
                policy_version TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL,
                execution_status TEXT NOT NULL,
                execution_id TEXT NOT NULL DEFAULT ''
            )
            """
        )
        columns = {
            row[1]
            for row in self._connection.execute("PRAGMA table_info(runtime_events)")
        }
        if "execution_id" not in columns:
            self._connection.execute(
                "ALTER TABLE runtime_events "
                "ADD COLUMN execution_id TEXT NOT NULL DEFAULT ''"
            )
        self._connection.commit()

    def append(
        self,
        *,
        event_type: str,
        principal_id: str,
        tool_name: str,
        request_sha256: str,
        policy_version: str,
        decision: str,
        reason: str,
        execution_status: str,
        execution_id: str | None = None,
    ) -> str:
        event_id = str(uuid.uuid4())
        timestamp = datetime.now(timezone.utc).isoformat()
        correlation_id = execution_id or event_id
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO runtime_events (
                    event_id, timestamp_utc, event_type, principal_id, tool_name,
                    request_sha256, policy_version, decision, reason,
                    execution_status, execution_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    timestamp,
                    event_type,
                    principal_id,
                    tool_name,
                    request_sha256,
                    policy_version,
                    decision,
                    reason,
                    execution_status,
                    correlation_id,
                ),
            )
        return event_id

    def read_events(self) -> list[dict[str, Any]]:
        with self._lock:
            cursor = self._connection.execute(
                """
                SELECT sequence, event_id, timestamp_utc, event_type, principal_id,
                       tool_name, request_sha256, policy_version, decision, reason,
                       execution_status, execution_id
                FROM runtime_events ORDER BY sequence
                """
            )
            names = [column[0] for column in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]

    def read_evidence_envelopes(self) -> list[dict[str, Any]]:
        """Return Runtime events using the shared v0.1 evidence contract.

        An execution failure is mapped to unknown execution because a connector
        may have performed a side effect before raising or losing its response.
        """
        envelopes: list[dict[str, Any]] = []
        for row in self.read_events():
            decision = row["decision"]
            if decision == "allow":
                enforcement = "allowed"
            elif decision == "deny":
                enforcement = "blocked"
            elif decision == "approval_required":
                enforcement = "blocked"
            else:
                enforcement = "not_observed"

            status = row["execution_status"]
            if status == "executed":
                execution = "executed"
            elif status == "not_started":
                execution = "not_executed"
            else:
                execution = "unknown"

            request_hash = row["request_sha256"]
            correlation_id = row["execution_id"] or row["event_id"]
            envelopes.append(
                {
                    "schema_version": EVIDENCE_ENVELOPE_VERSION,
                    "record_id": row["event_id"],
                    "record_type": "runtime_event",
                    "occurred_at_utc": row["timestamp_utc"],
                    "source": {
                        "system": "averrail_runtime",
                        "component": "execution_gateway",
                        "version": _RUNTIME_VERSION,
                        "record_id": row["event_id"],
                    },
                    "correlation": {
                        "id": correlation_id,
                        "execution_id": correlation_id,
                        "event_sequence": row["sequence"],
                    },
                    "subject": {
                        "principal_id": row["principal_id"],
                    },
                    "target": {
                        "kind": "runtime.tool",
                        "id": row["tool_name"],
                        "action": row["tool_name"],
                        "version": row["policy_version"],
                    },
                    "observations": {
                        "decision": decision,
                        "enforcement": enforcement,
                        "execution": execution,
                        "postcondition": "not_checked",
                    },
                    "event": {
                        "type": row["event_type"],
                        "reason": row["reason"],
                        "execution_status": status,
                    },
                    "provenance": {
                        "producer": {
                            "id": "averrail_runtime.execution_gateway",
                            "version": _RUNTIME_VERSION,
                        },
                        "policy_version": row["policy_version"],
                        "request_integrity": {
                            "sha256": request_hash,
                            "basis": "canonical_runtime_request",
                            "format_valid": bool(_REQUEST_HASH_RE.fullmatch(request_hash)),
                        },
                        "limitations": [
                            "Runtime event evidence is local audit metadata, not a cryptographic signature.",
                            "Execution failure is recorded as unknown because downstream side effects may precede an error.",
                            "Postconditions are not evaluated by the Runtime gateway.",
                        ],
                    },
                    "details": row["reason"],
                    "evidence": {},
                }
            )
        return envelopes

    def close(self) -> None:
        with self._lock:
            self._connection.close()
