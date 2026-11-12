"""Append-only local SQLite evidence for Runtime decisions and outcomes."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import threading
import uuid
from typing import Any


class SQLiteEvidenceStore:
    """Store bounded event metadata; never persist arguments or bearer tokens."""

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
                execution_status TEXT NOT NULL
            )
            """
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
    ) -> str:
        event_id = str(uuid.uuid4())
        timestamp = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO runtime_events (
                    event_id, timestamp_utc, event_type, principal_id, tool_name,
                    request_sha256, policy_version, decision, reason, execution_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                ),
            )
        return event_id

    def read_events(self) -> list[dict[str, Any]]:
        with self._lock:
            cursor = self._connection.execute(
                """
                SELECT event_id, timestamp_utc, event_type, principal_id, tool_name,
                       request_sha256, policy_version, decision, reason, execution_status
                FROM runtime_events ORDER BY sequence
                """
            )
            names = [column[0] for column in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]

    def close(self) -> None:
        with self._lock:
            self._connection.close()
