from __future__ import annotations

import json
from typing import Any

from .models import Problem, RetrievedMemory, ReviewResult, RunResult, SolutionDraft, TestGenerationRequest
from .protocols import with_schema_version


SOLVER_SYSTEM_PROMPT = """
你是 LeetCode 刷题系统中的 SolverAgent。
请严格返回 JSON，字段必须包含：
- schema_version（固定为 v1）
- approach
- time_complexity
- space_complexity
- code

约束：
- code 字段仅包含可执行 Python 代码。
- 必须定义题目要求的同名顶层函数。
- 不要输出 class Solution。
- 先保证正确性，再兼顾复杂度与可读性。
""".strip()

REVIEWER_SYSTEM_PROMPT = """
你是 ReviewerAgent，负责代码审查与风险评估。
请严格返回 JSON，字段必须包含：
- schema_version（固定为 v1）
- decision: accept 或 revise
- rationale
- issues: 字符串数组
- improved_code: 字符串或 null
- risk_level: low / medium / high
- risk_score: 0-100，分数越高风险越高
- risk_tags: 字符串数组
- next_action: stop 或 retest
""".strip()

REVIEWER_TEST_REQUEST_PROMPT = """
你是 ReviewerAgent，现在要给 TestAgent 下达测试生成任务。
请严格返回 JSON，字段必须包含：
- schema_version（固定为 v1）
- should_generate: bool
- reason: string
- priority: low/medium/high
- focus_categories: string[]，候选值 edge/large/random/adversarial
- max_cases: int
- seed: int
- max_generation_seconds: number
""".strip()

REVIEWER_REASSESS_PROMPT = """
你是 ReviewerAgent，基于扩展测试结果复审候选代码。
请严格返回 JSON，字段必须包含：
- schema_version（固定为 v1）
- decision: accept 或 revise
- rationale
- issues: string[]
- improved_code: string 或 null
- risk_level: low/medium/high
- risk_score: 0-100
- risk_tags: string[]
- next_action: stop 或 retest
""".strip()

TEST_AGENT_SYSTEM_PROMPT = """
你是 TestAgent，负责自动生成测试数据与脚本。
请严格返回 JSON，字段必须包含：
- schema_version（固定为 v1）
- test_plan: object
- generator_script: string

要求：
- 生成的 Python 脚本应当打印 JSON 数组，每个元素格式为 {input, expected, unordered?}。
- 结果需覆盖大数据、边界、随机、对抗样例中的至少两类。
""".strip()

SCORE_AGENT_SYSTEM_PROMPT = """
你是 ScoreAgent，负责上下文感知评分。
请严格返回 JSON，字段必须包含：
- schema_version（固定为 v1）
- confidence: 0-1
- rationale: object
- scores: object，包含 correctness/efficiency/robustness/readability/total (0-100)

评分时必须结合：
- 题目约束规模
- 复杂度声明
- 基础与扩展测试结果
- 性能数据
- 审查风险
""".strip()

NOTE_SYSTEM_PROMPT = """
你是 NoteWriterAgent，负责沉淀模板与复盘。
请严格返回 JSON，字段必须包含：
- schema_version（固定为 v1）
- template_card
- reflection
- mistake_patterns
- trigger_signals
""".strip()


def build_solver_user_prompt(
    problem: Problem,
    solver_profile: str,
    retrieved_memories: list[RetrievedMemory] | None = None,
) -> str:
    payload = with_schema_version(
        {
        "solver_profile": solver_profile,
        "problem": problem.to_prompt_payload(),
        "retrieved_memories": [item.to_prompt_payload() for item in (retrieved_memories or [])],
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_reviewer_user_prompt(problem: Problem, draft: SolutionDraft, run_result: RunResult) -> str:
    payload = with_schema_version(
        {
        "problem": problem.to_prompt_payload(),
        "draft": draft.to_dict(),
        "run_result": run_result.to_dict(),
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_reviewer_test_request_prompt(
    problem: Problem,
    draft: SolutionDraft,
    review: ReviewResult,
    base_run: RunResult,
    round_index: int,
    default_request: TestGenerationRequest,
) -> str:
    payload = with_schema_version(
        {
        "problem": problem.to_prompt_payload(),
        "draft": draft.to_dict(),
        "review": review.to_dict(),
        "base_run": base_run.to_dict(),
        "round_index": round_index,
        "default_request": default_request.to_dict(),
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_reviewer_reassess_prompt(
    problem: Problem,
    draft: SolutionDraft,
    review_before: ReviewResult,
    base_run: RunResult,
    ext_run: RunResult,
    request: TestGenerationRequest,
) -> str:
    payload = with_schema_version(
        {
        "problem": problem.to_prompt_payload(),
        "draft": draft.to_dict(),
        "review_before": review_before.to_dict(),
        "base_run": base_run.to_dict(),
        "ext_run": ext_run.to_dict(),
        "test_request": request.to_dict(),
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_test_agent_user_prompt(
    problem: Problem,
    draft: SolutionDraft,
    request: TestGenerationRequest,
    review: ReviewResult,
) -> str:
    payload = with_schema_version(
        {
        "problem": problem.to_prompt_payload(),
        "draft": draft.to_dict(),
        "test_request": request.to_dict(),
        "review": review.to_dict(),
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_score_agent_user_prompt(payload: dict[str, Any]) -> str:
    return json.dumps(with_schema_version(payload), ensure_ascii=False, indent=2)


def build_note_user_prompt(
    problem: Problem,
    final_code: str,
    review: ReviewResult,
    final_run: RunResult,
) -> str:
    payload = with_schema_version(
        {
        "problem": problem.to_prompt_payload(),
        "final_code": final_code,
        "review": review.to_dict(),
        "final_run": final_run.to_dict(),
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)
