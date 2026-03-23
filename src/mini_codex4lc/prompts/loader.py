from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from ..constants import DEFAULT_PROMPT_PROFILE
from ..errors import PromptError

_BASE_DIR = Path(__file__).resolve().parent
_DEFAULT_CONFIG_PATH = _BASE_DIR / "config.json"


def _resolve_config_path(config_path: str | None = None) -> Path:
    if config_path:
        return Path(config_path).expanduser().resolve()
    env_path = os.getenv("LMA_MINI_CODEX4LC_PROMPT_CONFIG_PATH", "").strip()
    if env_path:
        return Path(env_path).expanduser().resolve()
    return _DEFAULT_CONFIG_PATH


@lru_cache(maxsize=16)
def _load_profile_map(config_path_str: str, profile_name: str) -> tuple[Path, dict[str, str]]:
    config_path = Path(config_path_str)
    if not config_path.exists():
        raise PromptError(f"提示词配置文件不存在: {config_path}")

    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise PromptError(f"提示词配置解析失败: {exc}") from exc

    if not isinstance(config, dict):
        raise PromptError("提示词配置必须是 JSON 对象")

    profiles = config.get("profiles")
    if not isinstance(profiles, dict):
        raise PromptError("提示词配置缺少 profiles 对象")

    selected = (
        profile_name
        or str(os.getenv("LMA_MINI_CODEX4LC_PROMPT_PROFILE", "")).strip()
        or str(config.get("default_profile", DEFAULT_PROMPT_PROFILE)).strip()
        or DEFAULT_PROMPT_PROFILE
    )
    profile_map = profiles.get(selected)
    if not isinstance(profile_map, dict):
        raise PromptError(f"提示词配置中不存在 profile: {selected}")

    normalized: dict[str, str] = {}
    for key, value in profile_map.items():
        normalized[str(key)] = str(value)
    return config_path, normalized


def load_prompt(prompt_key: str, profile: str | None = None, config_path: str | None = None) -> str:
    resolved = _resolve_config_path(config_path)
    _, profile_map = _load_profile_map(str(resolved), profile or "")

    rel_path = profile_map.get(prompt_key)
    if not rel_path:
        raise PromptError(f"当前 profile 未配置提示词键: {prompt_key}")

    candidate = Path(rel_path)
    prompt_path = candidate if candidate.is_absolute() else (resolved.parent / candidate)
    prompt_path = prompt_path.resolve()
    if not prompt_path.exists():
        raise PromptError(f"提示词文件不存在: {prompt_path}")

    text = prompt_path.read_text(encoding="utf-8").strip()
    if not text:
        raise PromptError(f"提示词文件为空: {prompt_path}")
    return text


def load_prompt_optional(
    prompt_key: str,
    profile: str | None = None,
    config_path: str | None = None,
) -> str:
    resolved = _resolve_config_path(config_path)
    _, profile_map = _load_profile_map(str(resolved), profile or "")
    if prompt_key not in profile_map:
        return ""
    return load_prompt(prompt_key=prompt_key, profile=profile, config_path=config_path)


def load_prompt_profile_map(profile: str | None = None, config_path: str | None = None) -> dict[str, str]:
    resolved = _resolve_config_path(config_path)
    _, profile_map = _load_profile_map(str(resolved), profile or "")
    return dict(profile_map)


def reload_prompts() -> None:
    _load_profile_map.cache_clear()
