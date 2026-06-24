"""从 Pydantic 模型生成 JSON Schema 文本，用于注入 LLM 提示词。"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel


def generate_schema_text(model_cls: type[BaseModel], *, exclude_fields: set[str] | None = None) -> str:
    """从 Pydantic 模型生成中文字段描述文本（递归展开嵌套模型）。

    输出格式：
    ```json
    {
      "field_name": "类型 — 描述",
      "nested_field": {
        "sub_field": "类型 — 描述",
        ...
      }
    }
    ```

    Args:
        model_cls: Pydantic BaseModel 子类
        exclude_fields: 需要排除的字段名集合（如 schema_version 等自动填充字段）
    """
    schema = model_cls.model_json_schema()
    defs = schema.get("$defs", {})
    exclude = exclude_fields or set()
    result = _expand_properties(schema.get("properties", {}), schema.get("required", []), defs, exclude, depth=0)
    import json
    return json.dumps(result, ensure_ascii=False, indent=2)


def generate_schema_json(model_cls: type[BaseModel], *, exclude_fields: set[str] | None = None) -> dict[str, Any]:
    """从 Pydantic 模型生成简化的嵌套 JSON Schema（供 LLM 理解）。"""
    schema = model_cls.model_json_schema()
    defs = schema.get("$defs", {})
    exclude = exclude_fields or set()
    return _expand_properties(schema.get("properties", {}), schema.get("required", []), defs, exclude, depth=0)


def _expand_properties(
    properties: dict[str, Any],
    required: list[str],
    defs: dict[str, Any],
    exclude: set[str],
    depth: int,
) -> dict[str, Any]:
    """递归展开属性，将 $ref 解析为内联结构。"""
    required_set = set(required)
    result: dict[str, Any] = {}

    for field_name, field_info in properties.items():
        if field_name in exclude:
            continue

        expanded = _expand_field(field_info, defs, exclude, depth)
        desc = field_info.get("description", "")
        required_mark = " (必填)" if field_name in required_set else ""

        if isinstance(expanded, dict):
            # 嵌套对象：在第一行插入描述注释
            if desc or required_mark:
                comment = f"{desc}{required_mark}".strip()
                result[field_name] = {f"/* {comment} */": "", **expanded}
            else:
                result[field_name] = expanded
        else:
            # 标量类型
            if desc:
                result[field_name] = f"{expanded} — {desc}{required_mark}"
            else:
                result[field_name] = f"{expanded}{required_mark}"

    return result


def _expand_field(
    field_info: dict[str, Any],
    defs: dict[str, Any],
    exclude: set[str],
    depth: int,
) -> str | dict[str, Any]:
    """展开单个字段：解析 $ref、anyOf、array items 等。"""
    # $ref 引用 → 递归展开
    if "$ref" in field_info:
        ref_name = field_info["$ref"].split("/")[-1]
        ref_schema = defs.get(ref_name, {})
        if ref_schema.get("type") == "object" and "properties" in ref_schema:
            return _expand_properties(
                ref_schema["properties"],
                ref_schema.get("required", []),
                defs,
                exclude,
                depth + 1,
            )
        return ref_name.lower()

    # anyOf（通常是 Optional[X]）→ 取非 null 的那个
    if "anyOf" in field_info:
        for item in field_info["anyOf"]:
            if item.get("type") == "null":
                continue
            return _expand_field(item, defs, exclude, depth)
        return "any"

    t = field_info.get("type", "any")

    if t == "array":
        items = field_info.get("items", {})
        item_expanded = _expand_field(items, defs, exclude, depth)
        if isinstance(item_expanded, dict):
            return {"__array_of__": item_expanded}
        return f"list[{item_expanded}]"

    if t == "object":
        if "properties" in field_info:
            return _expand_properties(
                field_info["properties"],
                field_info.get("required", []),
                defs,
                exclude,
                depth + 1,
            )
        # 无 properties 的 object → 只显示类型
        additional = field_info.get("additionalProperties")
        if isinstance(additional, dict) and additional:
            val_type = _expand_field(additional, defs, exclude, depth)
            return f"dict[str, {val_type}]"
        return "dict"

    return t
