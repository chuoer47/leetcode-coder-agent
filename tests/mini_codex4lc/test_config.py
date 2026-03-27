from __future__ import annotations

from pathlib import Path

from mini_codex4lc.config import load_settings


def _clear_env(monkeypatch) -> None:
    keys = [
        "MC4LC_ENV_FILE",
        "MC4LC_MODEL",
        "MC4LC_API_KEY",
        "MC4LC_BASE_URL",
        "MC4LC_API_TIMEOUT_SECONDS",
        "MC4LC_MAX_OUTPUT_TOKENS",
        "MC4LC_DATA_DIR",
        "MC4LC_OUTPUTS_DIR",
        "MC4LC_DB_PATH",
        "MC4LC_LOG_DIR",
        "MC4LC_LOG_DB_PATH",
        "MC4LC_MAX_STEPS",
        "MC4LC_MEMORY_TOP_K",
        "MC4LC_ENABLE_DUEL",
        "MC4LC_DUEL_TOP_K",
        "MC4LC_DUEL_MAX_CASES",
        "MC4LC_TOOL_ALLOWLIST_PROFILE",
        "MC4LC_TOOL_ALLOWLIST_PATH",
        "MC4LC_LEETCODE_COOKIE",
        "MC4LC_LEETCODE_CSRF_TOKEN",
        "MC4LC_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
        "MC4LC_SANDBOX_FAIL_ON_DEGRADE",
        "LMA_MINI_CODEX4LC_MAX_STEPS",
        "LMA_MINI_CODEX4LC_MAX_OUTPUT_TOKENS",
        "LMA_MINI_CODEX4LC_MEMORY_TOP_K",
        "LMA_MINI_CODEX4LC_ENABLE_DUEL",
        "LMA_MINI_CODEX4LC_DUEL_TOP_K",
        "LMA_MINI_CODEX4LC_DUEL_MAX_CASES",
        "LMA_MINI_CODEX4LC_TOOL_ALLOWLIST_PROFILE",
        "LMA_MINI_CODEX4LC_TOOL_ALLOWLIST_PATH",
        "LMA_LEETCODE_COOKIE",
        "LMA_LEETCODE_CSRF_TOKEN",
        "LMA_LEETCODE_SUBMIT_TIMEOUT_SECONDS",
        "LMA_SANDBOX_FAIL_ON_DEGRADE",
        "LLM_MODEL_ID",
        "LLM_API_KEY",
        "LLM_BASE_URL",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)


def test_load_settings_prefers_mc4lc_namespace(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)

    env_file = tmp_path / ".env.mini_codex4lc"
    env_file.write_text(
        "\n".join(
            [
                "MC4LC_MODEL=mc4lc-model",
                "MC4LC_API_KEY=mc4lc-key",
                "MC4LC_BASE_URL=http://localhost:11434/v1",
                "MC4LC_API_TIMEOUT_SECONDS=300",
                "MC4LC_MAX_OUTPUT_TOKENS=10000",
                f"MC4LC_DATA_DIR={tmp_path / 'data_mc4lc'}",
                f"MC4LC_OUTPUTS_DIR={tmp_path / 'outputs_mc4lc'}",
                "MC4LC_MAX_STEPS=11",
                "MC4LC_MEMORY_TOP_K=5",
                "MC4LC_SANDBOX_FAIL_ON_DEGRADE=1",
                "MC4LC_LEETCODE_COOKIE=csrftoken=mini; session=mc4lc",
                "MC4LC_LEETCODE_CSRF_TOKEN=mini",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)
    assert settings.model == "mc4lc-model"
    assert settings.api_key == "mc4lc-key"
    assert settings.api_timeout_seconds == 300
    assert settings.max_output_tokens == 10000
    assert settings.data_dir == tmp_path / "data_mc4lc"
    assert settings.outputs_dir == tmp_path / "outputs_mc4lc"
    assert settings.mini_codex4lc_max_steps == 11
    assert settings.mini_codex4lc_memory_top_k == 5
    assert settings.sandbox_fail_on_degrade is True
    assert settings.mini_codex4lc_enable_duel is True
    assert settings.leetcode_cookie.startswith("csrftoken=mini")
    assert settings.leetcode_csrf_token == "mini"


def test_load_settings_supports_lma_fallback_for_compat(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)

    env_file = tmp_path / ".env.compat"
    env_file.write_text(
        "\n".join(
            [
                "LLM_MODEL_ID=qwen-old",
                "LLM_API_KEY=ollama",
                "LLM_BASE_URL=http://localhost:11434/v1",
                "LMA_MINI_CODEX4LC_MAX_OUTPUT_TOKENS=9000",
                "LMA_MINI_CODEX4LC_MAX_STEPS=9",
                "LMA_MINI_CODEX4LC_MEMORY_TOP_K=4",
                "LMA_MINI_CODEX4LC_ENABLE_DUEL=0",
                "LMA_MINI_CODEX4LC_DUEL_TOP_K=3",
                "LMA_MINI_CODEX4LC_DUEL_MAX_CASES=64",
                "LMA_MINI_CODEX4LC_TOOL_ALLOWLIST_PROFILE=online",
                "LMA_MINI_CODEX4LC_TOOL_ALLOWLIST_PATH=custom-allowlist.json",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)
    assert settings.model == "qwen-old"
    assert settings.api_key == "ollama"
    assert settings.max_output_tokens == 9000
    assert settings.mini_codex4lc_max_steps == 9
    assert settings.mini_codex4lc_memory_top_k == 4
    assert settings.mini_codex4lc_enable_duel is False
    assert settings.mini_codex4lc_duel_top_k == 3
    assert settings.mini_codex4lc_duel_max_cases == 64
    assert settings.mini_codex4lc_tool_allowlist_profile == "online"
    assert settings.mini_codex4lc_tool_allowlist_path == "custom-allowlist.json"


def test_load_settings_falls_back_to_local_dotenv_when_explicit_file_missing(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    (tmp_path / ".env").write_text(
        "\n".join(
            [
                "LMA_LEETCODE_COOKIE=csrftoken=demo; session=abc",
                "LLM_MODEL_ID=qwen-local",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=tmp_path / ".env.mini_codex4lc")

    assert settings.model == "qwen-local"
    assert settings.leetcode_cookie.startswith("csrftoken=demo")


def test_load_settings_uses_stronger_defaults_when_unset(monkeypatch) -> None:
    _clear_env(monkeypatch)

    settings = load_settings(env_file=None)

    assert settings.mini_codex4lc_max_steps == 24
    assert settings.api_timeout_seconds == 240
    assert settings.max_output_tokens == 8192
