from __future__ import annotations

import os
from pathlib import Path

from mini_codex4lc.config import load_settings as load_runtime_settings

from .model import BenchmarkSettings


def _parse_bool(raw: str, default: bool = True) -> bool:
    value = str(raw or "").strip().lower()
    if not value:
        return default
    return value in {"1", "true", "yes", "on", "y"}


def _first_env(*keys: str, default: str = "") -> str:
    for key in keys:
        value = os.getenv(key)
        if value is not None and str(value).strip() != "":
            return str(value)
    return default


def load_settings(
    env_file: str | Path | None = None,
    backend_override: str | None = None,
    model_override: str | None = None,
) -> BenchmarkSettings:
    runtime_settings = load_runtime_settings(
        backend_override=backend_override,
        model_override=model_override,
        env_file=env_file,
    )

    data_dir = Path(_first_env("LC_BENCH_DATA_DIR", default="data/leetcode_benchmark"))
    outputs_dir = Path(_first_env("LC_BENCH_OUTPUTS_DIR", default="outputs/leetcode_benchmark"))
    reports_dir = Path(_first_env("LC_BENCH_REPORTS_DIR", default=str(data_dir / "reports")))

    settings = BenchmarkSettings(
        runtime_settings=runtime_settings,
        data_dir=data_dir,
        outputs_dir=outputs_dir,
        reports_dir=reports_dir,
        baseline_api_timeout_seconds=max(
            30.0,
            float(_first_env("LC_BENCH_BASELINE_API_TIMEOUT_SECONDS", default="1800")),
        ),
        baseline_max_output_tokens=max(
            512,
            int(_first_env("LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS", default="8192")),
        ),
        baseline_code_state_max_output_tokens=max(
            1024,
            int(_first_env("LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS", default="32768")),
        ),
        submit_delay_seconds=max(0.0, float(_first_env("LC_BENCH_SUBMIT_DELAY_SECONDS", default="30"))),
        submit_jitter_seconds=max(0.0, float(_first_env("LC_BENCH_SUBMIT_JITTER_SECONDS", default="30"))),
        submit_poll_interval_seconds=max(0.2, float(_first_env("LC_BENCH_SUBMIT_POLL_INTERVAL_SECONDS", default="2"))),
        submit_max_polls=max(1, int(_first_env("LC_BENCH_SUBMIT_MAX_POLLS", default="60"))),
        skip_existing=_parse_bool(_first_env("LC_BENCH_SKIP_EXISTING", default="1"), default=True),
        random_seed=int(_first_env("LC_BENCH_RANDOM_SEED", default="20260319")),
    )

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.outputs_dir.mkdir(parents=True, exist_ok=True)
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "logs").mkdir(parents=True, exist_ok=True)
    return settings
