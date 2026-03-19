from __future__ import annotations

from pathlib import Path

from leetcode_benchmark.model import ExperimentRunRecord, LLMMetrics, LocalEvalMetrics, OnlineSubmissionMetrics
import mini_codex4lc.cli as cli
from mini_codex4lc.model import MiniCodexSettings, SingleRunSummary


class _FakeRunner:
    def __init__(self, settings: MiniCodexSettings, policy):
        self.settings = settings
        self.policy = policy

    def run_problem(self, problem: Path) -> SingleRunSummary:
        assert problem == Path("examples/problems/two_sum.json")
        return SingleRunSummary(
            run_id="run_1",
            slug="two-sum",
            title="两数之和",
            backend="openai",
            model="qwen-local",
            output_dir="outputs/mini_codex4lc/two-sum/run_1",
            final_passed=True,
            final_pass_count=1,
            total_tests=1,
            steps_taken=2,
            tool_calls=1,
            tool_errors=0,
            stopped_reason="final_answer",
        )


def _settings() -> MiniCodexSettings:
    return MiniCodexSettings(
        backend="openai",
        model="qwen-local",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
    )


def test_cli_run_one(monkeypatch, capsys) -> None:
    captured = {}

    def _fake_load_settings(*args, **kwargs):
        captured["kwargs"] = dict(kwargs)
        return _settings()

    monkeypatch.setattr(cli, "load_settings", _fake_load_settings)
    monkeypatch.setattr(cli, "MiniCodexRunner", _FakeRunner)

    code = cli.run_one(
        problem=Path("examples/problems/two_sum.json"),
        env_file=Path(".env.mini_codex4lc"),
        backend="openai",
        model="qwen-local",
        max_steps=4,
        max_tool_errors=2,
        observation_window=4,
        observation_preview_chars=200,
        memory_top_k=2,
        disable_memory=False,
        debug=False,
    )

    out = capsys.readouterr().out
    assert code == 0
    assert "[RUN] slug=two-sum" in out
    assert captured["kwargs"]["env_file"] == Path(".env.mini_codex4lc")


def test_apply_settings_overrides_debug_enables_verbose_llm_logs() -> None:
    settings = _settings()
    settings.log_level = "INFO"
    settings.log_prompt_mode = "hash"
    settings.log_code_mode = "off"
    settings.log_preview_chars = 160

    updated = cli._apply_settings_overrides(settings, debug=True)

    assert updated.log_level == "DEBUG"
    assert updated.log_prompt_mode == "preview"
    assert updated.log_code_mode == "preview"
    assert updated.log_preview_chars >= 8000


def test_cli_run_online(monkeypatch, capsys) -> None:
    class _FakeBenchRunner:
        def __init__(self, settings, policy):
            self.settings = settings
            self.policy = policy

        def run_agent_single(self, *, problem_path: Path, experiment_id: str) -> ExperimentRunRecord:
            assert problem_path == Path("examples/problems/two_sum.json")
            assert experiment_id.startswith("single_online_")
            return ExperimentRunRecord(
                schema_version="v1",
                experiment_id=experiment_id,
                mode="agent",
                run_id="run_online_1",
                problem_path=str(problem_path),
                slug="two-sum",
                title="两数之和",
                source_url="",
                difficulty="Easy",
                backend="openai",
                model="qwen-local",
                output_dir="outputs/mini_codex4lc/two-sum/run_online_1",
                llm_metrics=LLMMetrics(calls=2, total_tokens=200),
                local_eval=LocalEvalMetrics(total_tests=1, passed_tests=1, failed_tests=0, pass_ratio=1.0, all_passed=True),
                online_submission=OnlineSubmissionMetrics(
                    attempted=True,
                    prepared=True,
                    finished=True,
                    accepted=True,
                    submission_id="123",
                    status_msg="Accepted",
                ),
            )

    captured = {}

    def _fake_load_bench_settings(*args, **kwargs):
        captured["kwargs"] = dict(kwargs)
        class _BenchSettings:
            def __init__(self):
                self.runtime_settings = _settings()
        return _BenchSettings()

    monkeypatch.setattr(cli, "load_benchmark_settings", _fake_load_bench_settings)
    monkeypatch.setattr(cli, "BenchmarkSuiteRunner", _FakeBenchRunner)

    code = cli.run_online(
        problem=Path("examples/problems/two_sum.json"),
        env_file=Path(".env.mini_codex4lc"),
        backend="openai",
        model="qwen-local",
        max_steps=4,
        max_tool_errors=2,
        observation_window=4,
        observation_preview_chars=200,
        memory_top_k=2,
        disable_memory=False,
        debug=False,
    )

    out = capsys.readouterr().out
    assert code == 0
    assert "[RUN-ONLINE] slug=two-sum" in out
    assert captured["kwargs"]["env_file"] == Path(".env.mini_codex4lc")
