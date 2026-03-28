from __future__ import annotations

from typing import Any


def to_optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def to_optional_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"无法解析布尔值: {value}")


def to_optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)
