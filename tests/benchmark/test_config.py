from __future__ import annotations

from pathlib import Path

from benchmark.config import load_settings


def _clear_env(monkeypatch) -> None:
    keys = [
        "RA_ENV_FILE",
        "RA_MODEL",
        "RA_API_KEY",
        "RA_BASE_URL",
        "RA_DATA_DIR",
        "RA_OUTPUTS_DIR",
        "RA_DB_PATH",
        "RA_LOG_DIR",
        "RA_LOG_DB_PATH",
        "RA_TIMEOUT_SECONDS",
        "RA_API_TIMEOUT_SECONDS",
        "BENCH_DATA_DIR",
        "BENCH_OUTPUTS_DIR",
        "BENCH_REPORTS_DIR",
        "BENCH_BASELINE_API_TIMEOUT_SECONDS",
        "BENCH_BASELINE_MAX_OUTPUT_TOKENS",
        "BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)


def test_load_settings_reads_baseline_overrides(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    env_file = tmp_path / ".env.bench"
    env_file.write_text(
        "\n".join(
            [
                "RA_MODEL=qwen3-coder-next:latest",
                "RA_API_KEY=ollama",
                "RA_BASE_URL=http://localhost:11434/v1",
                f"RA_DATA_DIR={tmp_path / 'mini_data'}",
                f"RA_OUTPUTS_DIR={tmp_path / 'mini_outputs'}",
                f"RA_LOG_DIR={tmp_path / 'mini_logs'}",
                "RA_API_TIMEOUT_SECONDS=90",
                f"BENCH_DATA_DIR={tmp_path / 'bench_data'}",
                f"BENCH_OUTPUTS_DIR={tmp_path / 'bench_outputs'}",
                f"BENCH_REPORTS_DIR={tmp_path / 'bench_reports'}",
                "BENCH_BASELINE_API_TIMEOUT_SECONDS=240",
                "BENCH_BASELINE_MAX_OUTPUT_TOKENS=3600",
                "BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS=12288",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    assert settings.runtime_settings.api_timeout_seconds == 90
    assert settings.baseline_api_timeout_seconds == 240
    assert settings.baseline_max_output_tokens == 3600
    assert settings.baseline_code_state_max_output_tokens == 12288
