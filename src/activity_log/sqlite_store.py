from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any


class SQLiteEventStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    schema_version TEXT NOT NULL,
                    ts TEXT NOT NULL,
                    level TEXT NOT NULL,
                    event TEXT NOT NULL,
                    run_id TEXT,
                    slug TEXT,
                    component TEXT,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_event ON events(event)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_run_id ON events(run_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_component ON events(component)")

    def write(self, payload: dict[str, Any]) -> None:
        payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO events (
                        schema_version, ts, level, event, run_id, slug, component, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(payload.get("schema_version", "v1")),
                        str(payload.get("ts", "")),
                        str(payload.get("level", "INFO")),
                        str(payload.get("event", "unknown.event")),
                        str(payload.get("run_id", "")) or None,
                        str(payload.get("slug", "")) or None,
                        str(payload.get("component", "")) or None,
                        payload_json,
                    ),
                )

    def query_recent(
        self,
        limit: int = 50,
        *,
        event: str | None = None,
        run_id: str | None = None,
        component: str | None = None,
    ) -> list[dict[str, Any]]:
        sql = "SELECT payload_json FROM events"
        params: list[Any] = []
        where: list[str] = []
        if event:
            where.append("event = ?")
            params.append(event)
        if run_id:
            where.append("run_id = ?")
            params.append(run_id)
        if component:
            where.append("component = ?")
            params.append(component)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, int(limit)))

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()

        events: list[dict[str, Any]] = []
        for row in rows:
            try:
                events.append(json.loads(row[0]))
            except Exception:
                continue
        return events
