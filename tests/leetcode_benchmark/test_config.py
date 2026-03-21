from __future__ import annotations

from pathlib import Path

from leetcode_benchmark.config import load_settings


def _clear_env(monkeypatch) -> None:
    keys = [
        "MC4LC_ENV_FILE",
        "MC4LC_MODEL",
        "MC4LC_API_KEY",
        "MC4LC_BASE_URL",
        "MC4LC_DATA_DIR",
        "MC4LC_OUTPUTS_DIR",
        "MC4LC_DB_PATH",
        "MC4LC_LOG_DIR",
        "MC4LC_LOG_DB_PATH",
        "MC4LC_TIMEOUT_SECONDS",
        "MC4LC_API_TIMEOUT_SECONDS",
        "LC_BENCH_DATA_DIR",
        "LC_BENCH_OUTPUTS_DIR",
        "LC_BENCH_REPORTS_DIR",
        "LC_BENCH_BASELINE_API_TIMEOUT_SECONDS",
        "LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS",
        "LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)


def test_load_settings_reads_baseline_overrides(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    env_file = tmp_path / ".env.bench"
    env_file.write_text(
        "\n".join(
            [
                "MC4LC_MODEL=qwen3-coder-next:latest",
                "MC4LC_API_KEY=ollama",
                "MC4LC_BASE_URL=http://localhost:11434/v1",
                f"MC4LC_DATA_DIR={tmp_path / 'mini_data'}",
                f"MC4LC_OUTPUTS_DIR={tmp_path / 'mini_outputs'}",
                f"MC4LC_LOG_DIR={tmp_path / 'mini_logs'}",
                "MC4LC_API_TIMEOUT_SECONDS=90",
                f"LC_BENCH_DATA_DIR={tmp_path / 'bench_data'}",
                f"LC_BENCH_OUTPUTS_DIR={tmp_path / 'bench_outputs'}",
                f"LC_BENCH_REPORTS_DIR={tmp_path / 'bench_reports'}",
                "LC_BENCH_BASELINE_API_TIMEOUT_SECONDS=240",
                "LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS=3600",
                "LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS=12288",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    assert settings.runtime_settings.api_timeout_seconds == 90
    assert settings.baseline_api_timeout_seconds == 240
    assert settings.baseline_max_output_tokens == 3600
    assert settings.baseline_code_state_max_output_tokens == 12288
