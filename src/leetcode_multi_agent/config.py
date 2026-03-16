from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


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
    log_dir: Path = Path("data/logs")
    log_jsonl_per_run: bool = True
    log_prompt_mode: str = "hash"
    log_code_mode: str = "off"
    log_max_bytes: int = 5_000_000
    log_backup_count: int = 5
    log_preview_chars: int = 160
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
    data_dir: Path = Path("data")
    outputs_dir: Path = Path("outputs")
    db_path: Path = Path("data/practice.db")


def _parse_profiles(raw: str) -> list[str]:
    profiles = [item.strip() for item in raw.split(",") if item.strip()]
    if not profiles:
        return ["baseline"]
    return profiles


def _parse_bool(raw: str, default: bool = True) -> bool:
    value = raw.strip().lower()
    if not value:
        return default
    return value in {"1", "true", "yes", "on", "y"}


def _parse_choice(raw: str, default: str, choices: set[str]) -> str:
    value = raw.strip().lower()
    if not value:
        return default
    if value not in choices:
        return default
    return value


def load_settings(backend_override: str | None = None, model_override: str | None = None) -> Settings:
    load_dotenv()

    data_dir = Path(os.getenv("LMA_DATA_DIR", "data"))
    outputs_dir = Path(os.getenv("LMA_OUTPUTS_DIR", "outputs"))
    db_path = Path(os.getenv("LMA_DB_PATH", str(data_dir / "practice.db")))
    log_dir = Path(os.getenv("LMA_LOG_DIR", str(data_dir / "logs")))

    settings = Settings(
        backend=(backend_override or os.getenv("LMA_BACKEND", "openai")).strip().lower(),
        model=(model_override or os.getenv("LLM_MODEL_ID", os.getenv("OPENAI_MODEL", "qwen3-coder-next:latest"))).strip(),
        api_key=os.getenv("LLM_API_KEY", os.getenv("OPENAI_API_KEY", "ollama")).strip(),
        base_url=os.getenv("LLM_BASE_URL", os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1")).strip(),
        temperature=float(os.getenv("LMA_TEMPERATURE", "0.2")),
        timeout_seconds=float(os.getenv("LMA_TIMEOUT_SECONDS", "8")),
        api_timeout_seconds=float(os.getenv("LMA_API_TIMEOUT_SECONDS", "60")),
        api_max_retries=int(os.getenv("LMA_API_MAX_RETRIES", "1")),
        solver_profiles=_parse_profiles(os.getenv("LMA_SOLVER_PROFILES", "baseline,optimized,conservative")),
        max_solver_workers=int(os.getenv("LMA_MAX_SOLVER_WORKERS", "3")),
        serial_llm_calls=_parse_bool(os.getenv("LMA_SERIAL_LLM_CALLS", "1"), default=True),
        rag_top_k=int(os.getenv("LMA_RAG_TOP_K", "3")),
        enable_rag=_parse_bool(os.getenv("LMA_ENABLE_RAG", "1"), default=True),
        trend_window=int(os.getenv("LMA_TREND_WINDOW", "30")),
        max_test_rounds=int(os.getenv("LMA_MAX_TEST_ROUNDS", "2")),
        generated_test_max_cases=int(os.getenv("LMA_GENERATED_TEST_MAX_CASES", "200")),
        generated_test_seed=int(os.getenv("LMA_GENERATED_TEST_SEED", "42")),
        generated_test_timeout_seconds=float(os.getenv("LMA_GENERATED_TEST_TIMEOUT_SECONDS", "12")),
        enable_score_agent=_parse_bool(os.getenv("LMA_ENABLE_SCORE_AGENT", "1"), default=True),
        score_fusion_alpha=float(os.getenv("LMA_SCORE_FUSION_ALPHA", "0.6")),
        score_confidence_threshold=float(os.getenv("LMA_SCORE_CONFIDENCE_THRESHOLD", "0.65")),
        log_level=os.getenv("LMA_LOG_LEVEL", "INFO").strip().upper(),
        log_format=_parse_choice(os.getenv("LMA_LOG_FORMAT", "both"), "both", {"console", "json", "both"}),
        log_dir=log_dir,
        log_jsonl_per_run=_parse_bool(os.getenv("LMA_LOG_JSONL_PER_RUN", "1"), default=True),
        log_prompt_mode=_parse_choice(os.getenv("LMA_LOG_PROMPT_MODE", "hash"), "hash", {"off", "hash", "preview"}),
        log_code_mode=_parse_choice(os.getenv("LMA_LOG_CODE_MODE", "off"), "off", {"off", "hash", "preview"}),
        log_max_bytes=int(os.getenv("LMA_LOG_MAX_BYTES", "5000000")),
        log_backup_count=int(os.getenv("LMA_LOG_BACKUP_COUNT", "5")),
        log_preview_chars=int(os.getenv("LMA_LOG_PREVIEW_CHARS", "160")),
        sandbox_backend=_parse_choice(os.getenv("LMA_SANDBOX_BACKEND", "auto"), "auto", {"auto", "process", "nsjail"}),
        sandbox_nsjail_path=os.getenv("LMA_SANDBOX_NSJAIL_PATH", "nsjail").strip(),
        sandbox_memory_limit_mb=int(os.getenv("LMA_SANDBOX_MEMORY_MB", "256")),
        sandbox_max_cpus=int(os.getenv("LMA_SANDBOX_MAX_CPUS", "1")),
        sandbox_max_processes=int(os.getenv("LMA_SANDBOX_MAX_PROCESSES", "64")),
        sandbox_max_open_files=int(os.getenv("LMA_SANDBOX_MAX_OPEN_FILES", "64")),
        sandbox_disable_network=_parse_bool(os.getenv("LMA_SANDBOX_DISABLE_NETWORK", "1"), default=True),
        sandbox_rootless_compat=_parse_bool(os.getenv("LMA_SANDBOX_ROOTLESS_COMPAT", "1"), default=True),
        sandbox_uid=int(os.getenv("LMA_SANDBOX_UID", "65534")),
        sandbox_gid=int(os.getenv("LMA_SANDBOX_GID", "65534")),
        leetcode_cookie=os.getenv("LMA_LEETCODE_COOKIE", os.getenv("LEETCODE_COOKIE", "")).strip(),
        leetcode_csrf_token=os.getenv("LMA_LEETCODE_CSRF_TOKEN", os.getenv("LEETCODE_CSRF_TOKEN", "")).strip(),
        leetcode_submit_timeout_seconds=float(os.getenv("LMA_LEETCODE_SUBMIT_TIMEOUT_SECONDS", "30")),
        data_dir=data_dir,
        outputs_dir=outputs_dir,
        db_path=db_path,
    )

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.outputs_dir.mkdir(parents=True, exist_ok=True)
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    return settings
