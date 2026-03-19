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
    submit_delay_seconds: float = 30.0
    submit_jitter_seconds: float = 30.0
    submit_poll_interval_seconds: float = 2.0
    submit_max_polls: int = 60
    skip_existing: bool = True
    random_seed: int = 20260319
