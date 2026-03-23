from __future__ import annotations

import json
from pathlib import Path

import pytest

from mini_codex4lc.errors import PromptError
from mini_codex4lc.prompts import build_react_loop_system_prompt
from mini_codex4lc.prompts.loader import load_prompt, load_prompt_optional, reload_prompts


def test_load_prompt_from_custom_config(tmp_path: Path) -> None:
    templates = tmp_path / "templates"
    templates.mkdir(parents=True, exist_ok=True)
    (templates / "analyze.md").write_text("analyze prompt", encoding="utf-8")

    config = {
        "schema_version": "v2",
        "default_profile": "default",
        "profiles": {
            "default": {
                "react_loop_system": "templates/analyze.md",
            }
        },
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    reload_prompts()
    assert load_prompt("react_loop_system", config_path=str(config_path)) == "analyze prompt"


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
        load_prompt("react_loop_system", config_path=str(config_path))


def test_load_prompt_optional_returns_empty_when_key_absent(tmp_path: Path) -> None:
    config = {
        "schema_version": "v2",
        "default_profile": "default",
        "profiles": {"default": {}},
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    reload_prompts()
    assert load_prompt_optional("react_loop_system", config_path=str(config_path)) == ""


def test_build_react_loop_system_prompt_from_component_keys(tmp_path: Path) -> None:
    templates = tmp_path / "templates"
    templates.mkdir(parents=True, exist_ok=True)
    (templates / "core.md").write_text("core block", encoding="utf-8")
    (templates / "tooling.md").write_text("tooling block", encoding="utf-8")
    (templates / "contract.md").write_text("contract block", encoding="utf-8")

    config = {
        "schema_version": "v2",
        "default_profile": "default",
        "profiles": {
            "default": {
                "react_loop_system_core": "templates/core.md",
                "react_loop_tooling_rules": "templates/tooling.md",
                "react_loop_output_contract": "templates/contract.md",
            }
        },
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    reload_prompts()
    prompt = build_react_loop_system_prompt(
        available_tools=[
            {"name": "workspace_run_solution_tests", "readonly": False, "description": "run local tests"},
            {"name": "workspace_leetcode_submit", "readonly": False, "description": "submit to leetcode"},
        ],
        config_path=str(config_path),
    )
    assert "core block" in prompt
    assert "tooling block" in prompt
    assert "contract block" in prompt
    assert "Runtime Tool Catalog" in prompt
    assert "workspace_leetcode_submit" in prompt


def test_build_react_loop_system_prompt_legacy_profile_compatible(tmp_path: Path) -> None:
    templates = tmp_path / "templates"
    templates.mkdir(parents=True, exist_ok=True)
    (templates / "legacy.md").write_text("legacy prompt", encoding="utf-8")

    config = {
        "schema_version": "v2",
        "default_profile": "default",
        "profiles": {
            "default": {
                "react_loop_system": "templates/legacy.md",
            }
        },
    }
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    reload_prompts()
    prompt = build_react_loop_system_prompt(
        available_tools=[{"name": "workspace_run_solution_tests", "readonly": False, "description": ""}],
        config_path=str(config_path),
    )
    assert "legacy prompt" in prompt
    assert "Runtime Tool Catalog" in prompt
