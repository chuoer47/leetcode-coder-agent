from __future__ import annotations

import json

import pytest

from tool_executor.loader import load_registry_from_config


def test_loader_loads_registry_from_v2_config(tmp_path) -> None:
    config = {
        "schema_version": "v2",
        "tools": [
            {
                "name": "json_parse",
                "source": "builtin",
                "handler": "json:loads",
                "readonly": True,
            }
        ],
    }
    path = tmp_path / "tools.json"
    path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    registry = load_registry_from_config(path)
    assert registry.has("json_parse")
    assert registry.has("builtin:json_parse")


def test_loader_rejects_schema_mismatch(tmp_path) -> None:
    path = tmp_path / "tools.json"
    path.write_text(json.dumps({"schema_version": "v1", "tools": []}), encoding="utf-8")

    with pytest.raises(ValueError):
        load_registry_from_config(path)


def test_loader_default_config_contains_expected_tools() -> None:
    registry = load_registry_from_config()
    assert registry.has("load_problem")
    assert registry.has("run_solution_tests")
    assert registry.has("generate_duel_cases")
    assert registry.has("generate_duel_dataset")
    assert registry.has("run_duel")
    assert registry.has("workspace_write_solution")
    assert registry.has("workspace_apply_unified_diff")
    assert registry.has("workspace_run_solution_tests")
    assert registry.has("workspace_leetcode_run")
    assert registry.has("workspace_leetcode_submit")
    assert registry.has("template_retrieve")
    assert registry.has("serp_search")
    assert registry.has("shell_search_text")
    assert registry.has("submit_solution")
