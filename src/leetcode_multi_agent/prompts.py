from __future__ import annotations

import json

from .models import Problem, ReviewResult, RunResult, SolutionDraft


SOLVER_SYSTEM_PROMPT = """
You are SolverAgent for LeetCode practice.
Return strict JSON with keys:
- approach
- time_complexity
- space_complexity
- code

Rules:
- Output valid Python code only in `code` field.
- Must define exactly one top-level function named as required.
- Do not use class Solution.
- Keep code concise and correct.
""".strip()

REVIEWER_SYSTEM_PROMPT = """
You are ReviewerAgent for algorithm code quality.
Return strict JSON with keys:
- decision: accept or revise
- rationale
- issues: array of strings
- improved_code: string or null

Rules:
- If tests fail, provide improved_code.
- If tests pass, improved_code can be null.
- Keep improvements practical and minimal.
""".strip()

NOTE_SYSTEM_PROMPT = """
You are NoteWriterAgent.
Return strict JSON with keys:
- template_card
- reflection
- mistake_patterns
- trigger_signals
""".strip()


def build_solver_user_prompt(problem: Problem) -> str:
    return json.dumps(problem.to_prompt_payload(), ensure_ascii=False, indent=2)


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
