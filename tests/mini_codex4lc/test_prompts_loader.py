from __future__ import annotations

import json
from pathlib import Path

import pytest

from mini_codex4lc.errors import PromptError
from mini_codex4lc.prompts.loader import load_prompt, reload_prompts


def test_load_prompt_from_custom_config(tmp_path: Path) -> None:
    templates = tmp_path / "templates"
    templates.mkdir(parents=True, exist_ok=True)
    (templates / "state_react.md").write_text("state react prompt", encoding="utf-8")

    config = {
        "schema_version": "v2",
        "default_profile": "default",
        "profiles": {
            "default": {
                "state_react_system": "templates/state_react.md",
            }
        },
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    reload_prompts()
    assert load_prompt("state_react_system", config_path=str(config_path)) == "state react prompt"


def test_load_prompt_missing_key_raises(tmp_path: Path) -> None:
    config = {
        "schema_version": "v2",
        "default_profile": "default",
        "profiles": {"default": {}},
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    reload_prompts()
    with pytest.raises(PromptError):
        load_prompt("state_react_system", config_path=str(config_path))
