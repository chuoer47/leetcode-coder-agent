from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .review_result import ReviewResult
from .run_result import RunResult
from .score_agent_result import ScoreAgentResult
from .score_card import ScoreCard
from .solution_draft import SolutionDraft
from .test_round_result import TestRoundResult
from .vote_result import VoteResult


@dataclass
class CandidateResult:
    solver_id: str
    solver_profile: str
    draft: SolutionDraft
    solver_run: RunResult
    review: ReviewResult
    final_run: RunResult
    final_code: str
    scorecard: ScoreCard
    vote: VoteResult
    rule_scorecard: ScoreCard | None = None
    rule_vote: VoteResult | None = None
    score_agent_result: ScoreAgentResult | None = None
    test_rounds: list[TestRoundResult] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_perfect(self) -> bool:
        return self.final_run.all_passed

    def to_dict(self) -> dict[str, Any]:
        return {
            "solver_id": self.solver_id,
            "solver_profile": self.solver_profile,
            "draft": self.draft.to_dict(),
            "solver_run": self.solver_run.to_dict(),
            "review": self.review.to_dict(),
            "final_run": self.final_run.to_dict(),
            "final_code": self.final_code,
            "scorecard": self.scorecard.to_dict(),
            "vote": self.vote.to_dict(),
            "rule_scorecard": self.rule_scorecard.to_dict() if self.rule_scorecard else None,
            "rule_vote": self.rule_vote.to_dict() if self.rule_vote else None,
            "score_agent_result": self.score_agent_result.to_dict() if self.score_agent_result else None,
            "test_rounds": [item.to_dict() for item in self.test_rounds],
            "warnings": self.warnings,
        }
