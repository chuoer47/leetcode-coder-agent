from __future__ import annotations

from pathlib import Path

import leetcode_ma_webui.mini_codex4lc.services as services
from mini_codex4lc.model import MiniCodexSettings, SingleRunSummary


class _FakeToolService:
    def fetch_leetcode_problem(self, **kwargs):
        self.last_fetch = kwargs
        return {
            "slug": "two-sum",
            "title": "两数之和",
            "tests_count": 3,
            "normalized_path": "data/mini_codex4lc/leetcode/normalized/two-sum.json",
        }

    def prepare_submission(self, **kwargs):
        self.last_prepare = kwargs
        return {
            "slug": "two-sum",
            "title": "两数之和",
            "question_id": "1",
            "function_name": "twoSum",
            "lang": "python3",
            "typed_code": "class Solution: pass",
            "typed_code_preview": "class Solution: pass",
            "submit_endpoint": "https://leetcode.cn/problems/two-sum/submit/",
        }

    def submit_solution(self, **kwargs):
        self.last_submit = kwargs
        return {"submission_id": "123"}

    def check_submission_status(self, **kwargs):
        self.last_status = kwargs
        return {"state": "SUCCESS", "finished": True, "status_msg": "Accepted"}


def _settings() -> MiniCodexSettings:
    return MiniCodexSettings(
        leetcode_cookie="csrftoken=fake; session=demo",
        leetcode_csrf_token="fake",
    )


def test_fetch_leetcode_uses_tool_executor(monkeypatch, tmp_path: Path) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

    result = services.fetch_leetcode(
        {
            "url": "two-sum",
            "cache_dir": str(tmp_path / "cache"),
            "output": str(tmp_path / "out.json"),
            "timeout": 12,
        }
    )
    assert result["slug"] == "two-sum"
    assert str(fake.last_fetch["cache_dir"]).endswith("cache")


def test_run_leetcode_fetch_then_run(monkeypatch, tmp_path: Path) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)

    class _FakeRunner:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def run_problem(self, problem_path: Path) -> SingleRunSummary:
            assert str(problem_path).endswith("two-sum.json")
            return SingleRunSummary(
                run_id="mini_r1",
                slug="two-sum",
                title="两数之和",
                backend="openai",
                model="qwen",
                output_dir="outputs/mini_codex4lc/two-sum/mini_r1",
                final_passed=True,
                final_pass_count=3,
                total_tests=3,
                steps_taken=8,
                tool_calls=3,
                tool_errors=0,
                stopped_reason="final_answer",
            )

    monkeypatch.setattr(services, "MiniCodexRunner", _FakeRunner)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

    result = services.run_leetcode({"url": "two-sum", "cache_dir": str(tmp_path / "cache")})
    assert result["fetch"]["slug"] == "two-sum"
    assert result["summary"]["slug"] == "two-sum"


def test_submit_leetcode_auto(monkeypatch) -> None:
    fake = _FakeToolService()
    monkeypatch.setattr(services, "_tool_service", lambda _settings: fake)
    monkeypatch.setattr(services, "load_settings", lambda *args, **kwargs: _settings())

    result = services.submit_leetcode_auto(
        {
            "output_dir": "outputs/mini_codex4lc/two-sum/demo",
            "wait": True,
            "max_polls": 1,
        }
    )

    assert result["prepared"]["slug"] == "two-sum"
    assert result["submitted"]["submission_id"] == "123"
    assert result["status"]["state"] == "SUCCESS"
