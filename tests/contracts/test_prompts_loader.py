import json
from pathlib import Path

import pytest

from leetcode_multi_agent.prompts.loader import PromptConfigError, load_prompt, reload_prompts


def test_load_prompt_from_custom_profile(tmp_path: Path) -> None:
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir(parents=True, exist_ok=True)
    (templates_dir / "solver.md").write_text("solver prompt", encoding="utf-8")

    config = {
        "schema_version": "v1",
        "default_profile": "default",
        "profiles": {
            "default": {
                "solver_system": "templates/solver.md",
            }
        },
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

    reload_prompts()
    assert load_prompt("solver_system", config_path=str(config_path)) == "solver prompt"


def test_load_prompt_raises_on_missing_key(tmp_path: Path) -> None:
    config = {
        "schema_version": "v1",
        "default_profile": "default",
        "profiles": {"default": {}},
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    reload_prompts()
    with pytest.raises(PromptConfigError):
        load_prompt("solver_system", config_path=str(config_path))
