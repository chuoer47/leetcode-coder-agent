from __future__ import annotations

import json

from .models import Problem, RetrievedMemory, ReviewResult, RunResult, SolutionDraft


SOLVER_SYSTEM_PROMPT = """
你是 LeetCode 刷题系统中的 SolverAgent。
请严格返回 JSON，字段必须包含：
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
- decision: accept 或 revise
- rationale
- issues: 字符串数组
- improved_code: 字符串或 null
- risk_level: low / medium / high
- risk_score: 0-100，分数越高风险越高
- risk_tags: 字符串数组

规则：
- 若测试失败，优先输出 improved_code。
- 若测试通过，可保持 improved_code 为 null。
- 审查结论要可执行、可落地。
""".strip()

NOTE_SYSTEM_PROMPT = """
你是 NoteWriterAgent，负责沉淀模板与复盘。
请严格返回 JSON，字段必须包含：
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
    payload = {
        "solver_profile": solver_profile,
        "problem": problem.to_prompt_payload(),
        "retrieved_memories": [item.to_prompt_payload() for item in (retrieved_memories or [])],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_reviewer_user_prompt(problem: Problem, draft: SolutionDraft, run_result: RunResult) -> str:
    payload = {
        "problem": problem.to_prompt_payload(),
        "draft": draft.to_dict(),
        "run_result": run_result.to_dict(),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_note_user_prompt(
    problem: Problem,
    final_code: str,
    review: ReviewResult,
    final_run: RunResult,
) -> str:
    payload = {
        "problem": problem.to_prompt_payload(),
        "final_code": final_code,
        "review": review.to_dict(),
        "final_run": final_run.to_dict(),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
