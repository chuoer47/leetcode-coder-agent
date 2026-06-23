from __future__ import annotations

from pathlib import Path

import react_agent.cli as cli
from react_agent.model import ReactAgentSettings, SingleRunSummary


class _FakeRunner:
    def __init__(self, settings: ReactAgentSettings, policy):
        self.settings = settings
        self.policy = policy

    def run_problem(self, problem: Path, *, require_online_accept: bool = False) -> SingleRunSummary:
        assert problem == Path("examples/problems/two_sum.json")
        return SingleRunSummary(
            run_id="run_1",
            slug="two-sum",
            title="两数之和",
            backend="openai",
            model="qwen-local",
            output_dir="outputs/react_agent/two-sum/run_1",
            final_passed=True,
            final_pass_count=1,
            total_tests=1,
            steps_taken=2,
            tool_calls=1,
            tool_errors=0,
            stopped_reason="final_answer",
        )


def _settings() -> ReactAgentSettings:
    return ReactAgentSettings(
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
    monkeypatch.setattr(cli, "ReactAgentRunner", _FakeRunner)

    code = cli._run(
        problem=Path("examples/problems/two_sum.json"),
        env_file=Path(".env.react_agent"),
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
    assert captured["kwargs"]["env_file"] == Path(".env.react_agent")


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
    class _FakeRunnerOnline:
        def __init__(self, settings, policy):
            self.settings = settings
            self.policy = policy

        def run_problem(self, problem: Path, *, require_online_accept: bool = False) -> SingleRunSummary:
            assert problem == Path("examples/problems/two_sum.json")
            assert require_online_accept is True
            return SingleRunSummary(
                run_id="run_online_1",
                slug="two-sum",
                title="两数之和",
                backend="openai",
                model="qwen-local",
                output_dir="outputs/react_agent/two-sum/run_online_1",
                final_passed=True,
                final_pass_count=1,
                total_tests=1,
                steps_taken=3,
                tool_calls=2,
                tool_errors=0,
                stopped_reason="final_answer",
                online_attempted=True,
                online_accepted=True,
                online_status_msg="Accepted",
                online_submission_id="123",
                risk_metrics={"submission_attempts": 1},
            )

    captured = {}

    def _fake_load_settings(*args, **kwargs):
        captured["kwargs"] = dict(kwargs)
        return _settings()

    monkeypatch.setattr(cli, "load_settings", _fake_load_settings)
    monkeypatch.setattr(cli, "ReactAgentRunner", _FakeRunnerOnline)

    code = cli._run(
        problem=Path("examples/problems/two_sum.json"),
        env_file=Path(".env.react_agent"),
        backend="openai",
        model="qwen-local",
        max_steps=4,
        max_tool_errors=2,
        observation_window=4,
        observation_preview_chars=200,
        memory_top_k=2,
        disable_memory=False,
        debug=False,
        require_online_accept=True,
    )

    out = capsys.readouterr().out
    assert code == 0
    assert "[RUN-ONLINE] slug=two-sum" in out
    assert "submission_id=123" in out
    assert captured["kwargs"]["env_file"] == Path(".env.react_agent")
