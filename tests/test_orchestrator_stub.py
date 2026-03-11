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
        serial_llm_calls=True,
        max_solver_workers=2,
        rag_top_k=2,
        enable_rag=True,
        max_test_rounds=1,
        generated_test_max_cases=40,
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
    assert payload["schema_version"] == "v1"
    assert "logs" in payload
    assert payload["logs"]["run_jsonl"] is not None

    candidate_rounds_path = Path(summary.output_dir) / "candidates" / "solver-baseline" / "test_rounds.json"
    rounds = json.loads(candidate_rounds_path.read_text(encoding="utf-8"))
    assert len(rounds) >= 1

    run_log_path = Path(summary.output_dir) / "logs" / "run.jsonl"
    assert run_log_path.exists()
    events = [
        json.loads(line)["event"]
        for line in run_log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert "run.start" in events
    assert "run.end" in events


def test_orchestrator_rag_memory_retrieval(tmp_path: Path) -> None:
    settings = Settings(
        backend="stub",
        model="stub",
        api_key="",
        base_url="",
        solver_profiles=["baseline", "optimized"],
        serial_llm_calls=True,
        max_solver_workers=2,
        rag_top_k=2,
        enable_rag=True,
        max_test_rounds=1,
        generated_test_max_cases=30,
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


def test_serial_llm_default_enabled() -> None:
    settings = Settings()
    assert settings.serial_llm_calls is True
