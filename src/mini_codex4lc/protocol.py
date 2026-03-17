from __future__ import annotations

from typing import Any

from .constants import SCHEMA_VERSION
from .errors import ProtocolParseError
from .model import ActionDecision, PlanResult, PlanStep

_SUPPORTED_SCHEMA_VERSIONS = {"v1", "v2"}


def _coerce_schema_version(payload: dict[str, Any]) -> str:
    version = str(payload.get("schema_version", SCHEMA_VERSION)).strip() or SCHEMA_VERSION
    if version not in _SUPPORTED_SCHEMA_VERSIONS:
        raise ProtocolParseError(
            f"Unsupported schema_version: {version!r}, expected one of {sorted(_SUPPORTED_SCHEMA_VERSIONS)!r}"
        )
    return version


def parse_plan_response(payload: dict[str, Any]) -> PlanResult:
    if not isinstance(payload, dict):
        raise ProtocolParseError("Planner 返回结果必须是 JSON object")
    _ = _coerce_schema_version(payload)

    objective = str(payload.get("objective", "")).strip() or "求解题目并通过基础测试"
    done_definition = str(payload.get("done_definition", "")).strip() or "输出可执行代码并通过测试"

    raw_steps = payload.get("steps", [])
    if not isinstance(raw_steps, list):
        raise ProtocolParseError("Planner steps 字段必须是数组")

    steps: list[PlanStep] = []
    for idx, item in enumerate(raw_steps[:8], start=1):
        if not isinstance(item, dict):
            raise ProtocolParseError("Planner steps 的每一项必须是对象")
        goal = str(item.get("goal", "")).strip()
        if not goal:
            continue
        step_id = str(item.get("step_id", "")).strip() or f"step-{idx}"
        exit_condition = str(item.get("exit_condition", "")).strip() or "当前步骤目标已达成"
        steps.append(PlanStep(step_id=step_id, goal=goal, exit_condition=exit_condition))

    if not steps:
        steps = [
            PlanStep(
                step_id="step-1",
                goal="产出可执行题解代码并验证",
                exit_condition="run_solution_tests 通过全部样例",
            )
        ]

    return PlanResult(objective=objective, done_definition=done_definition, steps=steps)


def parse_action_response(payload: dict[str, Any]) -> ActionDecision:
    if not isinstance(payload, dict):
        raise ProtocolParseError("ReAct 返回结果必须是 JSON object")
    _ = _coerce_schema_version(payload)

    action_type = str(payload.get("action_type", "")).strip().lower()
    if action_type not in {"tool_call", "final_answer"}:
        raise ProtocolParseError(f"非法 action_type: {action_type!r}")

    thought = str(payload.get("thought", "")).strip()
    if not thought:
        thought = ""

    candidate_code = str(payload.get("candidate_code", ""))
    approach = str(payload.get("approach", "")).strip()
    time_complexity = str(payload.get("time_complexity", "")).strip()
    space_complexity = str(payload.get("space_complexity", "")).strip()

    if action_type == "tool_call":
        tool_name = str(payload.get("tool_name", "")).strip()
        if not tool_name:
            raise ProtocolParseError("tool_call 缺少 tool_name")
        tool_arguments = payload.get("tool_arguments", {})
        if not isinstance(tool_arguments, dict):
            raise ProtocolParseError("tool_call 的 tool_arguments 必须是对象")
        return ActionDecision(
            action_type="tool_call",
            thought=thought,
            tool_name=tool_name,
            tool_arguments=tool_arguments,
            candidate_code=candidate_code,
            approach=approach,
            time_complexity=time_complexity,
            space_complexity=space_complexity,
            final_code="",
        )

    final_code = str(payload.get("final_code", ""))
    if not final_code.strip():
        if candidate_code.strip():
            final_code = candidate_code
        else:
            raise ProtocolParseError("final_answer 缺少 final_code")

    return ActionDecision(
        action_type="final_answer",
        thought=thought,
        tool_name="",
        tool_arguments={},
        candidate_code=candidate_code,
        approach=approach,
        time_complexity=time_complexity,
        space_complexity=space_complexity,
        final_code=final_code,
    )
