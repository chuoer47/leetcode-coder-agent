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
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )
    orchestrator = MultiAgentOrchestrator(settings)

    problem = PROJECT_ROOT / "examples" / "problems" / "two_sum.json"
    summary = orchestrator.run_problem(problem)

    assert summary.final_passed
    assert summary.final_pass_count == summary.total_tests
    assert Path(summary.output_dir).exists()
