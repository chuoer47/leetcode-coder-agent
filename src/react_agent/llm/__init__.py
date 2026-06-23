"""LLM 交互层：后端工厂与响应协议解析。"""
from .backend import build_backend  # noqa: F401
from .protocol import parse_action_response  # noqa: F401
