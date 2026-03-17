from __future__ import annotations

from pathlib import Path

import leetcode_ma_webui.services as services
from leetcode_multi_agent.model import Settings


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
        return {"slug": "two-sum", "tests_count": 3}

    def prepare_submission(self, **kwargs):
        self.calls.append(("prepare_submission", kwargs))
        return {"confirm_token": "token", "slug": "two-sum"}

    def submit_solution(self, **kwargs):
        self.calls.append(("submit_solution", kwargs))
        return {"submission_id": "123"}

    def check_submission_status(self, **kwargs):
        self.calls.append(("check_submission_status", kwargs))
        return {"state": "SUCCESS"}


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


def test_submit_uses_tool_executor_with_approval_context(monkeypatch) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

    prepared = services.prepare_submit({"output_dir": "outputs/two-sum/demo"})
    assert prepared["confirm_token"] == "token"

    confirm_token = services.build_confirm_token(
        slug="two-sum",
        question_id="1",
        typed_code="class Solution: pass",
    )
    submitted = services.submit_leetcode(
        {
            "confirm": True,
            "slug": "two-sum",
            "question_id": "1",
            "typed_code": "class Solution: pass",
            "confirm_token": confirm_token,
            "lang": "python3",
        }
    )
    status = services.submission_status({"slug": "two-sum", "submission_id": "123"})

    assert submitted["submission_id"] == "123"
    assert status["state"] == "SUCCESS"

    submit_call = [item for item in fake.calls if item[0] == "submit_solution"][0][1]
    submit_context = submit_call["context"]
    assert "submit_solution" in submit_context.approved_tools
