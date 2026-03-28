from __future__ import annotations


class ProtocolError(ValueError):
    """协议解析基类异常。"""


class ProtocolValidationError(ProtocolError):
    """字段缺失或类型不匹配。"""


class ProtocolVersionError(ProtocolError):
    """schema_version 不受支持。"""


class ProtocolSemanticError(ProtocolError):
    """字段值语义非法。"""
