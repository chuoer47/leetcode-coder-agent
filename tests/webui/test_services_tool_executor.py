from __future__ import annotations

from pathlib import Path

import leetcode_ma_webui.services as services
from leetcode_multi_agent.model import Settings
from leetcode_multi_agent.model.problem_run_summary import ProblemRunSummary


class _FakeToolService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def list_runs(self, limit: int):
        self.calls.append(("list_runs", {"limit": limit}))
        return [{"run_id": "r1"}]

    def score_trend(self, limit: int):
        self.calls.append(("score_trend", {"limit": limit}))
        return [{"run_id": "r1", "score_total": 90.0}]

    def fetch_leetcode_problem(self, **kwargs):
        self.calls.append(("fetch_leetcode_problem", kwargs))
        return {"slug": "two-sum", "tests_count": 3, "normalized_path": "data/leetcode/normalized/two-sum.json"}

    def prepare_submission(self, **kwargs):
        self.calls.append(("prepare_submission", kwargs))
        return {
            "confirm_token": "token",
            "slug": "two-sum",
            "question_id": "1",
            "typed_code": "class Solution: pass",
            "lang": "python3",
        }

    def submit_solution(self, **kwargs):
        self.calls.append(("submit_solution", kwargs))
        return {"submission_id": "123"}

    def check_submission_status(self, **kwargs):
        self.calls.append(("check_submission_status", kwargs))
        return {"state": "SUCCESS", "finished": True, "status_msg": "Accepted", "compare_result": "100.00%"}


def _settings() -> Settings:
    return Settings(
        leetcode_cookie="csrftoken=fake; session=demo",
        leetcode_csrf_token="fake",
    )


def test_services_readonly_calls_use_tool_executor(monkeypatch, tmp_path: Path) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

    runs = services.list_runs(limit=5)
    trend = services.score_trend(limit=7)
    fetched = services.fetch_leetcode(
        {
            "url": "two-sum",
            "refresh": True,
            "timeout": 12,
            "cache_dir": str(tmp_path / "cache"),
            "output": str(tmp_path / "p.json"),
        }
    )

    assert runs == [{"run_id": "r1"}]
    assert trend == [{"run_id": "r1", "score_total": 90.0}]
    assert fetched["slug"] == "two-sum"

    names = [item[0] for item in fake.calls]
    assert names == ["list_runs", "score_trend", "fetch_leetcode_problem"]


def test_submit_uses_tool_executor_auto_mode(monkeypatch) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

    prepared = services.prepare_submit({"output_dir": "outputs/two-sum/demo"})
    assert prepared["confirm_token"] == "token"

    submitted = services.submit_leetcode(
        {
            "slug": "two-sum",
            "question_id": "1",
            "typed_code": "class Solution: pass",
            "lang": "python3",
        }
    )
    status = services.submission_status({"slug": "two-sum", "submission_id": "123"})

    assert submitted["submission_id"] == "123"
    assert status["state"] == "SUCCESS"

    submit_call = [item for item in fake.calls if item[0] == "submit_solution"][0][1]
    assert submit_call["slug"] == "two-sum"


def test_run_leetcode_fetch_then_run(monkeypatch, tmp_path: Path) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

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

    monkeypatch.setattr(services, "MultiAgentOrchestrator", _FakeOrchestrator)

    result = services.run_leetcode({"url": "two-sum", "cache_dir": str(tmp_path / "cache")})
    assert result["fetch"]["slug"] == "two-sum"
    assert result["summary"]["slug"] == "two-sum"


def test_submit_leetcode_auto(monkeypatch) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

    result = services.submit_leetcode_auto(
        {
            "output_dir": "outputs/two-sum/demo",
            "url_or_slug": "two-sum",
            "wait": True,
            "max_polls": 1,
        }
    )

    assert result["prepared"]["slug"] == "two-sum"
    assert result["submitted"]["submission_id"] == "123"
    assert result["status"]["state"] == "SUCCESS"
