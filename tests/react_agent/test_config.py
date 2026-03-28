from __future__ import annotations

from pathlib import Path

from react_agent.config import load_settings


def _clear_env(monkeypatch) -> None:
    keys = [
        "RA_ENV_FILE",
        "RA_MODEL",
        "RA_API_KEY",
        "RA_BASE_URL",
        "RA_API_TIMEOUT_SECONDS",
        "RA_MAX_OUTPUT_TOKENS",
        "RA_DATA_DIR",
        "RA_OUTPUTS_DIR",
        "RA_DB_PATH",
        "RA_LOG_DIR",
        "RA_LOG_DB_PATH",
        "RA_MAX_STEPS",
        "RA_MEMORY_TOP_K",
        "RA_ENABLE_DUEL",
        "RA_DUEL_TOP_K",
        "RA_DUEL_MAX_CASES",
        "RA_TOOL_ALLOWLIST_PROFILE",
        "RA_TOOL_ALLOWLIST_PATH",
        "RA_LEETCODE_COOKIE",
        "RA_LEETCODE_CSRF_TOKEN",
        "RA_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
        "RA_SANDBOX_FAIL_ON_DEGRADE",
        "MA_REACT_AGENT_MAX_STEPS",
        "MA_REACT_AGENT_MAX_OUTPUT_TOKENS",
        "MA_REACT_AGENT_MEMORY_TOP_K",
        "MA_REACT_AGENT_ENABLE_DUEL",
        "MA_REACT_AGENT_DUEL_TOP_K",
        "MA_REACT_AGENT_DUEL_MAX_CASES",
        "MA_REACT_AGENT_TOOL_ALLOWLIST_PROFILE",
        "MA_REACT_AGENT_TOOL_ALLOWLIST_PATH",
        "MA_LEETCODE_COOKIE",
        "MA_LEETCODE_CSRF_TOKEN",
        "MA_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
        "MA_SANDBOX_FAIL_ON_DEGRADE",
        "LLM_MODEL_ID",
        "LLM_API_KEY",
        "LLM_BASE_URL",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)


def test_load_settings_prefers_react_namespace(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)

    env_file = tmp_path / ".env.react_agent"
    env_file.write_text(
        "\n".join(
            [
                "RA_MODEL=react-model",
                "RA_API_KEY=react-key",
                "RA_BASE_URL=http://localhost:11434/v1",
                "RA_API_TIMEOUT_SECONDS=300",
                "RA_MAX_OUTPUT_TOKENS=10000",
                f"RA_DATA_DIR={tmp_path / 'data_react'}",
                f"RA_OUTPUTS_DIR={tmp_path / 'outputs_react'}",
                "RA_MAX_STEPS=11",
                "RA_MEMORY_TOP_K=5",
                "RA_SANDBOX_FAIL_ON_DEGRADE=1",
                "RA_LEETCODE_COOKIE=csrftoken=react; session=react",
                "RA_LEETCODE_CSRF_TOKEN=react",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)
    assert settings.model == "react-model"
    assert settings.api_key == "react-key"
    assert settings.api_timeout_seconds == 300
    assert settings.max_output_tokens == 10000
    assert settings.data_dir == tmp_path / "data_react"
    assert settings.outputs_dir == tmp_path / "outputs_react"
    assert settings.react_agent_max_steps == 11
    assert settings.react_agent_memory_top_k == 5
    assert settings.sandbox_fail_on_degrade is True
    assert settings.react_agent_enable_duel is True
    assert settings.leetcode_cookie.startswith("csrftoken=react")
    assert settings.leetcode_csrf_token == "react"


def test_load_settings_supports_shared_workspace_fallbacks(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)

    env_file = tmp_path / ".env.compat"
    env_file.write_text(
        "\n".join(
            [
                "LLM_MODEL_ID=qwen-old",
                "LLM_API_KEY=ollama",
                "LLM_BASE_URL=http://localhost:11434/v1",
                "MA_REACT_AGENT_MAX_OUTPUT_TOKENS=9000",
                "MA_REACT_AGENT_MAX_STEPS=9",
                "MA_REACT_AGENT_MEMORY_TOP_K=4",
                "MA_REACT_AGENT_ENABLE_DUEL=0",
                "MA_REACT_AGENT_DUEL_TOP_K=3",
                "MA_REACT_AGENT_DUEL_MAX_CASES=64",
                "MA_REACT_AGENT_TOOL_ALLOWLIST_PROFILE=online",
                "MA_REACT_AGENT_TOOL_ALLOWLIST_PATH=custom-allowlist.json",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)
    assert settings.model == "qwen-old"
    assert settings.api_key == "ollama"
    assert settings.max_output_tokens == 9000
    assert settings.react_agent_max_steps == 9
    assert settings.react_agent_memory_top_k == 4
    assert settings.react_agent_enable_duel is False
    assert settings.react_agent_duel_top_k == 3
    assert settings.react_agent_duel_max_cases == 64
    assert settings.react_agent_tool_allowlist_profile == "online"
    assert settings.react_agent_tool_allowlist_path == "custom-allowlist.json"


def test_load_settings_falls_back_to_local_dotenv_when_explicit_file_missing(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    (tmp_path / ".env").write_text(
        "\n".join(
            [
                "MA_LEETCODE_COOKIE=csrftoken=demo; session=abc",
                "LLM_MODEL_ID=qwen-local",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=tmp_path / ".env.react_agent")

    assert settings.model == "qwen-local"
    assert settings.leetcode_cookie.startswith("csrftoken=demo")


def test_load_settings_uses_stronger_defaults_when_unset(monkeypatch) -> None:
    _clear_env(monkeypatch)

    settings = load_settings(env_file=None)

    assert settings.react_agent_max_steps == 24
    assert settings.api_timeout_seconds == 240
    assert settings.max_output_tokens == 8192
