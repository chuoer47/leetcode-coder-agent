from __future__ import annotations

import pytest

from mini_codex4lc.errors import ProtocolParseError
from mini_codex4lc.protocol import parse_action_response


def test_parse_action_response_tool_call() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "tool_call",
            "thought": "先执行基础测试",
            "tool_name": "run_solution_tests",
            "tool_arguments": {},
            "candidate_code": "def two_sum(nums, target):\n    return []\n",
        }
    )

    assert decision.action_type == "tool_call"
    assert decision.tool_name == "run_solution_tests"
    assert "two_sum" in decision.candidate_code


def test_parse_action_response_state_done() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "state_done",
            "thought": "当前状态完成",
            "state_summary": "基础测试通过",
            "next_state": "duel_generate",
            "candidate_code": "def two_sum(nums, target):\n    return []\n",
            "oracle_code": "def two_sum(nums, target):\n    return []\n",
        }
    )
    assert decision.action_type == "state_done"
    assert decision.state_summary == "基础测试通过"
    assert decision.next_state == "duel_generate"
    assert "two_sum" in decision.oracle_code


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


def test_parse_action_response_decodes_escaped_oracle_code() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "state_done",
            "thought": "完成",
            "state_summary": "ok",
            "next_state": "finalize",
            "oracle_code": "def two_sum(nums, target):\\n    return []\\n",
        }
    )

    assert decision.action_type == "state_done"
    assert "def two_sum" in decision.oracle_code
    assert "\n    return []\n" in decision.oracle_code
    assert "\\n" not in decision.oracle_code


def test_parse_action_response_raises_on_invalid_action_type() -> None:
    with pytest.raises(ProtocolParseError):
        parse_action_response(
            {
                "schema_version": "v2",
                "action_type": "unknown",
                "thought": "x",
            }
        )


def test_parse_action_response_coerces_state_name_action_type() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "action_type": "implement",
            "thought": "完成实现",
            "state_summary": "进入基础测试",
            "next_state": "base_test",
            "candidate_code": "def two_sum(nums, target):\n    return []\n",
        }
    )
    assert decision.action_type == "state_done"
    assert decision.next_state == "base_test"


def test_parse_action_response_inferrs_tool_call_without_action_type() -> None:
    decision = parse_action_response(
        {
            "schema_version": "v2",
            "thought": "先测试",
            "tool_name": "run_solution_tests",
            "tool_arguments": {},
        }
    )
    assert decision.action_type == "tool_call"
    assert decision.tool_name == "run_solution_tests"
