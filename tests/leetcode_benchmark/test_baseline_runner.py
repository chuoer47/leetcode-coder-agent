from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from leetcode_benchmark.baseline_runner import DirectBaselineRunner
from leetcode_benchmark.model import BenchmarkSettings
from mini_codex4lc.model import MiniCodexSettings


@dataclass
class _Case:
    input: dict[str, object]
    expected: object


@dataclass
class _Problem:
    title: str
    slug: str
    signature: str
    description: str
    constraints: list[str]
    tests: list[_Case]


def test_baseline_system_prompt_contains_task_and_output_contract() -> None:
    prompt = DirectBaselineRunner._system_prompt()

    assert "one-shot baseline 实验" in prompt
    assert "只输出完整 Python 代码" in prompt
    assert "函数名与签名必须严格匹配题目给定 signature" in prompt
    assert "不要输出明显会超时的暴力解" in prompt


def test_baseline_user_prompt_contains_task_context_and_rules() -> None:
    problem = _Problem(
        title="两数之和",
        slug="two-sum",
        signature="def twoSum(nums: list[int], target: int) -> list[int]:",
        description="给定一个整数数组 nums 和一个整数 target。",
        constraints=["2 <= len(nums) <= 10^4", "-10^9 <= nums[i] <= 10^9"],
        tests=[
            _Case(input={"nums": [2, 7, 11, 15], "target": 9}, expected=[0, 1]),
            _Case(input={"nums": [3, 2, 4], "target": 6}, expected=[1, 2]),
        ],
    )
    raw_problem = {
        "metadata": {
            "difficulty": "Easy",
            "topic_tags": ["数组", "哈希表"],
        }
    }

    prompt = DirectBaselineRunner._user_prompt(problem=problem, raw_problem=raw_problem)

    assert "任务说明:" in prompt
    assert "默认存在隐藏测试" in prompt
    assert "难度: Easy" in prompt
    assert "标签: 数组, 哈希表" in prompt
    assert "样例1: input=" in prompt
    assert "输出要求:" in prompt


def test_baseline_placeholder_keeps_problem_signature() -> None:
    code = DirectBaselineRunner._placeholder_code(
        function_name="two_sum",
        signature="def two_sum(nums: list[int], target: int) -> list[int]:",
    )

    assert "def two_sum(nums: list[int], target: int) -> list[int]:" in code
    assert "raise NotImplementedError('baseline 未产出有效可提交代码')" in code


def test_baseline_build_backend_uses_stronger_timeout_and_token_budget(monkeypatch, tmp_path: Path) -> None:
    captured: dict[str, object] = {}

    class _FakeBackend:
        def set_event_logger(self, _event_logger) -> None:
            return None

    def _fake_openai_backend(**kwargs):
        captured.update(kwargs)
        return _FakeBackend()

    monkeypatch.setattr("leetcode_benchmark.baseline_runner.OpenAICompatibleBackend", _fake_openai_backend)

    runtime_settings = MiniCodexSettings(
        backend="openai",
        model="qwen3-coder-next:latest",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        api_timeout_seconds=90.0,
        data_dir=tmp_path / "mini_data",
        outputs_dir=tmp_path / "mini_outputs",
        db_path=tmp_path / "mini_data" / "practice.db",
        log_dir=tmp_path / "mini_logs",
        log_db_path=tmp_path / "mini_logs" / "events.db",
    )
    settings = BenchmarkSettings(
        runtime_settings=runtime_settings,
        data_dir=tmp_path / "bench_data",
        outputs_dir=tmp_path / "bench_outputs",
        reports_dir=tmp_path / "bench_reports",
        baseline_api_timeout_seconds=240.0,
        baseline_max_output_tokens=3600,
        baseline_code_state_max_output_tokens=12288,
    )

    runner = DirectBaselineRunner(settings=settings)
    runner._build_backend()

    assert captured["timeout_seconds"] == 240.0
    assert captured["max_output_tokens"] == 3600
    assert captured["code_state_max_output_tokens"] == 12288
