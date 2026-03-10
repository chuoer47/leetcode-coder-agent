import json
from pathlib import Path

from leetcode_multi_agent.config import Settings
from leetcode_multi_agent.orchestrator import MultiAgentOrchestrator


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_orchestrator_stub_two_sum(tmp_path: Path) -> None:
    settings = Settings(
        backend="stub",
        model="stub",
        api_key="",
        base_url="",
        solver_profiles=["baseline", "conservative"],
        max_solver_workers=2,
        rag_top_k=2,
        enable_rag=True,
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )
    orchestrator = MultiAgentOrchestrator(settings)

    problem = PROJECT_ROOT / "examples" / "problems" / "two_sum.json"
    summary = orchestrator.run_problem(problem)

    assert summary.final_passed
    assert summary.final_pass_count == summary.total_tests
    assert summary.winner_solver_id == "solver-baseline"
    assert Path(summary.output_dir).exists()

    summary_file = Path(summary.output_dir) / "run_summary.json"
    payload = json.loads(summary_file.read_text(encoding="utf-8"))
    assert payload["winner_solver_id"] == "solver-baseline"
    assert len(payload["candidates"]) == 2


def test_orchestrator_rag_memory_retrieval(tmp_path: Path) -> None:
    settings = Settings(
        backend="stub",
        model="stub",
        api_key="",
        base_url="",
        solver_profiles=["baseline", "optimized"],
        max_solver_workers=2,
        rag_top_k=2,
        enable_rag=True,
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )
    orchestrator = MultiAgentOrchestrator(settings)
    problem = PROJECT_ROOT / "examples" / "problems" / "binary_search.json"

    first = orchestrator.run_problem(problem)
    assert first.final_passed

    second = orchestrator.run_problem(problem)
    assert second.final_passed

    summary_file = Path(second.output_dir) / "run_summary.json"
    payload = json.loads(summary_file.read_text(encoding="utf-8"))
    assert len(payload["retrieved_memories"]) > 0
