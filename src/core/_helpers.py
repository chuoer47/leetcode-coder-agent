"""core 模块内部共享工具函数，不对外导出。"""
from __future__ import annotations

import json
import re
from typing import Any


def parse_metadata(raw_meta: Any) -> dict[str, Any]:
    """解析 LeetCode metaData 字段（可能是 dict / JSON str / None）。"""
    if raw_meta is None:
        return {}
    if isinstance(raw_meta, dict):
        return raw_meta
    if isinstance(raw_meta, str):
        text = raw_meta.strip()
        if not text:
            return {}
        try:
            value = json.loads(text)
            if isinstance(value, dict):
                return value
        except Exception as exc:
            raise ValueError(f"metaData 解析失败: {exc}") from exc
    return {}


def pick_python_snippet(code_snippets: list[dict[str, Any]]) -> str:
    """从 codeSnippets 中提取 python3（优先）或 python 代码片段。"""
    if not isinstance(code_snippets, list):
        return ""
    for item in code_snippets:
        if not isinstance(item, dict):
            continue
        if str(item.get("langSlug", "")).lower() == "python3":
            return str(item.get("code", ""))
    for item in code_snippets:
        if not isinstance(item, dict):
            continue
        if str(item.get("langSlug", "")).lower() == "python":
            return str(item.get("code", ""))
    return ""


def get_canonical_function_name(question: dict[str, Any]) -> str:
    """从题目数据中提取规范函数名。

    优先从 metaData.name 获取，回退到 codeSnippets 中的 def 语句。
    """
    meta = parse_metadata(question.get("metaData"))
    name = str(meta.get("name", "")).strip()
    if name:
        return name

    snippet = pick_python_snippet(question.get("codeSnippets"))
    if snippet:
        m = re.search(r"def\s+([A-Za-z_]\w*)\s*\(", snippet)
        if m:
            return m.group(1)
    return ""
