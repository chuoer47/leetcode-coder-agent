from __future__ import annotations

from multi_agent.model import ReviewResult, RunResult, ScoreCard, TestCaseResult
from multi_agent.scoring.scorer import (
    build_rule_scorecard_and_vote,
    build_vote,
    choose_winner,
    complexity_to_score,
    fuse_scorecard,
    readability_score,
    stability_score,
)


def _make_run(passed: int, total: int, *, runtime_error: str = "") -> RunResult:
    results = [
        TestCaseResult(index=i, passed=(i < passed), input={}, expected=None, actual=None, error="")
        for i in range(total)
    ]
    return RunResult(
        results=results,
        runtime_error=runtime_error,
        runtime_error_type="" if not runtime_error else "RuntimeError",
        elapsed_ms=100.0,
    )


def _make_review(*, decision: str = "accept", risk_score: float = 10.0, issues: list[str] | None = None) -> ReviewResult:
    return ReviewResult(
        decision=decision,
        rationale="ok",
        issues=issues or [],
        improved_code=None,
        risk_level="low",
        risk_score=risk_score,
        risk_tags=[],
        next_action="stop",
    )


# --- complexity_to_score ---

def test_complexity_to_score_o1() -> None:
    assert complexity_to_score("O(1)") == 100.0


def test_complexity_to_score_on() -> None:
    assert complexity_to_score("O(n)") == 88.0


def test_complexity_to_score_onlogn() -> None:
    assert complexity_to_score("O(nlogn)") == 78.0


def test_complexity_to_score_on2() -> None:
    assert complexity_to_score("O(n^2)") == 60.0


def test_complexity_to_score_empty() -> None:
    assert complexity_to_score("") == 60.0
    assert complexity_to_score(None) == 60.0


def test_complexity_to_score_unknown() -> None:
    assert complexity_to_score("O(2^n)") == 65.0


# --- readability_score ---

def test_readability_score_short_clean_code() -> None:
    code = "def solve(nums):\n    return sorted(nums)\n"
    score = readability_score(code)
    assert 80 <= score <= 100


def test_readability_score_empty() -> None:
    assert readability_score("") == 10.0


def test_readability_score_long_lines() -> None:
    code = "x = " + "1" * 200 + "\n"
    score = readability_score(code)
    assert score < 90


# --- stability_score ---

def test_stability_score_all_passed() -> None:
    run = _make_run(3, 3)
    review = _make_review()
    score = stability_score(run, review)
    assert score >= 80


def test_stability_score_partial() -> None:
    run = _make_run(1, 3)
    review = _make_review()
    score = stability_score(run, review)
    assert score < 80


def test_stability_score_zero_tests() -> None:
    run = _make_run(0, 0)
    review = _make_review()
    assert stability_score(run, review) == 0.0


def test_stability_score_with_runtime_error() -> None:
    run = _make_run(3, 3, runtime_error="IndexError")
    review = _make_review()
    score = stability_score(run, review)
    assert score < 80


# --- build_vote ---

def test_build_vote_total_clamped() -> None:
    vote = build_vote(
        correctness=100, efficiency=100, reviewer_risk_score=100,
        concise=100, stability=100, pass_count=3, code_len=50,
    )
    assert vote.total_score == 100.0


def test_build_vote_weighted() -> None:
    vote = build_vote(
        correctness=100, efficiency=0, reviewer_risk_score=0,
        concise=0, stability=0, pass_count=0, code_len=0,
    )
    # 100*0.40 + 0*0.20 + 0*0.20 + 0*0.10 + 0*0.10 = 40
    assert vote.total_score == 40.0


# --- build_rule_scorecard_and_vote ---

def test_build_rule_scorecard_perfect() -> None:
    run = _make_run(3, 3)
    review = _make_review(risk_score=0)
    code = "def solve(nums):\n    return sorted(nums)\n"
    scorecard, vote = build_rule_scorecard_and_vote(code, "O(n)", "O(1)", run, review)

    assert scorecard.correctness == 100.0
    assert scorecard.total > 80
    assert vote.total_score > 0


def test_build_rule_scorecard_zero_pass() -> None:
    run = _make_run(0, 3)
    review = _make_review(risk_score=50)
    code = "def solve():\n    pass\n"
    scorecard, vote = build_rule_scorecard_and_vote(code, "O(n^2)", "O(n)", run, review)

    assert scorecard.correctness == 0.0
    assert scorecard.total < 50


# --- fuse_scorecard ---

def test_fuse_scorecard_no_agent() -> None:
    rule = ScoreCard(correctness=80, efficiency=70, robustness=60, readability=90, total=75, mistake_tags=[])
    result, source = fuse_scorecard(rule, None, alpha=0.6, confidence=0.0, confidence_threshold=0.65)
    assert source == "rule"
    assert result is rule


def test_fuse_scorecard_low_confidence() -> None:
    rule = ScoreCard(correctness=80, efficiency=70, robustness=60, readability=90, total=75, mistake_tags=[])
    agent = ScoreCard(correctness=90, efficiency=80, robustness=70, readability=95, total=85, mistake_tags=[])
    result, source = fuse_scorecard(rule, agent, alpha=0.6, confidence=0.5, confidence_threshold=0.65)
    assert source == "rule"
    assert result is rule


def test_fuse_scorecard_high_confidence_blends() -> None:
    rule = ScoreCard(correctness=80, efficiency=70, robustness=60, readability=90, total=75, mistake_tags=["tag1"])
    agent = ScoreCard(correctness=100, efficiency=100, robustness=100, readability=100, total=100, mistake_tags=[])
    result, source = fuse_scorecard(rule, agent, alpha=0.6, confidence=0.9, confidence_threshold=0.65)

    assert source == "mixed"
    # 0.6 * 80 + 0.4 * 100 = 88
    assert abs(result.correctness - 88.0) < 0.01
    # mistake_tags come from rule
    assert result.mistake_tags == ["tag1"]


# --- choose_winner ---

def test_choose_winner_highest_vote() -> None:
    from multi_agent.model import CandidateResult, VoteResult

    def _make_candidate(solver_id: str, vote_total: float, pass_count: int) -> CandidateResult:
        return CandidateResult(
            solver_id=solver_id,
            solver_profile="baseline",
            draft=None,
            solver_run=_make_run(pass_count, 3),
            review=_make_review(),
            final_run=_make_run(pass_count, 3),
            final_code="code",
            scorecard=ScoreCard(correctness=0, efficiency=0, robustness=0, readability=0, total=0, mistake_tags=[]),
            vote=VoteResult(
                correctness_score=0, complexity_score=0, reviewer_risk_score=0,
                concise_score=0, stability_score=0, total_score=vote_total,
                tie_break_pass_count=pass_count, tie_break_efficiency=0, tie_break_code_len=100,
            ),
        )

    c1 = _make_candidate("solver-a", vote_total=80.0, pass_count=3)
    c2 = _make_candidate("solver-b", vote_total=90.0, pass_count=3)
    c3 = _make_candidate("solver-c", vote_total=85.0, pass_count=2)

    winner = choose_winner([c1, c2, c3])
    assert winner.solver_id == "solver-b"
