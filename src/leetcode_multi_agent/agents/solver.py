from __future__ import annotations

from ..models import Problem, RetrievedMemory, SolutionDraft
from ..prompts import SOLVER_SYSTEM_PROMPT, build_solver_user_prompt
from .base import BaseAgent


class SolverAgent(BaseAgent):
    def solve(
        self,
        problem: Problem,
        solver_profile: str = "baseline",
        retrieved_memories: list[RetrievedMemory] | None = None,
    ) -> SolutionDraft:
        response = self.backend.chat_json(
            system_prompt=SOLVER_SYSTEM_PROMPT,
            user_prompt=build_solver_user_prompt(problem, solver_profile, retrieved_memories),
            temperature=self.temperature,
            metadata={
                "agent": "solver",
                "operation": "solve",
                "solver_profile": solver_profile,
                "problem_slug": problem.slug,
            },
        )

        draft = SolutionDraft(
            approach=str(response.get("approach", "")),
            time_complexity=str(response.get("time_complexity", "unknown")),
            space_complexity=str(response.get("space_complexity", "unknown")),
            code=str(response.get("code", "")),
            solver_profile=solver_profile,
        )
        if not draft.code.strip():
            raise ValueError("SolverAgent 返回空代码")
        return draft
