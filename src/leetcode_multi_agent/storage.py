from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class RunRecord:
    run_id: str
    slug: str
    title: str
    backend: str
    model: str
    solver_passed: bool
    final_passed: bool
    solver_pass_count: int
    final_pass_count: int
    total_tests: int
    output_dir: str


class SQLiteStorage:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT UNIQUE NOT NULL,
                    slug TEXT NOT NULL,
                    title TEXT NOT NULL,
                    backend TEXT NOT NULL,
                    model TEXT NOT NULL,
                    solver_passed INTEGER NOT NULL,
                    final_passed INTEGER NOT NULL,
                    solver_pass_count INTEGER NOT NULL,
                    final_pass_count INTEGER NOT NULL,
                    total_tests INTEGER NOT NULL,
                    output_dir TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    slug TEXT NOT NULL,
                    markdown_path TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def record_run(self, record: RunRecord) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO runs (
                    run_id, slug, title, backend, model,
                    solver_passed, final_passed,
                    solver_pass_count, final_pass_count,
                    total_tests, output_dir, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.run_id,
                    record.slug,
                    record.title,
                    record.backend,
                    record.model,
                    int(record.solver_passed),
                    int(record.final_passed),
                    record.solver_pass_count,
                    record.final_pass_count,
                    record.total_tests,
                    record.output_dir,
                    now,
                ),
            )

    def record_note(self, run_id: str, slug: str, markdown_path: str) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO notes (run_id, slug, markdown_path, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (run_id, slug, markdown_path, now),
            )

    def list_recent_runs(self, limit: int = 20) -> list[dict[str, object]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT run_id, slug, backend, model, final_pass_count, total_tests, output_dir, created_at
                FROM runs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        items: list[dict[str, object]] = []
        for row in rows:
            items.append(
                {
                    "run_id": row[0],
                    "slug": row[1],
                    "backend": row[2],
                    "model": row[3],
                    "final_pass_count": row[4],
                    "total_tests": row[5],
                    "output_dir": row[6],
                    "created_at": row[7],
                }
            )
        return items
