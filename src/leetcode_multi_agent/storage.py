from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .models import RetrievedMemory, ScoreCard, VoteResult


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
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scorecards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    slug TEXT NOT NULL,
                    solver_id TEXT NOT NULL,
                    is_winner INTEGER NOT NULL,
                    correctness REAL NOT NULL,
                    efficiency REAL NOT NULL,
                    robustness REAL NOT NULL,
                    readability REAL NOT NULL,
                    total REAL NOT NULL,
                    vote_total REAL NOT NULL,
                    pass_count INTEGER NOT NULL,
                    total_tests INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT NOT NULL,
                    title TEXT NOT NULL,
                    keywords TEXT NOT NULL,
                    template_card TEXT NOT NULL,
                    reflection TEXT NOT NULL,
                    mistake_patterns TEXT NOT NULL,
                    trigger_signals TEXT NOT NULL,
                    code_snippet TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        if not text:
            return set()
        pattern = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+")
        return {item.lower() for item in pattern.findall(text)}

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

    def record_scorecard(
        self,
        run_id: str,
        slug: str,
        solver_id: str,
        is_winner: bool,
        scorecard: ScoreCard,
        vote: VoteResult,
        pass_count: int,
        total_tests: int,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO scorecards (
                    run_id, slug, solver_id, is_winner,
                    correctness, efficiency, robustness, readability, total,
                    vote_total, pass_count, total_tests, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    slug,
                    solver_id,
                    int(is_winner),
                    float(scorecard.correctness),
                    float(scorecard.efficiency),
                    float(scorecard.robustness),
                    float(scorecard.readability),
                    float(scorecard.total),
                    float(vote.total_score),
                    int(pass_count),
                    int(total_tests),
                    now,
                ),
            )

    def add_memory(
        self,
        slug: str,
        title: str,
        keywords: list[str],
        template_card: str,
        reflection: str,
        mistake_patterns: list[str],
        trigger_signals: list[str],
        code_snippet: str,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO memories (
                    slug, title, keywords, template_card, reflection,
                    mistake_patterns, trigger_signals, code_snippet, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    slug,
                    title,
                    json.dumps(keywords, ensure_ascii=False),
                    template_card,
                    reflection,
                    json.dumps(mistake_patterns, ensure_ascii=False),
                    json.dumps(trigger_signals, ensure_ascii=False),
                    code_snippet,
                    now,
                ),
            )
            return int(cursor.lastrowid)

    def retrieve_memories(self, query_text: str, top_k: int = 3) -> list[RetrievedMemory]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, slug, title, keywords, template_card, reflection,
                       mistake_patterns, trigger_signals
                FROM memories
                ORDER BY id DESC
                LIMIT 500
                """
            ).fetchall()

        query_tokens = self._tokenize(query_text)
        if not rows:
            return []

        scored: list[RetrievedMemory] = []
        for row in rows:
            try:
                keywords = json.loads(row[3])
            except Exception:
                keywords = []
            try:
                mistake_patterns = json.loads(row[6])
            except Exception:
                mistake_patterns = []
            try:
                trigger_signals = json.loads(row[7])
            except Exception:
                trigger_signals = []

            doc_text = "\n".join(
                [
                    str(row[1]),
                    str(row[2]),
                    str(row[4]),
                    str(row[5]),
                    " ".join(str(item) for item in keywords),
                    " ".join(str(item) for item in mistake_patterns),
                    " ".join(str(item) for item in trigger_signals),
                ]
            )
            doc_tokens = self._tokenize(doc_text)
            overlap = len(query_tokens & doc_tokens)

            scored.append(
                RetrievedMemory(
                    memory_id=int(row[0]),
                    slug=str(row[1]),
                    title=str(row[2]),
                    score=float(overlap),
                    template_card=str(row[4]),
                    reflection=str(row[5]),
                    mistake_patterns=[str(item) for item in mistake_patterns],
                    trigger_signals=[str(item) for item in trigger_signals],
                    keywords=[str(item) for item in keywords],
                )
            )

        has_overlap = any(item.score > 0 for item in scored)
        if has_overlap:
            scored = [item for item in scored if item.score > 0]
            scored.sort(key=lambda item: (-item.score, -item.memory_id))
            return scored[:top_k]

        # 没有关键词重叠时，退化为最近记忆，保证流程稳定。
        scored.sort(key=lambda item: -item.memory_id)
        return scored[:top_k]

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

    def list_score_trend(self, limit: int = 30) -> list[dict[str, object]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT run_id, slug, solver_id, total, vote_total, pass_count, total_tests, created_at
                FROM scorecards
                WHERE is_winner = 1
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        result: list[dict[str, object]] = []
        for row in rows:
            result.append(
                {
                    "run_id": row[0],
                    "slug": row[1],
                    "solver_id": row[2],
                    "score_total": round(float(row[3]), 2),
                    "vote_total": round(float(row[4]), 2),
                    "pass": f"{int(row[5])}/{int(row[6])}",
                    "created_at": row[7],
                }
            )
        return result
