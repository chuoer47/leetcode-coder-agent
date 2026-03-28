from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from .model import ReactAgentSettings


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

    from_env = os.getenv("RA_ENV_FILE", "").strip()
    if from_env:
        explicit_env = Path(from_env).expanduser()
        if explicit_env.exists():
            return explicit_env

    local_react_agent = Path(".env.react_agent")
    if local_react_agent.exists():
        return local_react_agent

    local_dotenv = Path(".env")
    if local_dotenv.exists():
        return local_dotenv

    return None


def load_settings(
    backend_override: str | None = None,
    model_override: str | None = None,
    env_file: str | Path | None = None,
) -> ReactAgentSettings:
    dotenv_path = _resolve_env_file(env_file)
    if dotenv_path is not None:
        load_dotenv(dotenv_path=dotenv_path, override=False)
    else:
        load_dotenv(override=False)

    data_dir = Path(_first_env("RA_DATA_DIR", default="data/react_agent"))
    outputs_dir = Path(_first_env("RA_OUTPUTS_DIR", default="outputs/react_agent"))
    db_path = Path(_first_env("RA_DB_PATH", default=str(data_dir / "practice.db")))
    log_dir = Path(_first_env("RA_LOG_DIR", default=str(data_dir / "logs")))
    log_db_path = Path(_first_env("RA_LOG_DB_PATH", default=str(log_dir / "events.db")))

    settings = ReactAgentSettings(
        backend=(backend_override or _first_env("RA_BACKEND", "MA_BACKEND", default="openai")).strip().lower(),
        model=(model_override or _first_env("RA_MODEL", "LLM_MODEL_ID", "OPENAI_MODEL", default="qwen3-coder-next:latest")).strip(),
        api_key=_first_env("RA_API_KEY", "LLM_API_KEY", "OPENAI_API_KEY", default="ollama").strip(),
        base_url=_first_env("RA_BASE_URL", "LLM_BASE_URL", "OPENAI_BASE_URL", default="http://localhost:11434/v1").strip(),
        temperature=float(_first_env("RA_TEMPERATURE", "MA_TEMPERATURE", default="0.2")),
        timeout_seconds=float(_first_env("RA_TIMEOUT_SECONDS", "MA_TIMEOUT_SECONDS", default="8")),
        api_timeout_seconds=float(_first_env("RA_API_TIMEOUT_SECONDS", "MA_API_TIMEOUT_SECONDS", default="240")),
        api_max_retries=int(_first_env("RA_API_MAX_RETRIES", "MA_API_MAX_RETRIES", default="1")),
        max_output_tokens=max(
            1,
            int(
                _first_env(
                    "RA_MAX_OUTPUT_TOKENS",
                    "MA_REACT_AGENT_MAX_OUTPUT_TOKENS",
                    "MA_MAX_OUTPUT_TOKENS",
                    default="8192",
                )
            ),
        ),
        react_agent_prompt_profile=_first_env("RA_PROMPT_PROFILE", "MA_REACT_AGENT_PROMPT_PROFILE", default="default").strip() or "default",
        react_agent_prompt_config_path=_first_env("RA_PROMPT_CONFIG_PATH", "MA_REACT_AGENT_PROMPT_CONFIG_PATH", default="").strip(),
        react_agent_max_steps=max(1, int(_first_env("RA_MAX_STEPS", "MA_REACT_AGENT_MAX_STEPS", default="24"))),
        react_agent_max_tool_errors=max(0, int(_first_env("RA_MAX_TOOL_ERRORS", "MA_REACT_AGENT_MAX_TOOL_ERRORS", default="4"))),
        react_agent_observation_window=max(
            1,
            int(_first_env("RA_OBSERVATION_WINDOW", "MA_REACT_AGENT_OBSERVATION_WINDOW", default="8")),
        ),
        react_agent_observation_preview_chars=max(
            80,
            int(_first_env("RA_OBSERVATION_PREVIEW_CHARS", "MA_REACT_AGENT_OBSERVATION_PREVIEW_CHARS", default="260")),
        ),
        react_agent_enable_memory_retrieval=_parse_bool(
            _first_env("RA_ENABLE_MEMORY_RETRIEVAL", "MA_REACT_AGENT_ENABLE_MEMORY_RETRIEVAL", default="1"),
            default=True,
        ),
        react_agent_memory_top_k=max(
            1,
            int(_first_env("RA_MEMORY_TOP_K", "MA_REACT_AGENT_MEMORY_TOP_K", default="3")),
        ),
        react_agent_enable_duel=_parse_bool(
            _first_env("RA_ENABLE_DUEL", "MA_REACT_AGENT_ENABLE_DUEL", default="1"),
            default=True,
        ),
        react_agent_duel_top_k=max(
            1,
            int(_first_env("RA_DUEL_TOP_K", "MA_REACT_AGENT_DUEL_TOP_K", default="5")),
        ),
        react_agent_duel_max_cases=max(
            1,
            int(_first_env("RA_DUEL_MAX_CASES", "MA_REACT_AGENT_DUEL_MAX_CASES", default="128")),
        ),
        react_agent_tool_allowlist_profile=_first_env(
            "RA_TOOL_ALLOWLIST_PROFILE",
            "MA_REACT_AGENT_TOOL_ALLOWLIST_PROFILE",
            default="default",
        ).strip()
        or "default",
        react_agent_tool_allowlist_path=_first_env(
            "RA_TOOL_ALLOWLIST_PATH",
            "MA_REACT_AGENT_TOOL_ALLOWLIST_PATH",
            default="",
        ).strip(),
        max_test_rounds=max(0, int(_first_env("RA_MAX_TEST_ROUNDS", "MA_MAX_TEST_ROUNDS", default="2"))),
        generated_test_max_cases=max(
            1,
            int(_first_env("RA_GENERATED_TEST_MAX_CASES", "MA_GENERATED_TEST_MAX_CASES", default="200")),
        ),
        generated_test_seed=int(_first_env("RA_GENERATED_TEST_SEED", "MA_GENERATED_TEST_SEED", default="42")),
        generated_test_timeout_seconds=float(
            _first_env("RA_GENERATED_TEST_TIMEOUT_SECONDS", "MA_GENERATED_TEST_TIMEOUT_SECONDS", default="12")
        ),
        log_level=_first_env("RA_LOG_LEVEL", "MA_LOG_LEVEL", default="INFO").strip().upper(),
        log_format=_parse_choice(
            _first_env("RA_LOG_FORMAT", "MA_LOG_FORMAT", default="both"),
            "both",
            {"console", "json", "both"},
        ),
        log_dir=log_dir,
        log_jsonl_per_run=_parse_bool(_first_env("RA_LOG_JSONL_PER_RUN", "MA_LOG_JSONL_PER_RUN", default="1"), default=True),
        log_sqlite_enabled=_parse_bool(_first_env("RA_LOG_SQLITE_ENABLED", "MA_LOG_SQLITE_ENABLED", default="1"), default=True),
        log_prompt_mode=_parse_choice(
            _first_env("RA_LOG_PROMPT_MODE", "MA_LOG_PROMPT_MODE", default="hash"),
            "hash",
            {"off", "hash", "preview"},
        ),
        log_code_mode=_parse_choice(
            _first_env("RA_LOG_CODE_MODE", "MA_LOG_CODE_MODE", default="off"),
            "off",
            {"off", "hash", "preview"},
        ),
        log_max_bytes=int(_first_env("RA_LOG_MAX_BYTES", "MA_LOG_MAX_BYTES", default="5000000")),
        log_backup_count=int(_first_env("RA_LOG_BACKUP_COUNT", "MA_LOG_BACKUP_COUNT", default="5")),
        log_preview_chars=int(_first_env("RA_LOG_PREVIEW_CHARS", "MA_LOG_PREVIEW_CHARS", default="160")),
        log_db_path=log_db_path,
        sandbox_backend=_parse_choice(
            _first_env("RA_SANDBOX_BACKEND", "MA_SANDBOX_BACKEND", default="auto"),
            "auto",
            {"auto", "process", "nsjail"},
        ),
        sandbox_nsjail_path=_first_env("RA_SANDBOX_NSJAIL_PATH", "MA_SANDBOX_NSJAIL_PATH", default="nsjail").strip(),
        sandbox_memory_limit_mb=int(_first_env("RA_SANDBOX_MEMORY_MB", "MA_SANDBOX_MEMORY_MB", default="256")),
        sandbox_max_cpus=int(_first_env("RA_SANDBOX_MAX_CPUS", "MA_SANDBOX_MAX_CPUS", default="1")),
        sandbox_max_processes=int(_first_env("RA_SANDBOX_MAX_PROCESSES", "MA_SANDBOX_MAX_PROCESSES", default="64")),
        sandbox_max_open_files=int(_first_env("RA_SANDBOX_MAX_OPEN_FILES", "MA_SANDBOX_MAX_OPEN_FILES", default="64")),
        sandbox_disable_network=_parse_bool(
            _first_env("RA_SANDBOX_DISABLE_NETWORK", "MA_SANDBOX_DISABLE_NETWORK", default="1"),
            default=True,
        ),
        sandbox_rootless_compat=_parse_bool(
            _first_env("RA_SANDBOX_ROOTLESS_COMPAT", "MA_SANDBOX_ROOTLESS_COMPAT", default="1"),
            default=True,
        ),
        sandbox_fail_on_degrade=_parse_bool(
            _first_env("RA_SANDBOX_FAIL_ON_DEGRADE", "MA_SANDBOX_FAIL_ON_DEGRADE", default="0"),
            default=False,
        ),
        sandbox_uid=int(_first_env("RA_SANDBOX_UID", "MA_SANDBOX_UID", default="65534")),
        sandbox_gid=int(_first_env("RA_SANDBOX_GID", "MA_SANDBOX_GID", default="65534")),
        data_dir=data_dir,
        outputs_dir=outputs_dir,
        db_path=db_path,
        leetcode_cookie=_first_env("RA_LEETCODE_COOKIE", "MA_LEETCODE_COOKIE", "LEETCODE_COOKIE", default="").strip(),
        leetcode_csrf_token=_first_env("RA_LEETCODE_CSRF_TOKEN", "MA_LEETCODE_CSRF_TOKEN", "LEETCODE_CSRF_TOKEN", default="").strip(),
        leetcode_submit_timeout_seconds=float(
            _first_env(
                "RA_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
                "MA_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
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
