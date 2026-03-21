from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from mini_codex4lc.model import MiniCodexSettings


@dataclass(frozen=True)
class BenchmarkSettings:
    runtime_settings: MiniCodexSettings
    data_dir: Path = Path("data/leetcode_benchmark")
    outputs_dir: Path = Path("outputs/leetcode_benchmark")
    reports_dir: Path = Path("data/leetcode_benchmark/reports")
    # 说明：这些是 direct baseline 的默认强化配置（仅作用于 leetcode_benchmark）。
    # 在本地 Ollama 重模型场景下，较小的超时/token 容易导致“输出截断/超时”，从而污染对比实验的严谨性。
    baseline_api_timeout_seconds: float = 1800.0
    baseline_max_output_tokens: int = 8192
    baseline_code_state_max_output_tokens: int = 32768
    submit_delay_seconds: float = 30.0
    submit_jitter_seconds: float = 30.0
    submit_poll_interval_seconds: float = 2.0
    submit_max_polls: int = 60
    skip_existing: bool = True
    random_seed: int = 20260319
