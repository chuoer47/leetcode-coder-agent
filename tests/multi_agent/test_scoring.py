from __future__ import annotations

import pytest

from multi_agent.model import ReviewResult, ScoreCard
from multi_agent.scoring.scorer import (
    build_rule_scorecard_and_vote,
    build_vote,
    choose_winner,
    complexity_to_score,
    fuse_scorecard,
    readability_score,
    stability_score,
)


# --- complexity_to_score ---

@pytest.mark.parametrize("expr,expected", [
    ("O(1)", 100.0),
    ("O(logn)", 95.0),
    ("O(n)", 88.0),
    ("O(nlogn)", 78.0),
    ("O(n^2)", 60.0),
    ("O(n2)", 60.0),
    ("O(n^3)", 40.0),
    ("O(2^n)", 65.0),
    ("", 60.0),
    (None, 60.0),
    ("UNKNOWN", 65.0),
])
def test_complexity_to_score(expr, expected) -> None:
    assert complexity_to_score(expr) == expected


# --- readability_score ---

@pytest.mark.parametrize("code,min_score,max_score", [
    ("def solve(nums):\n    return sorted(nums)\n", 80, 100),
    ("", 10, 10),
    ("x = " + "1" * 200 + "\n", 0, 90),
])
def test_readability_score(code, min_score, max_score) -> None:
    score = readability_score(code)
    assert min_score <= score <= max_score


# --- stability_score ---

def test_stability_score_all_passed(make_run_result) -> None:
    run = make_run_result(3, 3)
    review = ReviewResult(decision="accept", rationale="ok", issues=[], improved_code=None,
                          risk_level="low", risk_score=10.0, risk_tags=[], next_action="stop")
    assert stability_score(run, review) >= 80


def test_stability_score_partial(make_run_result) -> None:
    run = make_run_result(1, 3)
    review = ReviewResult(decision="accept", rationale="ok", issues=[], improved_code=None,
                          risk_level="low", risk_score=10.0, risk_tags=[], next_action="stop")
    assert stability_score(run, review) < 80


def test_stability_score_zero_tests(make_run_result) -> None:
    run = make_run_result(0, 0)
    review = ReviewResult(decision="accept", rationale="ok", issues=[], improved_code=None,
                          risk_level="low", risk_score=10.0, risk_tags=[], next_action="stop")
    assert stability_score(run, review) == 0.0


def test_stability_score_with_runtime_error(make_run_result) -> None:
    run = make_run_result(3, 3, runtime_error="IndexError")
    review = ReviewResult(decision="accept", rationale="ok", issues=[], improved_code=None,
                          risk_level="low", risk_score=10.0, risk_tags=[], next_action="stop")
    assert stability_score(run, review) < 80


# --- build_vote ---

@pytest.mark.parametrize("correctness,efficiency,risk,concise,stable,expected_approx", [
    (100, 100, 100, 100, 100, 100.0),
    (100, 0, 0, 0, 0, 40.0),
    (0, 0, 0, 0, 0, 0.0),
    (50, 50, 50, 50, 50, 50.0),
])
def test_build_vote_weighted(correctness, efficiency, risk, concise, stable, expected_approx) -> None:
    vote = build_vote(correctness, efficiency, risk, concise, stable, pass_count=0, code_len=0)
    assert abs(vote.total_score - expected_approx) < 0.1


# --- build_rule_scorecard_and_vote ---

def test_build_rule_scorecard_perfect(make_run_result) -> None:
    run = make_run_result(3, 3)
    review = ReviewResult(decision="accept", rationale="ok", issues=[], improved_code=None,
                          risk_level="low", risk_score=0.0, risk_tags=[], next_action="stop")
    code = "def solve(nums):\n    return sorted(nums)\n"
    scorecard, vote = build_rule_scorecard_and_vote(code, "O(n)", "O(1)", run, review)
    assert scorecard.correctness == 100.0
    assert scorecard.total > 80


def test_build_rule_scorecard_zero_pass(make_run_result) -> None:
    run = make_run_result(0, 3)
    review = ReviewResult(decision="revise", rationale="fail", issues=["bug"], improved_code=None,
                          risk_level="high", risk_score=50.0, risk_tags=[], next_action="stop")
    code = "def solve():\n    pass\n"
    scorecard, _ = build_rule_scorecard_and_vote(code, "O(n^2)", "O(n)", run, review)
    assert scorecard.correctness == 0.0
    assert scorecard.total < 50


# --- fuse_scorecard ---

@pytest.mark.parametrize("agent_score,confidence,threshold,expected_source", [
    (None, 0.0, 0.65, "rule"),
    (ScoreCard(correctness=90, efficiency=80, robustness=70, readability=95, total=85, mistake_tags=[]), 0.5, 0.65, "rule"),
    (ScoreCard(correctness=100, efficiency=100, robustness=100, readability=100, total=100, mistake_tags=[]), 0.9, 0.65, "mixed"),
])
def test_fuse_scorecard(agent_score, confidence, threshold, expected_source) -> None:
    rule = ScoreCard(correctness=80, efficiency=70, robustness=60, readability=90, total=75, mistake_tags=["tag1"])
    result, source = fuse_scorecard(rule, agent_score, alpha=0.6, confidence=confidence, confidence_threshold=threshold)
    assert source == expected_source
    if source == "mixed":
        assert abs(result.correctness - (0.6 * 80 + 0.4 * 100)) < 0.01
        assert result.mistake_tags == ["tag1"]


# --- choose_winner ---

def test_choose_winner_highest_vote(make_run_result) -> None:
    from multi_agent.model import CandidateResult, VoteResult

    def _candidate(sid, vote_total, pass_count):
        return CandidateResult(
            solver_id=sid, solver_profile="baseline", draft=None,
            solver_run=make_run_result(pass_count, 3),
            review=ReviewResult(decision="accept", rationale="ok", issues=[], improved_code=None,
                                risk_level="low", risk_score=10.0, risk_tags=[], next_action="stop"),
            final_run=make_run_result(pass_count, 3), final_code="code",
            scorecard=ScoreCard(correctness=0, efficiency=0, robustness=0, readability=0, total=0, mistake_tags=[]),
            vote=VoteResult(correctness_score=0, complexity_score=0, reviewer_risk_score=0,
                            concise_score=0, stability_score=0, total_score=vote_total,
                            tie_break_pass_count=pass_count, tie_break_efficiency=0, tie_break_code_len=100),
        )

    winner = choose_winner([_candidate("a", 80, 3), _candidate("b", 90, 3), _candidate("c", 85, 2)])
    assert winner.solver_id == "b"
