"""multi_agent — 多 Agent LeetCode 解题管线。

公共接口：外部模块建议从本包导入常用符号。
注意：MultiAgentOrchestrator 需要延迟导入以避免循环依赖（它依赖 execution 模块）。
"""
from .config import load_settings  # noqa: F401
from .llm.backend import BaseLLMBackend, OpenAICompatibleBackend  # noqa: F401
from .model import Problem, RunResult, Settings, TestCase  # noqa: F401


def __getattr__(name: str):
    if name == "MultiAgentOrchestrator":
        from .orchestrator import MultiAgentOrchestrator
        return MultiAgentOrchestrator
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "BaseLLMBackend",
    "MultiAgentOrchestrator",
    "OpenAICompatibleBackend",
    "Problem",
    "RunResult",
    "Settings",
    "TestCase",
    "load_settings",
]
__version__ = "0.1.0"
