from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from .model import MiniCodexSettings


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


def _first_env(*keys: str, default: str = "") -> str:
    for key in keys:
        value = os.getenv(key)
        if value is not None and str(value).strip() != "":
            return str(value)
    return default


def _resolve_env_file(env_file: str | Path | None) -> Path | None:
    if env_file:
        explicit = Path(env_file).expanduser()
        if explicit.exists():
            return explicit

    from_env = os.getenv("MC4LC_ENV_FILE", "").strip()
    if from_env:
        explicit_env = Path(from_env).expanduser()
        if explicit_env.exists():
            return explicit_env

    local_mc4lc = Path(".env.mini_codex4lc")
    if local_mc4lc.exists():
        return local_mc4lc

    local_dotenv = Path(".env")
    if local_dotenv.exists():
        return local_dotenv

    return None


def load_settings(
    backend_override: str | None = None,
    model_override: str | None = None,
    env_file: str | Path | None = None,
) -> MiniCodexSettings:
    dotenv_path = _resolve_env_file(env_file)
    if dotenv_path is not None:
        load_dotenv(dotenv_path=dotenv_path, override=False)
    else:
        load_dotenv(override=False)

    data_dir = Path(_first_env("MC4LC_DATA_DIR", default="data/mini_codex4lc"))
    outputs_dir = Path(_first_env("MC4LC_OUTPUTS_DIR", default="outputs/mini_codex4lc"))
    db_path = Path(_first_env("MC4LC_DB_PATH", default=str(data_dir / "practice.db")))
    log_dir = Path(_first_env("MC4LC_LOG_DIR", default=str(data_dir / "logs")))
    log_db_path = Path(_first_env("MC4LC_LOG_DB_PATH", default=str(log_dir / "events.db")))

    settings = MiniCodexSettings(
        backend=(backend_override or _first_env("MC4LC_BACKEND", "LMA_BACKEND", default="openai")).strip().lower(),
        model=(model_override or _first_env("MC4LC_MODEL", "LLM_MODEL_ID", "OPENAI_MODEL", default="qwen3-coder-next:latest")).strip(),
        api_key=_first_env("MC4LC_API_KEY", "LLM_API_KEY", "OPENAI_API_KEY", default="ollama").strip(),
        base_url=_first_env("MC4LC_BASE_URL", "LLM_BASE_URL", "OPENAI_BASE_URL", default="http://localhost:11434/v1").strip(),
        temperature=float(_first_env("MC4LC_TEMPERATURE", "LMA_TEMPERATURE", default="0.2")),
        timeout_seconds=float(_first_env("MC4LC_TIMEOUT_SECONDS", "LMA_TIMEOUT_SECONDS", default="8")),
        api_timeout_seconds=float(_first_env("MC4LC_API_TIMEOUT_SECONDS", "LMA_API_TIMEOUT_SECONDS", default="60")),
        api_max_retries=int(_first_env("MC4LC_API_MAX_RETRIES", "LMA_API_MAX_RETRIES", default="1")),
        mini_codex4lc_prompt_profile=_first_env("MC4LC_PROMPT_PROFILE", "LMA_MINI_CODEX4LC_PROMPT_PROFILE", default="default").strip() or "default",
        mini_codex4lc_prompt_config_path=_first_env("MC4LC_PROMPT_CONFIG_PATH", "LMA_MINI_CODEX4LC_PROMPT_CONFIG_PATH", default="").strip(),
        mini_codex4lc_max_steps=max(1, int(_first_env("MC4LC_MAX_STEPS", "LMA_MINI_CODEX4LC_MAX_STEPS", default="16"))),
        mini_codex4lc_max_tool_errors=max(0, int(_first_env("MC4LC_MAX_TOOL_ERRORS", "LMA_MINI_CODEX4LC_MAX_TOOL_ERRORS", default="4"))),
        mini_codex4lc_observation_window=max(
            1,
            int(_first_env("MC4LC_OBSERVATION_WINDOW", "LMA_MINI_CODEX4LC_OBSERVATION_WINDOW", default="8")),
        ),
        mini_codex4lc_observation_preview_chars=max(
            80,
            int(_first_env("MC4LC_OBSERVATION_PREVIEW_CHARS", "LMA_MINI_CODEX4LC_OBSERVATION_PREVIEW_CHARS", default="260")),
        ),
        mini_codex4lc_enable_memory_retrieval=_parse_bool(
            _first_env("MC4LC_ENABLE_MEMORY_RETRIEVAL", "LMA_MINI_CODEX4LC_ENABLE_MEMORY_RETRIEVAL", default="1"),
            default=True,
        ),
        mini_codex4lc_memory_top_k=max(
            1,
            int(_first_env("MC4LC_MEMORY_TOP_K", "LMA_MINI_CODEX4LC_MEMORY_TOP_K", default="3")),
        ),
        mini_codex4lc_enable_duel=_parse_bool(
            _first_env("MC4LC_ENABLE_DUEL", "LMA_MINI_CODEX4LC_ENABLE_DUEL", default="1"),
            default=True,
        ),
        mini_codex4lc_state_max_turns=max(
            1,
            int(_first_env("MC4LC_STATE_MAX_TURNS", "LMA_MINI_CODEX4LC_STATE_MAX_TURNS", default="3")),
        ),
        mini_codex4lc_max_base_repair_rounds=max(
            0,
            int(
                _first_env(
                    "MC4LC_MAX_BASE_REPAIR_ROUNDS",
                    "LMA_MINI_CODEX4LC_MAX_BASE_REPAIR_ROUNDS",
                    default="2",
                )
            ),
        ),
        mini_codex4lc_max_duel_repair_rounds=max(
            0,
            int(
                _first_env(
                    "MC4LC_MAX_DUEL_REPAIR_ROUNDS",
                    "LMA_MINI_CODEX4LC_MAX_DUEL_REPAIR_ROUNDS",
                    default="2",
                )
            ),
        ),
        mini_codex4lc_duel_top_k=max(
            1,
            int(_first_env("MC4LC_DUEL_TOP_K", "LMA_MINI_CODEX4LC_DUEL_TOP_K", default="5")),
        ),
        mini_codex4lc_duel_max_cases=max(
            1,
            int(_first_env("MC4LC_DUEL_MAX_CASES", "LMA_MINI_CODEX4LC_DUEL_MAX_CASES", default="128")),
        ),
        max_test_rounds=max(0, int(_first_env("MC4LC_MAX_TEST_ROUNDS", "LMA_MAX_TEST_ROUNDS", default="2"))),
        generated_test_max_cases=max(
            1,
            int(_first_env("MC4LC_GENERATED_TEST_MAX_CASES", "LMA_GENERATED_TEST_MAX_CASES", default="200")),
        ),
        generated_test_seed=int(_first_env("MC4LC_GENERATED_TEST_SEED", "LMA_GENERATED_TEST_SEED", default="42")),
        generated_test_timeout_seconds=float(
            _first_env("MC4LC_GENERATED_TEST_TIMEOUT_SECONDS", "LMA_GENERATED_TEST_TIMEOUT_SECONDS", default="12")
        ),
        log_level=_first_env("MC4LC_LOG_LEVEL", "LMA_LOG_LEVEL", default="INFO").strip().upper(),
        log_format=_parse_choice(
            _first_env("MC4LC_LOG_FORMAT", "LMA_LOG_FORMAT", default="both"),
            "both",
            {"console", "json", "both"},
        ),
        log_dir=log_dir,
        log_jsonl_per_run=_parse_bool(_first_env("MC4LC_LOG_JSONL_PER_RUN", "LMA_LOG_JSONL_PER_RUN", default="1"), default=True),
        log_sqlite_enabled=_parse_bool(_first_env("MC4LC_LOG_SQLITE_ENABLED", "LMA_LOG_SQLITE_ENABLED", default="1"), default=True),
        log_prompt_mode=_parse_choice(
            _first_env("MC4LC_LOG_PROMPT_MODE", "LMA_LOG_PROMPT_MODE", default="hash"),
            "hash",
            {"off", "hash", "preview"},
        ),
        log_code_mode=_parse_choice(
            _first_env("MC4LC_LOG_CODE_MODE", "LMA_LOG_CODE_MODE", default="off"),
            "off",
            {"off", "hash", "preview"},
        ),
        log_max_bytes=int(_first_env("MC4LC_LOG_MAX_BYTES", "LMA_LOG_MAX_BYTES", default="5000000")),
        log_backup_count=int(_first_env("MC4LC_LOG_BACKUP_COUNT", "LMA_LOG_BACKUP_COUNT", default="5")),
        log_preview_chars=int(_first_env("MC4LC_LOG_PREVIEW_CHARS", "LMA_LOG_PREVIEW_CHARS", default="160")),
        log_db_path=log_db_path,
        sandbox_backend=_parse_choice(
            _first_env("MC4LC_SANDBOX_BACKEND", "LMA_SANDBOX_BACKEND", default="auto"),
            "auto",
            {"auto", "process", "nsjail"},
        ),
        sandbox_nsjail_path=_first_env("MC4LC_SANDBOX_NSJAIL_PATH", "LMA_SANDBOX_NSJAIL_PATH", default="nsjail").strip(),
        sandbox_memory_limit_mb=int(_first_env("MC4LC_SANDBOX_MEMORY_MB", "LMA_SANDBOX_MEMORY_MB", default="256")),
        sandbox_max_cpus=int(_first_env("MC4LC_SANDBOX_MAX_CPUS", "LMA_SANDBOX_MAX_CPUS", default="1")),
        sandbox_max_processes=int(_first_env("MC4LC_SANDBOX_MAX_PROCESSES", "LMA_SANDBOX_MAX_PROCESSES", default="64")),
        sandbox_max_open_files=int(_first_env("MC4LC_SANDBOX_MAX_OPEN_FILES", "LMA_SANDBOX_MAX_OPEN_FILES", default="64")),
        sandbox_disable_network=_parse_bool(
            _first_env("MC4LC_SANDBOX_DISABLE_NETWORK", "LMA_SANDBOX_DISABLE_NETWORK", default="1"),
            default=True,
        ),
        sandbox_rootless_compat=_parse_bool(
            _first_env("MC4LC_SANDBOX_ROOTLESS_COMPAT", "LMA_SANDBOX_ROOTLESS_COMPAT", default="1"),
            default=True,
        ),
        sandbox_fail_on_degrade=_parse_bool(
            _first_env("MC4LC_SANDBOX_FAIL_ON_DEGRADE", "LMA_SANDBOX_FAIL_ON_DEGRADE", default="0"),
            default=False,
        ),
        sandbox_uid=int(_first_env("MC4LC_SANDBOX_UID", "LMA_SANDBOX_UID", default="65534")),
        sandbox_gid=int(_first_env("MC4LC_SANDBOX_GID", "LMA_SANDBOX_GID", default="65534")),
        data_dir=data_dir,
        outputs_dir=outputs_dir,
        db_path=db_path,
        leetcode_cookie=_first_env("MC4LC_LEETCODE_COOKIE", "LMA_LEETCODE_COOKIE", "LEETCODE_COOKIE", default="").strip(),
        leetcode_csrf_token=_first_env("MC4LC_LEETCODE_CSRF_TOKEN", "LMA_LEETCODE_CSRF_TOKEN", "LEETCODE_CSRF_TOKEN", default="").strip(),
        leetcode_submit_timeout_seconds=float(
            _first_env(
                "MC4LC_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
                "LMA_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
                default="30",
            )
        ),
    )

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.outputs_dir.mkdir(parents=True, exist_ok=True)
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    settings.log_db_path.parent.mkdir(parents=True, exist_ok=True)
    return settings
