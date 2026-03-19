from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .model import StateName


@dataclass(frozen=True)
class StateSpec:
    name: StateName
    goal: str
    exit_criteria: str
    allowed_tools: tuple[str, ...]
    default_next_state: StateName | None


ANALYZE: StateName = "analyze"
IMPLEMENT: StateName = "implement"
BASE_TEST: StateName = "base_test"
DUEL_GENERATE: StateName = "duel_generate"
DUEL_VALIDATE: StateName = "duel_validate"
FINALIZE: StateName = "finalize"

STATE_SEQUENCE: tuple[StateName, ...] = (
    ANALYZE,
    IMPLEMENT,
    BASE_TEST,
    DUEL_GENERATE,
    DUEL_VALIDATE,
    FINALIZE,
)

STATE_SPECS: dict[StateName, StateSpec] = {
    ANALYZE: StateSpec(
        name=ANALYZE,
        goal="提炼题意、边界和候选策略，准备实现。",
        exit_criteria="明确解法方向、关键边界和实现风险。",
        allowed_tools=("retrieve_memories",),
        default_next_state=IMPLEMENT,
    ),
    IMPLEMENT: StateSpec(
        name=IMPLEMENT,
        goal="产出 candidate_code 与 oracle_code，并完成复杂度说明。",
        exit_criteria="候选代码可执行，oracle 可用于对拍正确性参考。",
        allowed_tools=("template_list_directory", "template_search_text", "template_read_file"),
        default_next_state=BASE_TEST,
    ),
    BASE_TEST: StateSpec(
        name=BASE_TEST,
        goal="执行基础样例并判断是否进入修复或对拍。",
        exit_criteria="拿到基础测试结果并给出下一状态决策。",
        allowed_tools=("run_solution_tests",),
        default_next_state=IMPLEMENT,
    ),
    DUEL_GENERATE: StateSpec(
        name=DUEL_GENERATE,
        goal="生成可用于对拍的输入集合。",
        exit_criteria="拿到 duel cases 或明确降级路径。",
        allowed_tools=("generate_duel_dataset",),
        default_next_state=DUEL_VALIDATE,
    ),
    DUEL_VALIDATE: StateSpec(
        name=DUEL_VALIDATE,
        goal="执行 candidate 与 oracle 对拍，判断是否继续修复。",
        exit_criteria="拿到对拍摘要并给出下一状态决策。",
        allowed_tools=("run_duel",),
        default_next_state=FINALIZE,
    ),
    FINALIZE: StateSpec(
        name=FINALIZE,
        goal="收敛输出最终代码与复杂度结论。",
        exit_criteria="输出 final_answer。",
        allowed_tools=(),
        default_next_state=None,
    ),
}


def _base_test_passed(working_state: dict[str, Any]) -> bool:
    summary = working_state.get("base_run_summary", {})
    return bool(
        isinstance(summary, dict)
        and int(summary.get("failed_count", 1)) == 0
        and not str(summary.get("runtime_error_type", "")).strip()
    )


def _duel_passed(working_state: dict[str, Any]) -> bool:
    summary = working_state.get("duel_run_summary", {})
    return bool(
        isinstance(summary, dict)
        and int(summary.get("mismatch_total", 1)) == 0
        and not str(summary.get("runtime_error_type", "")).strip()
    )


def transition_options(state: StateName, working_state: dict[str, Any], enable_duel: bool) -> list[StateName]:
    if state == ANALYZE:
        return [IMPLEMENT]

    if state == IMPLEMENT:
        return [BASE_TEST]

    if state == BASE_TEST:
        if _base_test_passed(working_state):
            if enable_duel:
                return [DUEL_GENERATE, FINALIZE]
            return [FINALIZE]
        return [IMPLEMENT, FINALIZE]

    if state == DUEL_GENERATE:
        if not enable_duel:
            return [FINALIZE]
        return [DUEL_VALIDATE, FINALIZE]

    if state == DUEL_VALIDATE:
        if _duel_passed(working_state):
            return [FINALIZE]
        return [IMPLEMENT, FINALIZE]

    return []
