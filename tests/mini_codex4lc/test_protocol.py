from __future__ import annotations

import pytest

from mini_codex4lc.errors import ProtocolParseError
from mini_codex4lc.protocol import parse_action_response, parse_plan_response


def test_parse_plan_response_with_valid_payload() -> None:
    result = parse_plan_response(
        {
            "schema_version": "v2",
            "objective": "求解 two-sum",
            "done_definition": "测试全部通过",
            "steps": [
                {
                    "step_id": "step-1",
                    "goal": "先写哈希解法",
                    "exit_condition": "代码可执行",
                }
            ],
        }
    )

    assert result.objective == "求解 two-sum"
    assert len(result.steps) == 1
    assert result.steps[0].step_id == "step-1"


def test_parse_action_response_tool_call() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "tool_call",
            "thought": "先运行测试",
            "tool_name": "run_solution_tests",
            "tool_arguments": {},
            "candidate_code": "def two_sum(nums, target):\n    return []\n",
        }
    )

    assert decision.action_type == "tool_call"
    assert decision.tool_name == "run_solution_tests"
    assert "two_sum" in decision.candidate_code


def test_parse_action_response_final_answer_fallback_to_candidate_code() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "final_answer",
            "thought": "完成",
            "candidate_code": "def two_sum(nums, target):\n    return []\n",
        }
    )

    assert decision.action_type == "final_answer"
    assert decision.final_code.strip().startswith("def two_sum")


def test_parse_action_response_decodes_escaped_final_code() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "final_answer",
            "thought": "完成",
            "final_code": "def two_sum(nums, target):\\n    return []\\n",
            "approach": "哈希",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        }
    )

    assert decision.action_type == "final_answer"
    assert "def two_sum" in decision.final_code
    assert "\n    return []\n" in decision.final_code
    assert "\\n" not in decision.final_code


def test_parse_action_response_decodes_escaped_candidate_code() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "tool_call",
            "thought": "先测",
            "tool_name": "run_solution_tests",
            "tool_arguments": {},
            "candidate_code": "def two_sum(nums, target):\\n    return []\\n",
        }
    )

    assert decision.action_type == "tool_call"
    assert "def two_sum" in decision.candidate_code
    assert "\n    return []\n" in decision.candidate_code
    assert "\\n" not in decision.candidate_code


def test_parse_action_response_raises_on_invalid_action_type() -> None:
    with pytest.raises(ProtocolParseError):
        parse_action_response(
            {
                "schema_version": "v2",
                "action_type": "unknown",
                "thought": "x",
            }
        )
