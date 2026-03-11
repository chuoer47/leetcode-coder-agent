from __future__ import annotations

import re
from typing import Iterable

from .models import CandidateResult, ReviewResult, RunResult, ScoreCard, VoteResult


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def complexity_to_score(expr: str) -> float:
    text = (expr or "").strip().lower().replace(" ", "")
    if not text:
        return 60.0

    if "o(1)" in text:
        return 100.0
    if "o(logn)" in text or "o(log" in text:
        return 95.0
    if "o(n)" in text and "nlogn" not in text and "n^" not in text:
        return 88.0
    if "o(nlogn)" in text:
        return 78.0
    if re.search(r"o\(n\^?2\)", text) or "o(n2)" in text:
        return 60.0
    if re.search(r"o\(n\^?3\)", text) or "o(n3)" in text:
        return 40.0
    return 65.0


def readability_score(code: str) -> float:
    lines = [line for line in code.splitlines() if line.strip()]
    if not lines:
        return 10.0

    score = 90.0
    line_count = len(lines)
    max_len = max(len(line) for line in lines)

    if line_count > 80:
        score -= 24
    elif line_count > 50:
        score -= 14
    elif line_count > 35:
        score -= 8

    if max_len > 140:
        score -= 18
    elif max_len > 110:
        score -= 10

    # 函数名和变量风格过于混乱时，略做扣分。
    snake_case_hits = len(re.findall(r"\b[a-z]+(_[a-z0-9]+)+\b", code))
    camel_hits = len(re.findall(r"\b[a-z]+[A-Z][A-Za-z0-9]*\b", code))
    if camel_hits > snake_case_hits * 2:
        score -= 6

    return _clamp(score)


def stability_score(run: RunResult, review: ReviewResult) -> float:
    if run.total == 0:
        return 0.0

    score = 100.0 * run.pass_ratio
    if run.runtime_error:
        score -= 40
    score -= min(run.failed_count * 8, 24)
    score -= min(len(review.issues) * 3, 12)
    if review.decision == "revise":
        score -= 6
    return _clamp(score)


def infer_mistake_tags(run: RunResult, review: ReviewResult, efficiency: float, readability: float) -> list[str]:
    tags: list[str] = []
    issue_text = " ".join(review.issues).lower()

    if run.failed_count > 0:
        tags.append("正确性不足")
    if "edge" in issue_text or "边界" in issue_text:
        tags.append("边界处理")
    if review.decision == "revise":
        tags.append("初稿不稳定")
    if efficiency < 70:
        tags.append("复杂度偏高")
    if readability < 70:
        tags.append("可读性不足")
    if not tags:
        tags.append("无明显缺陷")
    return tags


def build_vote(
    correctness: float,
    efficiency: float,
    reviewer_risk_score: float,
    concise: float,
    stability: float,
    pass_count: int,
    code_len: int,
) -> VoteResult:
    vote_total = _clamp(
        correctness * 0.40
        + efficiency * 0.20
        + reviewer_risk_score * 0.20
        + concise * 0.10
        + stability * 0.10
    )
    return VoteResult(
        correctness_score=correctness,
        complexity_score=efficiency,
        reviewer_risk_score=reviewer_risk_score,
        concise_score=concise,
        stability_score=stability,
        total_score=vote_total,
        tie_break_pass_count=pass_count,
        tie_break_efficiency=efficiency,
        tie_break_code_len=code_len,
    )


def build_rule_scorecard_and_vote(
    code: str,
    time_complexity: str,
    space_complexity: str,
    final_run: RunResult,
    review: ReviewResult,
) -> tuple[ScoreCard, VoteResult]:
    correctness = 100.0 * final_run.pass_ratio
    time_score = complexity_to_score(time_complexity)
    space_score = complexity_to_score(space_complexity)
    complexity = _clamp(time_score * 0.75 + space_score * 0.25)

    concise = readability_score(code)
    stable = stability_score(final_run, review)
    reviewer_risk = _clamp(100.0 - float(review.risk_score))

    robustness = _clamp((reviewer_risk + stable) / 2)
    score_total = _clamp(correctness * 0.35 + complexity * 0.25 + robustness * 0.25 + concise * 0.15)

    scorecard = ScoreCard(
        correctness=correctness,
        efficiency=complexity,
        robustness=robustness,
        readability=concise,
        total=score_total,
        mistake_tags=infer_mistake_tags(final_run, review, complexity, concise),
    )
    vote = build_vote(
        correctness=correctness,
        efficiency=complexity,
        reviewer_risk_score=reviewer_risk,
        concise=concise,
        stability=stable,
        pass_count=final_run.passed_count,
        code_len=len(code),
    )
    return scorecard, vote


def fuse_scorecard(
    rule_score: ScoreCard,
    agent_score: ScoreCard | None,
    alpha: float,
    confidence: float,
    confidence_threshold: float,
) -> tuple[ScoreCard, str]:
    if agent_score is None:
        return rule_score, "rule"
    if confidence < confidence_threshold:
        return rule_score, "rule"

    a = _clamp(alpha, 0.0, 1.0)
    final = ScoreCard(
        correctness=rule_score.correctness * a + agent_score.correctness * (1 - a),
        efficiency=rule_score.efficiency * a + agent_score.efficiency * (1 - a),
        robustness=rule_score.robustness * a + agent_score.robustness * (1 - a),
        readability=rule_score.readability * a + agent_score.readability * (1 - a),
        total=rule_score.total * a + agent_score.total * (1 - a),
        mistake_tags=rule_score.mistake_tags,
    )
    return final, "mixed"


def scorecard_to_vote(scorecard: ScoreCard, review: ReviewResult, final_run: RunResult, code: str) -> VoteResult:
    reviewer_risk = _clamp(100.0 - float(review.risk_score))
    stable = _clamp((scorecard.robustness + 100 * final_run.pass_ratio) / 2)
    return build_vote(
        correctness=scorecard.correctness,
        efficiency=scorecard.efficiency,
        reviewer_risk_score=reviewer_risk,
        concise=scorecard.readability,
        stability=stable,
        pass_count=final_run.passed_count,
        code_len=len(code),
    )


def choose_winner(candidates: Iterable[CandidateResult]) -> CandidateResult:
    ordered = sorted(
        candidates,
        key=lambda item: (
            -item.vote.total_score,
            -item.final_run.passed_count,
            -item.vote.tie_break_efficiency,
            item.vote.tie_break_code_len,
            item.solver_id,
        ),
    )
    return ordered[0]
