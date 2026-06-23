"""输出控制台组件。"""
from __future__ import annotations

import json
from typing import Any

import streamlit as st


def output_console(data: Any, *, label: str = "输出") -> None:
    """在可折叠区域展示 JSON 输出。"""
    with st.expander(f"🖥️ {label}", expanded=False):
        if isinstance(data, (dict, list)):
            st.json(data)
        elif isinstance(data, str):
            try:
                parsed = json.loads(data)
                st.json(parsed)
            except (json.JSONDecodeError, TypeError):
                st.code(data)
        else:
            st.code(str(data))


def live_log_placeholder() -> st.empty:
    """创建一个可实时更新的日志占位符。"""
    return st.empty()


def append_log(placeholder: st.empty, line: str, *, accumulated: list[str] | None = None) -> list[str]:
    """向日志占位符追加一行。"""
    if accumulated is None:
        accumulated = []
    accumulated.append(line)
    placeholder.code("\n".join(accumulated[-50:]))  # 保留最后 50 行
    return accumulated
