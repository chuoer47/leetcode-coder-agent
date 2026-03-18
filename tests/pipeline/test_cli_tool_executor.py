from __future__ import annotations

from pathlib import Path

import leetcode_multi_agent.cli as cli
from leetcode_multi_agent.model import ProblemRunSummary, Settings


class _FakeToolService:
    def list_runs(self, limit: int):
        assert limit == 2
        return [
            {
                "created_at": "2026-03-17T00:00:00+00:00",
                "run_id": "r1",
                "slug": "two-sum",
                "backend": "openai",
                "model": "qwen",
                "final_pass_count": 3,
                "total_tests": 3,
            }
        ]

    def score_trend(self, limit: int):
        assert limit == 3
        return [
            {
                "created_at": "2026-03-17T00:00:00+00:00",
                "run_id": "r1",
                "slug": "two-sum",
                "solver_id": "solver-baseline",
                "score_total": 90.0,
                "vote_total": 90.0,
                "pass": "3/3",
            }
        ]

    def fetch_leetcode_problem(self, **kwargs):
        assert kwargs["url_or_slug"] == "two-sum"
        return {
            "slug": "two-sum",
            "title": "两数之和",
            "tests_count": 3,
            "cache_hit": False,
            "raw_path": "data/leetcode/raw/two-sum.raw.json",
            "normalized_path": "data/leetcode/normalized/two-sum.json",
        }

    def prepare_submission(self, **kwargs):
        assert kwargs["output_dir"] == Path("outputs/two-sum/demo")
        return {
            "slug": "two-sum",
            "question_id": "1",
            "typed_code": "class Solution: pass",
            "lang": "python3",
        }

    def submit_solution(self, **kwargs):
        assert kwargs["slug"] == "two-sum"
        return {
            "submission_id": "123",
        }

    def check_submission_status(self, **kwargs):
        assert kwargs["submission_id"] == "123"
        return {
            "state": "SUCCESS",
            "finished": True,
            "status_msg": "Accepted",
            "compare_result": "100.00%",
        }


def _settings() -> Settings:
    return Settings(data_dir=Path("data"), outputs_dir=Path("outputs"), db_path=Path("data/practice.db"))


def test_cli_list_and_trend_use_tool_executor(monkeypatch, capsys) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(cli, "load_settings", lambda *args, **kwargs: _settings())
    monkeypatch.setattr(cli.ToolExecutionService, "from_config", lambda *args, **kwargs: fake)

    assert cli.list_runs(limit=2) == 0
    assert cli.score_trend(limit=3) == 0
    output = capsys.readouterr().out
    assert "run_id=r1" in output
    assert "score=90.0" in output


def test_cli_fetch_uses_tool_executor(monkeypatch, capsys) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(cli, "load_settings", lambda *args, **kwargs: _settings())
    monkeypatch.setattr(cli.ToolExecutionService, "from_config", lambda *args, **kwargs: fake)

    assert cli.fetch_leetcode(
        url="two-sum",
        refresh=True,
        timeout=12.0,
        cache_dir=Path("cache"),
        output=Path("out.json"),
    ) == 0
    output = capsys.readouterr().out
    assert "[FETCH] slug=two-sum" in output


def test_cli_run_leetcode(monkeypatch, capsys) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(cli, "load_settings", lambda *args, **kwargs: _settings())
    monkeypatch.setattr(cli.ToolExecutionService, "from_config", lambda *args, **kwargs: fake)

    class _FakeOrchestrator:
        def __init__(self, _settings) -> None:
            pass

        def run_problem(self, problem_path: Path) -> ProblemRunSummary:
            assert str(problem_path).endswith("two-sum.json")
            return ProblemRunSummary(
                run_id="r1",
                slug="two-sum",
                title="两数之和",
                backend="openai",
                model="qwen",
                solver_passed=True,
                final_passed=True,
                solver_pass_count=3,
                final_pass_count=3,
                total_tests=3,
                output_dir="outputs/two-sum/r1",
                winner_solver_id="solver-baseline",
                candidates_count=3,
                winner_vote_total=90.0,
            )

    monkeypatch.setattr(cli, "MultiAgentOrchestrator", _FakeOrchestrator)
    code = cli.run_leetcode(
        url="two-sum",
        refresh=False,
        timeout=12.0,
        cache_dir=Path("cache"),
        output=None,
        backend="openai",
        model="qwen",
        profiles=None,
        rag_top_k=None,
        llm_parallel=False,
        max_test_rounds=None,
        disable_score_agent=False,
        debug=False,
    )
    output = capsys.readouterr().out
    assert code == 0
    assert "[FETCH+RUN] slug=two-sum" in output


def test_cli_submit_leetcode_auto(monkeypatch, capsys) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(cli, "load_settings", lambda *args, **kwargs: _settings())
    monkeypatch.setattr(cli.ToolExecutionService, "from_config", lambda *args, **kwargs: fake)

    code = cli.submit_leetcode_auto(
        output_dir=Path("outputs/two-sum/demo"),
        url="two-sum",
        lang="python3",
        timeout=10.0,
        wait=True,
        poll_interval=0.01,
        max_polls=1,
    )
    output = capsys.readouterr().out
    assert code == 0
    assert "[SUBMIT] slug=two-sum" in output
    assert "[STATUS] poll=1/1 state=SUCCESS" in output


def test_cli_env_file_forwarded(monkeypatch) -> None:
    captured = {}

    def _fake_load_settings(*args, **kwargs):
        captured["kwargs"] = dict(kwargs)
        return _settings()

    fake = _FakeToolService()
    monkeypatch.setattr(cli, "load_settings", _fake_load_settings)
    monkeypatch.setattr(cli.ToolExecutionService, "from_config", lambda *args, **kwargs: fake)

    code = cli.list_runs(limit=2, env_file=Path(".env.leetcode_multi_agent"))
    assert code == 0
    assert captured["kwargs"]["env_file"] == Path(".env.leetcode_multi_agent")
