from __future__ import annotations

from ..models import Problem, RetrievedMemory, SolutionDraft
from ..protocols import parse_solver_response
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

        return parse_solver_response(response, solver_profile=solver_profile)
