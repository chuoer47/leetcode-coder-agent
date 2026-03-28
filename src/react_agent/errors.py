from __future__ import annotations


class ReactAgentError(RuntimeError):
    """react_agent 统一异常。"""


class ProtocolParseError(ReactAgentError):
    """LLM 协议解析失败。"""


class PromptError(ReactAgentError):
    """提示词配置或加载失败。"""
