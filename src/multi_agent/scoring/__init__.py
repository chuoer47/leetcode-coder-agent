"""评分系统：规则评分、LLM 评分、融合与胜者选择。"""
from .scorer import (  # noqa: F401
    build_rule_scorecard_and_vote,
    choose_winner,
    fuse_scorecard,
    scorecard_to_vote,
)
