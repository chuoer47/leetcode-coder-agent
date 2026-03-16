from __future__ import annotations


class ProtocolError(ValueError):
    """协议解析错误基类。"""


class ProtocolValidationError(ProtocolError):
    """字段缺失、类型错误、结构不匹配。"""


class ProtocolVersionError(ProtocolError):
    """schema_version 不支持。"""


class ProtocolSemanticError(ProtocolError):
    """字段取值非法、业务语义冲突。"""
