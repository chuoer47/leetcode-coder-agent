from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ProblemRunSummary:
    run_id: str
    slug: str
    title: str
    backend: str
    model: str
    solver_passed: bool
    final_passed: bool
    solver_pass_count: int
    final_pass_count: int
    total_tests: int
    output_dir: str
    winner_solver_id: str
    candidates_count: int
    winner_vote_total: float
