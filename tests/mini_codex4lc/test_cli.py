from __future__ import annotations

from pathlib import Path

import mini_codex4lc.cli as cli
from leetcode_multi_agent.model import Settings
from mini_codex4lc.model import SingleRunSummary


class _FakeRunner:
    def __init__(self, settings: Settings, policy):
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


def _settings() -> Settings:
    return Settings(
        backend="openai",
        model="qwen-local",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
    )


def test_cli_run_one(monkeypatch, capsys) -> None:
    monkeypatch.setattr(cli, "load_settings", lambda *args, **kwargs: _settings())
    monkeypatch.setattr(cli, "MiniCodexRunner", _FakeRunner)

    code = cli.run_one(
        problem=Path("examples/problems/two_sum.json"),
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
