from __future__ import annotations

import json
from pathlib import Path

import pytest

from leetcode_multi_agent.model import Problem, TestCase as Case
from mini_codex4lc.errors import MiniCodexError
from mini_codex4lc.runtime_helpers import compact_online_submission, normalize_tool_arguments, on_tool_success
from mini_codex4lc.runtime_io import read_workspace_solution
from mini_codex4lc.tool_catalog import (
    build_allowed_tool_catalog,
    canonical_tool_name,
    load_tool_allowlist,
    select_allowed_tool_names,
)


class _DummySettings:
    timeout_seconds = 12.0
    leetcode_submit_timeout_seconds = 45.0
    generated_test_seed = 7
    generated_test_timeout_seconds = 9.0


class _DummyPolicy:
    observation_preview_chars = 500
    duel_max_cases = 32
    duel_top_k = 2
    memory_top_k = 3


def _problem() -> Problem:
    return Problem(
        slug="two-sum",
        title="两数之和",
        description="给定整数数组和目标值，返回两个下标。",
        function_name="two_sum",
        signature="def two_sum(nums, target):",
        constraints=["2 <= n <= 1e4"],
        tests=[Case(input={"nums": [2, 7, 11, 15], "target": 9}, expected=[0, 1], unordered=True)],
    )


def test_tool_catalog_canonical_and_deduplicate() -> None:
    assert canonical_tool_name("builtin:run_solution_tests") == "workspace_run_solution_tests"
    catalog = build_allowed_tool_catalog(
        available_tools=[
            {"name": "run_solution_tests", "description": "legacy", "readonly": False},
            {"name": "workspace_run_solution_tests", "description": "exact", "readonly": False},
        ],
        allowed_tools={"workspace_run_solution_tests"},
    )
    assert len(catalog) == 1
    assert catalog[0]["name"] == "workspace_run_solution_tests"
    assert catalog[0]["description"] == "exact"


def test_tool_allowlist_load_and_select(tmp_path: Path) -> None:
    allowlist_path = tmp_path / "allowlist.json"
    allowlist_path.write_text(
        json.dumps(
            {
                "default_profile": "default",
                "profiles": {
                    "default": {
                        "allowed_tools": [
                            "workspace_write_solution",
                            "workspace_write_oracle",
                            "workspace_run_duel",
                            "retrieve_memories",
                        ]
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    base = load_tool_allowlist(profile="default", config_path=str(allowlist_path))
    selected = select_allowed_tool_names(base_allowed_tools=base, enable_duel=False, enable_memory_retrieval=False)
    assert "workspace_write_solution" in selected
    assert "workspace_write_oracle" not in selected
    assert "workspace_run_duel" not in selected
    assert "retrieve_memories" not in selected


def test_normalize_template_retrieve_query_fallback() -> None:
    payload = normalize_tool_arguments(
        tool_name="template_retrieve",
        arguments={},
        problem=_problem(),
        working_state={"approach": "哈希表"},
        settings=_DummySettings(),
        policy=_DummyPolicy(),
        canonicalize=canonical_tool_name,
    )
    assert str(payload.get("query", "")).strip()


def test_normalize_workspace_write_solution_accepts_code_alias() -> None:
    payload = normalize_tool_arguments(
        tool_name="workspace_write_solution",
        arguments={"code": "def two_sum(nums, target):\n    return []\n"},
        problem=_problem(),
        working_state={},
        settings=_DummySettings(),
        policy=_DummyPolicy(),
        canonicalize=canonical_tool_name,
    )
    assert payload["content"].startswith("def two_sum")
    assert payload["timeout_seconds"] == _DummySettings.timeout_seconds


def test_normalize_unknown_tool_raises() -> None:
    with pytest.raises(MiniCodexError):
        normalize_tool_arguments(
            tool_name="unknown_tool",
            arguments={},
            problem=_problem(),
            working_state={},
            settings=_DummySettings(),
            policy=_DummyPolicy(),
            canonicalize=canonical_tool_name,
        )


def test_on_tool_success_updates_online_summary() -> None:
    working_state: dict[str, object] = {}
    on_tool_success(
        tool_name="workspace_leetcode_submit",
        output={
            "slug": "two-sum",
            "submission_id": "1001",
            "finished": True,
            "accepted": False,
            "state": "SUCCESS",
            "status_msg": "Time Limit Exceeded",
            "compare_result": "1111100000",
            "diagnostics": {"total_correct": 8, "total_testcases": 10, "last_testcase": "999999941"},
            "artifact_path": "outputs/mock/online_submission_agent.json",
        },
        working_state=working_state,
        canonicalize=canonical_tool_name,
    )
    summary = working_state.get("online_submission_summary")
    assert isinstance(summary, dict)
    assert summary.get("submission_id") == "1001"
    assert summary.get("accepted") is False
    assert "compare_result" not in summary
    assert summary.get("hint") == "已通过 8/10 个在线用例。在线超时，优先切换算法或复杂度级别，不要只做常数优化。"
    diagnostics = summary.get("diagnostics")
    assert isinstance(diagnostics, dict)
    assert diagnostics.get("correct_ratio") == 0.8
    assert working_state.get("online_submission_path") == "outputs/mock/online_submission_agent.json"


def test_compact_online_submission_omits_compare_result_noise() -> None:
    summary = compact_online_submission(
        {
            "slug": "two-sum",
            "submission_id": "2002",
            "finished": True,
            "accepted": False,
            "state": "SUCCESS",
            "status_msg": "Wrong Answer",
            "compare_result": "111111111111111111111111111111111111111111111111",
            "diagnostics": {
                "total_correct": 9,
                "total_testcases": 10,
                "last_testcase": "[1,2,3]",
                "expected_output": "7",
                "code_output": "8",
            },
        }
    )
    assert "compare_result" not in summary
    assert summary["diagnostics"]["correct_ratio"] == 0.9
    assert summary["hint"] == "已通过 9/10 个在线用例。在线答案错误，优先检查边界、特判和状态定义。"


def test_read_workspace_solution_warning_callback(tmp_path: Path) -> None:
    output_dir = tmp_path / "run"
    target = output_dir / "workspace" / "solution.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"\xff\xfe\xfd")

    captured: list[tuple[str, dict[str, object]]] = []
    content = read_workspace_solution(
        output_dir=output_dir,
        on_warning=lambda event, fields: captured.append((event, fields)),
    )
    assert content == ""
    assert captured
    assert captured[0][0] == "workspace.read_solution.warn"
