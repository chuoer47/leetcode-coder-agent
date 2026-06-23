from __future__ import annotations

import json
from typing import Any


def round2(value: float) -> float:
    return round(float(value), 2)


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, float(value)))


def summarize_value(value: Any, preview_chars: int = 180) -> str:
    """JSON 序列化值，返回 bytes 大小 + 截断预览。"""
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        text = repr(value)
    byte_size = len(text.encode("utf-8"))
    preview = text[:preview_chars]
    if len(text) > preview_chars:
        preview += "...(truncated)"
    return f"bytes={byte_size}; preview={preview}"
