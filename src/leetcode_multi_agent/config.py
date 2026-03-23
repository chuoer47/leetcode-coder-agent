from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from .model import Settings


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


def _resolve_env_file(env_file: str | Path | None) -> Path | None:
    if env_file:
        return Path(env_file).expanduser()

    from_env = os.getenv("LMA_ENV_FILE", "").strip()
    if from_env:
        return Path(from_env).expanduser()

    local_lma = Path(".env.leetcode_multi_agent")
    if local_lma.exists():
        return local_lma

    local_dotenv = Path(".env")
    if local_dotenv.exists():
        return local_dotenv

    return None


def load_settings(
    backend_override: str | None = None,
    model_override: str | None = None,
    env_file: str | Path | None = None,
) -> Settings:
    dotenv_path = _resolve_env_file(env_file)
    if dotenv_path is not None:
        load_dotenv(dotenv_path=dotenv_path, override=False)
    else:
        load_dotenv(override=False)

    data_dir = Path(os.getenv("LMA_DATA_DIR", "data/leetcode_multi_agent"))
    outputs_dir = Path(os.getenv("LMA_OUTPUTS_DIR", "outputs"))
    db_path = Path(os.getenv("LMA_DB_PATH", str(data_dir / "practice.db")))
    log_dir = Path(os.getenv("LMA_LOG_DIR", str(data_dir / "logs")))
    log_db_path = Path(os.getenv("LMA_LOG_DB_PATH", str(log_dir / "events.db")))

    settings = Settings(
        backend=(backend_override or os.getenv("LMA_BACKEND", "openai")).strip().lower(),
        model=(model_override or os.getenv("LLM_MODEL_ID", os.getenv("OPENAI_MODEL", "qwen3-coder-next:latest"))).strip(),
        api_key=os.getenv("LLM_API_KEY", os.getenv("OPENAI_API_KEY", "ollama")).strip(),
        base_url=os.getenv("LLM_BASE_URL", os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1")).strip(),
        temperature=float(os.getenv("LMA_TEMPERATURE", "0.2")),
        timeout_seconds=float(os.getenv("LMA_TIMEOUT_SECONDS", "8")),
        api_timeout_seconds=float(os.getenv("LMA_API_TIMEOUT_SECONDS", "60")),
        api_max_retries=int(os.getenv("LMA_API_MAX_RETRIES", "1")),
        prompt_profile=os.getenv("LMA_PROMPT_PROFILE", "default").strip() or "default",
        prompt_config_path=os.getenv("LMA_PROMPT_CONFIG_PATH", "").strip(),
        mini_codex4lc_prompt_profile=os.getenv("LMA_MINI_CODEX4LC_PROMPT_PROFILE", "default").strip() or "default",
        mini_codex4lc_prompt_config_path=os.getenv("LMA_MINI_CODEX4LC_PROMPT_CONFIG_PATH", "").strip(),
        mini_codex4lc_max_steps=max(1, int(os.getenv("LMA_MINI_CODEX4LC_MAX_STEPS", "8"))),
        mini_codex4lc_max_tool_errors=max(0, int(os.getenv("LMA_MINI_CODEX4LC_MAX_TOOL_ERRORS", "2"))),
        mini_codex4lc_observation_window=max(1, int(os.getenv("LMA_MINI_CODEX4LC_OBSERVATION_WINDOW", "8"))),
        mini_codex4lc_observation_preview_chars=max(
            80,
            int(os.getenv("LMA_MINI_CODEX4LC_OBSERVATION_PREVIEW_CHARS", "260")),
        ),
        mini_codex4lc_enable_memory_retrieval=_parse_bool(
            os.getenv("LMA_MINI_CODEX4LC_ENABLE_MEMORY_RETRIEVAL", os.getenv("LMA_ENABLE_RAG", "1")),
            default=True,
        ),
        mini_codex4lc_memory_top_k=max(1, int(os.getenv("LMA_MINI_CODEX4LC_MEMORY_TOP_K", os.getenv("LMA_RAG_TOP_K", "3")))),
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
        log_sqlite_enabled=_parse_bool(os.getenv("LMA_LOG_SQLITE_ENABLED", "1"), default=True),
        log_prompt_mode=_parse_choice(os.getenv("LMA_LOG_PROMPT_MODE", "hash"), "hash", {"off", "hash", "preview"}),
        log_code_mode=_parse_choice(os.getenv("LMA_LOG_CODE_MODE", "off"), "off", {"off", "hash", "preview"}),
        log_max_bytes=int(os.getenv("LMA_LOG_MAX_BYTES", "5000000")),
        log_backup_count=int(os.getenv("LMA_LOG_BACKUP_COUNT", "5")),
        log_preview_chars=int(os.getenv("LMA_LOG_PREVIEW_CHARS", "160")),
        log_db_path=log_db_path,
        sandbox_backend=_parse_choice(os.getenv("LMA_SANDBOX_BACKEND", "auto"), "auto", {"auto", "process", "nsjail"}),
        sandbox_nsjail_path=os.getenv("LMA_SANDBOX_NSJAIL_PATH", "nsjail").strip(),
        sandbox_memory_limit_mb=int(os.getenv("LMA_SANDBOX_MEMORY_MB", "256")),
        sandbox_max_cpus=int(os.getenv("LMA_SANDBOX_MAX_CPUS", "1")),
        sandbox_max_processes=int(os.getenv("LMA_SANDBOX_MAX_PROCESSES", "64")),
        sandbox_max_open_files=int(os.getenv("LMA_SANDBOX_MAX_OPEN_FILES", "64")),
        sandbox_disable_network=_parse_bool(os.getenv("LMA_SANDBOX_DISABLE_NETWORK", "1"), default=True),
        sandbox_rootless_compat=_parse_bool(os.getenv("LMA_SANDBOX_ROOTLESS_COMPAT", "1"), default=True),
        sandbox_fail_on_degrade=_parse_bool(os.getenv("LMA_SANDBOX_FAIL_ON_DEGRADE", "0"), default=False),
        sandbox_uid=int(os.getenv("LMA_SANDBOX_UID", "65534")),
        sandbox_gid=int(os.getenv("LMA_SANDBOX_GID", "65534")),
        serpapi_api_key=os.getenv("LMA_SERPAPI_API_KEY", os.getenv("SERPAPI_API_KEY", "")).strip(),
        serpapi_base_url=os.getenv("LMA_SERPAPI_BASE_URL", "https://serpapi.com/search.json").strip(),
        serpapi_engine=os.getenv("LMA_SERPAPI_ENGINE", "google").strip(),
        serpapi_gl=os.getenv("LMA_SERPAPI_GL", "cn").strip(),
        serpapi_hl=os.getenv("LMA_SERPAPI_HL", "zh-cn").strip(),
        serpapi_timeout_seconds=float(os.getenv("LMA_SERPAPI_TIMEOUT_SECONDS", "20")),
        serpapi_max_results=max(1, int(os.getenv("LMA_SERPAPI_MAX_RESULTS", "5"))),
        serpapi_cache_ttl_seconds=max(0, int(os.getenv("LMA_SERPAPI_CACHE_TTL_SECONDS", "1800"))),
        serpapi_enable_cache=_parse_bool(os.getenv("LMA_SERPAPI_ENABLE_CACHE", "1"), default=True),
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
    settings.log_db_path.parent.mkdir(parents=True, exist_ok=True)
    return settings
