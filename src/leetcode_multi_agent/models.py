"""兼容层：历史模型导入入口。

新的模型定义位于 `leetcode_multi_agent.model`（一类一文件）。
"""

from .model import (
    CandidateResult,
    GeneratedTestBundle,
    NoteResult,
    Problem,
    RetrievedMemory,
    ReviewResult,
    RunResult,
    ScoreAgentContext,
    ScoreAgentResult,
    ScoreCard,
    SolutionDraft,
    TestCase,
    TestCaseResult,
    TestGenerationRequest,
    TestRoundResult,
    VoteResult,
)

__all__ = [
    "CandidateResult",
    "GeneratedTestBundle",
    "NoteResult",
    "Problem",
    "RetrievedMemory",
    "ReviewResult",
    "RunResult",
    "ScoreAgentContext",
    "ScoreAgentResult",
    "ScoreCard",
    "SolutionDraft",
    "TestCase",
    "TestCaseResult",
    "TestGenerationRequest",
    "TestRoundResult",
    "VoteResult",
]
