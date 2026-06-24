from __future__ import annotations

import json
from typing import Any

from ..aop import compact_reviewer_reassess_payload, with_payload_interceptors
from ..model import (
    NotePayload,
    Problem,
    RetrievedMemory,
    ReviewResult,
    RunResult,
    ScoreAgentResult,
    SolutionDraft,
    TestAgentGenerationPayload,
    TestGenerationRequest,
)
from ..model.schema import generate_schema_text
from ..protocols import with_schema_version
from .loader import PromptConfigError, load_prompt, load_prompt_bundle, reload_prompts

# 提示词 key → Pydantic 模型映射（用于自动注入 schema）
_SCHEMA_MODEL_MAP: dict[str, type] = {
    "solver_system": SolutionDraft,
    "reviewer_system": ReviewResult,
    "reviewer_test_request": TestGenerationRequest,
    "reviewer_reassess": ReviewResult,
    "test_agent_system": TestAgentGenerationPayload,
    "score_agent_system": ScoreAgentResult,
    "note_system": NotePayload,
}


def load_prompt_with_schema(key: str, *, profile: str | None = None) -> str:
    """加载提示词模板，自动注入 Pydantic schema 到 {schema} 占位符。"""
    template = load_prompt(key, profile=profile)
    model_cls = _SCHEMA_MODEL_MAP.get(key)
    if model_cls and "{schema}" in template:
        schema_text = generate_schema_text(model_cls, exclude_fields={"schema_version"})
        return template.replace("{schema}", schema_text)
    return template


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
        _build_reviewer_reassess_payload(
            problem=problem,
            draft=draft,
            review_before=review_before,
            base_run=base_run,
            ext_run=ext_run,
            request=request,
        )
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


@with_payload_interceptors(compact_reviewer_reassess_payload)
def _build_reviewer_reassess_payload(
    problem: Problem,
    draft: SolutionDraft,
    review_before: ReviewResult,
    base_run: RunResult,
    ext_run: RunResult,
    request: TestGenerationRequest,
) -> dict[str, Any]:
    return {
        "problem": problem.to_prompt_payload(),
        "draft": draft.to_dict(),
        "review_before": review_before.to_dict(),
        "base_run": base_run.to_dict(),
        "ext_run": ext_run.to_dict(),
        "test_request": request.to_dict(),
    }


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


__all__ = [
    "NOTE_SYSTEM_PROMPT",
    "PromptConfigError",
    "REVIEWER_REASSESS_PROMPT",
    "REVIEWER_SYSTEM_PROMPT",
    "REVIEWER_TEST_REQUEST_PROMPT",
    "SCORE_AGENT_SYSTEM_PROMPT",
    "SOLVER_SYSTEM_PROMPT",
    "TEST_AGENT_SYSTEM_PROMPT",
    "build_note_user_prompt",
    "build_reviewer_reassess_prompt",
    "build_reviewer_test_request_prompt",
    "build_reviewer_user_prompt",
    "build_score_agent_user_prompt",
    "build_solver_user_prompt",
    "build_test_agent_user_prompt",
    "load_prompt",
    "load_prompt_bundle",
    "reload_prompts",
]
