"""从 Pydantic 模型生成 JSON Schema 文本，用于注入 LLM 提示词。"""
from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel


def generate_schema_text(model_cls: type[BaseModel], *, exclude_fields: set[str] | None = None) -> str:
    """从 Pydantic 模型生成中文字段描述文本。

    输出格式：
    ```json
    {
      "field_name": "类型 — 描述",
      ...
    }
    ```

    Args:
        model_cls: Pydantic BaseModel 子类
        exclude_fields: 需要排除的字段名集合（如 schema_version 等自动填充字段）
    """
    schema = model_cls.model_json_schema()
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    exclude = exclude_fields or set()

    lines: list[str] = []
    for field_name, field_info in properties.items():
        if field_name in exclude:
            continue
        type_str = _schema_type_to_str(field_info)
        desc = field_info.get("description", "")
        required_mark = " (必填)" if field_name in required else ""
        if desc:
            lines.append(f'  "{field_name}": "{type_str} — {desc}{required_mark}"')
        else:
            lines.append(f'  "{field_name}": "{type_str}{required_mark}"')

    return "{\n" + ",\n".join(lines) + "\n}"


def generate_schema_json(model_cls: type[BaseModel], *, exclude_fields: set[str] | None = None) -> dict[str, Any]:
    """从 Pydantic 模型生成简化的 JSON Schema（供 LLM 理解）。

    返回一个精简的 dict，只保留字段名、类型、描述。
    """
    schema = model_cls.model_json_schema()
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    exclude = exclude_fields or set()

    result: dict[str, Any] = {}
    for field_name, field_info in properties.items():
        if field_name in exclude:
            continue
        entry: dict[str, Any] = {"type": _schema_type_to_str(field_info)}
        desc = field_info.get("description", "")
        if desc:
            entry["description"] = desc
        if field_name in required:
            entry["required"] = True
        result[field_name] = entry

    return result


def _schema_type_to_str(field_info: dict[str, Any]) -> str:
    """将 JSON Schema 类型描述转为简洁的中文类型字符串。"""
    if "anyOf" in field_info:
        types = []
        for item in field_info["anyOf"]:
            t = item.get("type", "")
            if t == "null":
                continue
            types.append(t)
        if len(types) == 1:
            return types[0]
        return "|".join(types)

    t = field_info.get("type", "any")
    if t == "array":
        items = field_info.get("items", {})
        item_type = items.get("type", "any")
        return f"list[{item_type}]"
    if t == "object":
        return "dict"
    return t
