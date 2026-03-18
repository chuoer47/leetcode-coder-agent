from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    backend: str = "openai"
    model: str = "qwen3-coder-next:latest"
    api_key: str = "ollama"
    base_url: str = "http://localhost:11434/v1"
    temperature: float = 0.2
    timeout_seconds: float = 8.0
    api_timeout_seconds: float = 60.0
    api_max_retries: int = 1
    prompt_profile: str = "default"
    prompt_config_path: str = ""
    mini_codex4lc_prompt_profile: str = "default"
    mini_codex4lc_prompt_config_path: str = ""
    mini_codex4lc_max_steps: int = 8
    mini_codex4lc_max_tool_errors: int = 2
    mini_codex4lc_observation_window: int = 8
    mini_codex4lc_observation_preview_chars: int = 260
    mini_codex4lc_enable_memory_retrieval: bool = True
    mini_codex4lc_memory_top_k: int = 3
    solver_profiles: list[str] | tuple[str, ...] = ("baseline", "optimized", "conservative")
    max_solver_workers: int = 3
    serial_llm_calls: bool = True
    rag_top_k: int = 3
    enable_rag: bool = True
    trend_window: int = 30
    max_test_rounds: int = 2
    generated_test_max_cases: int = 200
    generated_test_seed: int = 42
    generated_test_timeout_seconds: float = 12.0
    enable_score_agent: bool = True
    score_fusion_alpha: float = 0.6
    score_confidence_threshold: float = 0.65
    log_level: str = "INFO"
    log_format: str = "both"
    log_dir: Path = Path("data/leetcode_multi_agent/logs")
    log_jsonl_per_run: bool = True
    log_sqlite_enabled: bool = True
    log_prompt_mode: str = "hash"
    log_code_mode: str = "off"
    log_max_bytes: int = 5_000_000
    log_backup_count: int = 5
    log_preview_chars: int = 160
    log_db_path: Path = Path("data/leetcode_multi_agent/logs/events.db")
    sandbox_backend: str = "auto"
    sandbox_nsjail_path: str = "nsjail"
    sandbox_memory_limit_mb: int = 256
    sandbox_max_cpus: int = 1
    sandbox_max_processes: int = 64
    sandbox_max_open_files: int = 64
    sandbox_disable_network: bool = True
    sandbox_rootless_compat: bool = True
    sandbox_uid: int = 65534
    sandbox_gid: int = 65534
    leetcode_cookie: str = ""
    leetcode_csrf_token: str = ""
    leetcode_submit_timeout_seconds: float = 30.0
    data_dir: Path = Path("data/leetcode_multi_agent")
    outputs_dir: Path = Path("outputs")
    db_path: Path = Path("data/leetcode_multi_agent/practice.db")
