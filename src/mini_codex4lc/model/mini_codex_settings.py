from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class MiniCodexSettings:
    backend: str = "openai"
    model: str = "qwen3-coder-next:latest"
    api_key: str = "ollama"
    base_url: str = "http://localhost:11434/v1"
    temperature: float = 0.2
    timeout_seconds: float = 8.0
    api_timeout_seconds: float = 60.0
    api_max_retries: int = 1

    mini_codex4lc_prompt_profile: str = "default"
    mini_codex4lc_prompt_config_path: str = ""
    mini_codex4lc_max_steps: int = 16
    mini_codex4lc_max_tool_errors: int = 4
    mini_codex4lc_observation_window: int = 8
    mini_codex4lc_observation_preview_chars: int = 260
    mini_codex4lc_enable_memory_retrieval: bool = True
    mini_codex4lc_memory_top_k: int = 3
    mini_codex4lc_enable_duel: bool = True
    mini_codex4lc_state_max_turns: int = 3
    mini_codex4lc_max_base_repair_rounds: int = 2
    mini_codex4lc_max_duel_repair_rounds: int = 2
    mini_codex4lc_duel_top_k: int = 5
    mini_codex4lc_duel_max_cases: int = 128

    # 供 execution/tool_executor 读取
    max_test_rounds: int = 2
    generated_test_max_cases: int = 200
    generated_test_seed: int = 42
    generated_test_timeout_seconds: float = 12.0

    log_level: str = "INFO"
    log_format: str = "both"
    log_dir: Path = Path("data/mini_codex4lc/logs")
    log_jsonl_per_run: bool = True
    log_sqlite_enabled: bool = True
    log_prompt_mode: str = "hash"
    log_code_mode: str = "off"
    log_max_bytes: int = 5_000_000
    log_backup_count: int = 5
    log_preview_chars: int = 160
    log_db_path: Path = Path("data/mini_codex4lc/logs/events.db")

    sandbox_backend: str = "auto"
    sandbox_nsjail_path: str = "nsjail"
    sandbox_memory_limit_mb: int = 256
    sandbox_max_cpus: int = 1
    sandbox_max_processes: int = 64
    sandbox_max_open_files: int = 64
    sandbox_disable_network: bool = True
    sandbox_rootless_compat: bool = True
    sandbox_fail_on_degrade: bool = False
    sandbox_uid: int = 65534
    sandbox_gid: int = 65534

    data_dir: Path = Path("data/mini_codex4lc")
    outputs_dir: Path = Path("outputs/mini_codex4lc")
    db_path: Path = Path("data/mini_codex4lc/practice.db")

    leetcode_cookie: str = ""
    leetcode_csrf_token: str = ""
    leetcode_submit_timeout_seconds: float = 30.0
