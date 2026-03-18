from __future__ import annotations

from dataclasses import dataclass

from .model import StateName


@dataclass(frozen=True)
class StateSpec:
    name: StateName
    goal: str
    exit_criteria: str
    allowed_tools: tuple[str, ...]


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
        goal="提炼题意、边界和可行策略，形成候选实现方案。",
        exit_criteria="已明确候选算法方向，并具备可落地实现信息。",
        allowed_tools=("retrieve_memories",),
    ),
    IMPLEMENT: StateSpec(
        name=IMPLEMENT,
        goal="产出候选代码和可作为对拍参考的 oracle 代码。",
        exit_criteria="candidate_code 已可执行，且有基本复杂度说明。",
        allowed_tools=("run_solution_tests",),
    ),
    BASE_TEST: StateSpec(
        name=BASE_TEST,
        goal="在题目给定样例上验证 candidate_code。",
        exit_criteria="已获得 base run 结果并据此决定下一步。",
        allowed_tools=("run_solution_tests",),
    ),
    DUEL_GENERATE: StateSpec(
        name=DUEL_GENERATE,
        goal="生成对拍输入集合（默认开启）。",
        exit_criteria="已获得 duel cases（可来自工具或降级回退）。",
        allowed_tools=("generate_duel_cases",),
    ),
    DUEL_VALIDATE: StateSpec(
        name=DUEL_VALIDATE,
        goal="执行 candidate vs oracle 对拍并分析失败模式。",
        exit_criteria="已获得 duel 结果并明确是否需要修复。",
        allowed_tools=("run_duel",),
    ),
    FINALIZE: StateSpec(
        name=FINALIZE,
        goal="输出最终代码与复杂度结论。",
        exit_criteria="返回 final_answer。",
        allowed_tools=(),
    ),
}


def next_state_in_sequence(state: StateName) -> StateName:
    idx = STATE_SEQUENCE.index(state)
    if idx >= len(STATE_SEQUENCE) - 1:
        return FINALIZE
    return STATE_SEQUENCE[idx + 1]
