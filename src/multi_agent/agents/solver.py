from __future__ import annotations

from ..model import Problem, RetrievedMemory, SolutionDraft
from ..protocols import parse_solver_response
from ..prompts import build_solver_user_prompt, load_prompt_with_schema as load_prompt
from .base import BaseAgent


class SolverAgent(BaseAgent):
    def solve(
        self,
        problem: Problem,
        solver_profile: str = "baseline",
        retrieved_memories: list[RetrievedMemory] | None = None,
    ) -> SolutionDraft:
        response = self.backend.chat_json(
            system_prompt=load_prompt("solver_system"),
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
