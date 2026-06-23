from __future__ import annotations

from pathlib import Path

from multi_agent.io.storage import SQLiteStorage
from multi_agent.model import RunRecord, ScoreCard, VoteResult


def _make_storage(tmp_path: Path) -> SQLiteStorage:
    return SQLiteStorage(tmp_path / "test.db")


def _make_record(run_id: str = "run_1", slug: str = "two-sum") -> RunRecord:
    return RunRecord(
        run_id=run_id,
        slug=slug,
        title="Two Sum",
        backend="openai",
        model="qwen",
        solver_passed=True,
        final_passed=True,
        solver_pass_count=3,
        final_pass_count=3,
        total_tests=3,
        output_dir="outputs/two-sum/run_1",
    )


# --- record_run / list_recent_runs ---

def test_record_run_and_list(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    storage.record_run(_make_record("run_1", "two-sum"))
    storage.record_run(_make_record("run_2", "three-sum"))

    runs = storage.list_recent_runs(limit=10)
    assert len(runs) == 2
    assert runs[0]["run_id"] == "run_2"  # DESC order
    assert runs[1]["run_id"] == "run_1"


def test_record_run_upsert(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    storage.record_run(_make_record("run_1", "two-sum"))
    storage.record_run(_make_record("run_1", "two-sum-updated"))  # same run_id

    runs = storage.list_recent_runs(limit=10)
    assert len(runs) == 1
    assert runs[0]["slug"] == "two-sum-updated"


def test_list_recent_runs_limit(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    for i in range(5):
        storage.record_run(_make_record(f"run_{i}"))

    runs = storage.list_recent_runs(limit=3)
    assert len(runs) == 3


# --- record_note ---

def test_record_note(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    storage.record_note("run_1", "two-sum", "/path/to/note.md")
    # No direct query method, but should not raise


# --- record_scorecard / list_score_trend ---

def test_record_scorecard_and_trend(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    scorecard = ScoreCard(correctness=90, efficiency=80, robustness=70, readability=85, total=82, mistake_tags=[])
    vote = VoteResult(
        correctness_score=90, complexity_score=80, reviewer_risk_score=70,
        concise_score=85, stability_score=75, total_score=82,
        tie_break_pass_count=3, tie_break_efficiency=80, tie_break_code_len=100,
    )
    storage.record_scorecard(
        run_id="run_1", slug="two-sum", solver_id="solver-baseline",
        is_winner=True, scorecard=scorecard, vote=vote, pass_count=3, total_tests=3,
    )

    trend = storage.list_score_trend(limit=10)
    assert len(trend) == 1
    assert trend[0]["run_id"] == "run_1"
    assert trend[0]["solver_id"] == "solver-baseline"
    assert abs(trend[0]["score_total"] - 82.0) < 0.1


def test_list_score_trend_only_winners(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    scorecard = ScoreCard(correctness=90, efficiency=80, robustness=70, readability=85, total=82, mistake_tags=[])
    vote = VoteResult(
        correctness_score=90, complexity_score=80, reviewer_risk_score=70,
        concise_score=85, stability_score=75, total_score=82,
        tie_break_pass_count=3, tie_break_efficiency=80, tie_break_code_len=100,
    )
    storage.record_scorecard("run_1", "two-sum", "solver-a", True, scorecard, vote, 3, 3)
    storage.record_scorecard("run_1", "two-sum", "solver-b", False, scorecard, vote, 3, 3)

    trend = storage.list_score_trend(limit=10)
    assert len(trend) == 1  # only winner
    assert trend[0]["solver_id"] == "solver-a"


# --- add_memory / retrieve_memories ---

def test_add_and_retrieve_memory(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    storage.add_memory(
        slug="two-sum",
        title="Two Sum",
        keywords=["hash", "map"],
        template_card="哈希模板",
        reflection="注意重复元素",
        mistake_patterns=["漏判"],
        trigger_signals=["两数求和"],
        code_snippet="def two_sum(): pass",
    )

    results = storage.retrieve_memories("two sum hash", top_k=5)
    assert len(results) >= 1
    assert results[0].slug == "two-sum"
    assert results[0].score > 0


def test_retrieve_memories_no_overlap_fallback_to_recency(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    storage.add_memory("slug-a", "Title A", ["keyword"], "card", "ref", [], [], "code")
    storage.add_memory("slug-b", "Title B", ["keyword"], "card", "ref", [], [], "code")

    results = storage.retrieve_memories("zzzzzz_nonexistent", top_k=1)
    assert len(results) == 1
    # Fallback: most recent
    assert results[0].slug == "slug-b"


def test_retrieve_memories_top_k(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    for i in range(10):
        storage.add_memory(f"slug-{i}", f"Title {i}", ["common"], "card", "ref", [], [], "code")

    results = storage.retrieve_memories("common", top_k=3)
    assert len(results) == 3
