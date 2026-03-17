from __future__ import annotations


class MiniCodexError(RuntimeError):
    """mini_codex4lc 统一异常。"""


class ProtocolParseError(MiniCodexError):
    """LLM 协议解析失败。"""


class PromptError(MiniCodexError):
    """提示词配置或加载失败。"""
