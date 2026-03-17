from __future__ import annotations

from pathlib import Path

import leetcode_multi_agent.cli as cli
from leetcode_multi_agent.model import Settings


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
