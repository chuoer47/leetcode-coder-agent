#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from openai import OpenAI

from leetcode_multi_agent.config import load_settings
from tool_executor.model import ToolRuntimeContext
from tool_executor.service import ToolExecutionService


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SerpAPI 工具调用探测脚本（Ollama + qwen3:1.7b）")
    parser.add_argument("--env-file", type=Path, default=Path(".env"), help="环境变量文件路径")
    parser.add_argument("--model", default="qwen3:1.7b", help="模型名，默认 qwen3:1.7b")
    parser.add_argument("--query", default="LeetCode 双指针模板", help="搜索关键词")
    parser.add_argument("--top-k", type=int, default=5, help="期望返回条数")
    parser.add_argument("--max-turns", type=int, default=3, help="最多对话轮数")
    parser.add_argument("--api-timeout", type=float, default=60.0, help="模型接口超时秒数")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/serpapi_probe"), help="输出目录")
    return parser.parse_args()


def _build_client(settings, timeout: float) -> OpenAI:
    kwargs: dict[str, Any] = {
        "api_key": settings.api_key,
        "timeout": timeout,
        "max_retries": 0,
    }
    if settings.base_url:
        kwargs["base_url"] = settings.base_url
    return OpenAI(**kwargs)


def _tool_schema() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "serp_search",
                "description": "使用 SerpAPI 进行网络搜索，返回标准化结果。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "搜索关键词"},
                        "top_k": {"type": "integer", "description": "返回条数上限，建议 1-10"},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
        }
    ]


def _safe_json_loads(raw: str) -> dict[str, Any]:
    try:
        payload = json.loads(raw)
    except Exception:
        return {}
    if not isinstance(payload, dict):
        return {}
    return payload


def _message_with_tool_calls(msg) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "role": "assistant",
        "content": msg.content or "",
    }
    tool_calls = getattr(msg, "tool_calls", None)
    if not tool_calls:
        return payload

    serialized = []
    for call in tool_calls:
        serialized.append(
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
        )
    payload["tool_calls"] = serialized
    return payload


def _validate_serp_result(result: dict[str, Any] | None, *, expected_query: str, expected_top_k: int) -> dict[str, Any]:
    if not isinstance(result, dict):
        return {
            "passed": False,
            "issues": ["tool_result 缺失或不是字典"],
            "summary": "未拿到有效工具输出",
        }

    issues: list[str] = []
    required_fields = ["schema_version", "provider", "query", "items", "total", "elapsed_ms", "from_cache"]
    for field in required_fields:
        if field not in result:
            issues.append(f"缺少字段: {field}")

    if str(result.get("schema_version", "")) != "v1":
        issues.append("schema_version 不是 v1")
    if str(result.get("provider", "")) != "serpapi":
        issues.append("provider 不是 serpapi")
    if str(result.get("query", "")).strip() != expected_query.strip():
        issues.append("query 与请求不一致")

    items = result.get("items")
    if not isinstance(items, list):
        issues.append("items 不是 list")
        items = []

    if len(items) > max(1, int(expected_top_k)):
        issues.append("items 数量超过 top_k")

    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            issues.append(f"items[{idx}] 不是对象")
            continue
        for key in ["title", "url", "snippet", "source", "position", "date"]:
            if key not in item:
                issues.append(f"items[{idx}] 缺少字段: {key}")
        url_text = str(item.get("url", "")).strip()
        if url_text and not (url_text.startswith("http://") or url_text.startswith("https://")):
            issues.append(f"items[{idx}] url 不是 http/https")

    total = int(result.get("total", 0) or 0)
    if total != len(items):
        issues.append("total 与 items 数量不一致")

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "summary": "符合规范" if not issues else f"不符合规范，问题数={len(issues)}",
    }


def main() -> int:
    args = _parse_args()
    env_file = args.env_file if args.env_file.exists() else None

    settings = load_settings(model_override=args.model, env_file=env_file)
    if not settings.serpapi_api_key:
        print("[ERROR] 未检测到 SERPAPI_API_KEY / LMA_SERPAPI_API_KEY")
        return 2

    service = ToolExecutionService.from_config(settings=settings)
    client = _build_client(settings, timeout=float(args.api_timeout))

    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "你是工具调用评测代理。你必须先调用一次 serp_search 工具，再给出分析。"
                "最终只输出 JSON，格式: {called_tool, tool_call_count, analysis, recommendation}。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"请搜索：{args.query}。"
                f"先调用工具 serp_search(query, top_k={args.top_k})，"
                "拿到结果后评估结果是否完整、字段是否规范。"
            ),
        },
    ]

    tool_outputs: list[dict[str, Any]] = []
    final_content = ""
    tool_call_count = 0

    for _ in range(max(1, int(args.max_turns))):
        response = client.chat.completions.create(
            model=settings.model,
            messages=messages,
            tools=_tool_schema(),
            tool_choice="auto",
            temperature=0,
        )
        msg = response.choices[0].message
        messages.append(_message_with_tool_calls(msg))

        calls = getattr(msg, "tool_calls", None) or []
        if not calls:
            final_content = msg.content or ""
            break

        for call in calls:
            tool_call_count += 1
            name = call.function.name
            arguments = _safe_json_loads(call.function.arguments or "{}")

            if name != "serp_search":
                tool_result = {
                    "error": f"unsupported tool: {name}",
                }
            else:
                query = str(arguments.get("query", "")).strip() or str(args.query)
                top_k = int(arguments.get("top_k", args.top_k) or args.top_k)
                runtime_context = ToolRuntimeContext(settings=settings)
                try:
                    tool_result = service.serp_search(
                        query=query,
                        top_k=top_k,
                        context=runtime_context,
                    )
                except Exception as exc:
                    tool_result = {
                        "error_type": type(exc).__name__,
                        "error_msg": str(exc),
                    }

            if isinstance(tool_result, dict):
                tool_outputs.append(tool_result)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "name": name,
                    "content": json.dumps(tool_result, ensure_ascii=False),
                }
            )

    last_tool_result = tool_outputs[-1] if tool_outputs else None
    validation = _validate_serp_result(
        last_tool_result if isinstance(last_tool_result, dict) else None,
        expected_query=str(args.query),
        expected_top_k=max(1, int(args.top_k)),
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = args.output_dir / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "schema_version": "v1",
        "timestamp": timestamp,
        "model": settings.model,
        "base_url": settings.base_url,
        "query": args.query,
        "top_k": int(args.top_k),
        "tool_call_count": tool_call_count,
        "called_tool": tool_call_count > 0,
        "tool_result": last_tool_result,
        "tool_result_validation": validation,
        "final_model_output": final_content,
        "final_model_output_json": _safe_json_loads(final_content),
    }

    (out_dir / "probe_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "messages.json").write_text(json.dumps(messages, ensure_ascii=False, indent=2), encoding="utf-8")

    print("[DONE] SerpAPI 工具探测完成")
    print(f"  output_dir={out_dir}")
    print(f"  called_tool={report['called_tool']} tool_call_count={tool_call_count}")
    print(f"  validation_passed={validation['passed']}")
    if validation["issues"]:
        print("  issues:")
        for item in validation["issues"]:
            print(f"    - {item}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
