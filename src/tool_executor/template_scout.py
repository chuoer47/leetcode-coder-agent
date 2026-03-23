from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from activity_log import EventLogger, NOOP_EVENT_LOGGER, sanitize_text_snapshot
from leetcode_multi_agent.llm import OpenAICompatibleBackend

from .model import ToolRuntimeContext
from .service import ToolExecutionService

_ALLOWED_SHELL_TOOLS = {"shell_list_directory", "shell_read_file", "shell_search_text"}


def _template_library_root() -> Path:
    return Path(__file__).resolve().parents[2] / "templates"


def _normalize_template_relative_path(raw_path: str, *, default_path: str = ".") -> str:
    text = str(raw_path or "").strip()
    if not text:
        text = default_path
    normalized = text.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    if normalized == "templates":
        return "."
    if normalized.startswith("templates/"):
        normalized = normalized[len("templates/") :]
    return normalized or "."


def _relative_to_template_root(raw_path: str) -> str:
    path = Path(str(raw_path or "")).expanduser()
    try:
        return str(path.resolve().relative_to(_template_library_root().resolve()))
    except Exception:
        return _normalize_template_relative_path(str(raw_path or ""))


@dataclass
class TemplateScoutResult:
    templates: list[str]
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "templates": list(self.templates),
            "message": self.message,
        }


class TemplateScoutRunner:
    """模板检索子 agent（极简版）。

    约束：
    - 输入仅 query。
    - 仅允许调用 shell_list_directory/shell_search_text/shell_read_file。
    - 找不到或任意异常直接返回空。
    """

    def __init__(
        self,
        *,
        settings: Any,
        event_logger: EventLogger | None = None,
        max_turns: int = 8,
    ) -> None:
        self.settings = settings
        self.event_logger = event_logger or NOOP_EVENT_LOGGER
        self.max_turns = max(1, int(max_turns))
        self.template_root = _template_library_root()
        self.tool_service = ToolExecutionService.from_config(settings=settings)
        self.tool_service.set_event_logger(self.event_logger.bind(agent="template-scout", component="tool_executor"))
        self._index_bundle = self._load_index_bundle()
        self.backend = self._build_backend(settings=settings)
        self.backend.set_event_logger(self.event_logger.bind(agent="template-scout", component="llm"))

    def run(self, *, query: str, context: ToolRuntimeContext) -> dict[str, Any]:
        query_text = str(query or "").strip()
        if not query_text:
            return TemplateScoutResult(templates=[], message="").to_dict()

        direct = self._retrieve_by_index(query_text)
        if direct is not None:
            return direct.to_dict()

        history: list[dict[str, Any]] = []
        read_cache: dict[str, str] = {}
        runtime_context = ToolRuntimeContext(
            run_id=context.run_id,
            settings=context.settings if context.settings is not None else self.settings,
            allow_mutation=False,
            approved_tools=set(),
            sandbox_preference="process",
            metadata=dict(context.metadata),
        )

        self.event_logger.event(
            "template_scout.start",
            level="INFO",
            query=sanitize_text_snapshot(
                query_text,
                mode="preview",
                preview_chars=220,
            ),
            max_turns=self.max_turns,
        )

        try:
            for step in range(1, self.max_turns + 1):
                decision = self.backend.chat_json(
                    system_prompt=self._system_prompt(),
                    user_prompt=self._user_prompt(
                        query=query_text,
                        step=step,
                        history=history[-6:],
                    ),
                    temperature=float(getattr(self.settings, "temperature", 0.2)),
                    metadata={
                        "agent": "template_scout",
                        "operation": "decide",
                        "state": "template_scout",
                        "step": step,
                    },
                )

                # 兼容模型直接输出最终结构。
                direct_templates = decision.get("templates")
                if isinstance(direct_templates, list):
                    templates = [str(item) for item in direct_templates if str(item).strip()]
                    message = str(decision.get("message", "")).strip()
                    return TemplateScoutResult(templates=templates, message=message).to_dict()

                action_type, normalized_decision = self._normalize_action(decision)
                if action_type == "done":
                    return self._finalize_result(
                        decision=normalized_decision,
                        read_cache=read_cache,
                        context=runtime_context,
                    ).to_dict()

                if action_type != "tool_call":
                    self.event_logger.event(
                        "template_scout.protocol_error",
                        level="WARNING",
                        step=step,
                        raw_decision=sanitize_text_snapshot(
                            json.dumps(decision, ensure_ascii=False),
                            mode="preview",
                            preview_chars=320,
                        ),
                    )
                    continue

                tool_name, tool_arguments = self._normalize_tool_call(normalized_decision)
                output = self._invoke_shell_tool(
                    tool_name=tool_name,
                    tool_arguments=tool_arguments,
                    context=runtime_context,
                    step=step,
                )

                if tool_name == "shell_read_file" and isinstance(output, dict):
                    rel_path = _relative_to_template_root(str(output.get("path", tool_arguments.get("path", ""))))
                    content = str(output.get("content", ""))
                    if rel_path and rel_path != "." and content.strip():
                        read_cache[rel_path] = content

                history.append(self._compact_observation(tool_name=tool_name, output=output))
                self.event_logger.event(
                    "template_scout.tool_call",
                    level="INFO",
                    step=step,
                    tool_name=tool_name,
                    observation=sanitize_text_snapshot(
                        json.dumps(history[-1], ensure_ascii=False),
                        mode="preview",
                        preview_chars=360,
                    ),
                )
        except Exception as exc:
            self.event_logger.event(
                "template_scout.error",
                level="ERROR",
                error_type=type(exc).__name__,
                error_msg=str(exc),
            )
            return TemplateScoutResult(templates=[], message="").to_dict()

        self.event_logger.event("template_scout.empty", level="INFO", reason="max_turns_reached")
        return TemplateScoutResult(templates=[], message="").to_dict()

    def _build_backend(self, *, settings: Any) -> OpenAICompatibleBackend:
        backend = str(getattr(settings, "backend", "openai")).strip().lower()
        if backend != "openai":
            raise ValueError(f"template_retrieve 仅支持 openai 兼容后端，当前: {backend}")
        return OpenAICompatibleBackend(
            api_key=str(getattr(settings, "api_key", "")).strip(),
            base_url=str(getattr(settings, "base_url", "")).strip(),
            model=str(getattr(settings, "model", "")).strip(),
            timeout_seconds=float(getattr(settings, "api_timeout_seconds", 60.0)),
            max_retries=int(getattr(settings, "api_max_retries", 1)),
            prompt_log_mode=str(getattr(settings, "log_prompt_mode", "hash")).strip(),
            code_log_mode=str(getattr(settings, "log_code_mode", "off")).strip(),
            log_preview_chars=int(getattr(settings, "log_preview_chars", 160)),
        )

    @staticmethod
    def _system_prompt() -> str:
        return "\n".join(
            [
                "你是模板检索子代理（TemplateScout）。",
                "任务：根据 query 在本地 templates 库里找相关 Python 模板。",
                "优先路径：README -> index/routing_rules.json -> index/topic_map.json -> index/template_index.json -> 具体模板文件。",
                "你只能输出 JSON，不要输出解释文本。",
                "动作协议：",
                "1) tool_call：调用工具探索模板库。",
                "2) done：返回最终结果。",
                "tool_call 仅允许：shell_list_directory / shell_search_text / shell_read_file。",
                "done 输出字段：",
                "- template_paths: string[]，模板相对路径列表。",
                "- message: string，模板类型（例如：前缀和 / 并查集 / 二分答案）。",
                "如果没找到，必须输出空：{'action_type':'done','template_paths':[],'message':''}",
            ]
        )

    @staticmethod
    def _user_prompt(*, query: str, step: int, history: list[dict[str, Any]]) -> str:
        payload = {
            "task": "template_retrieve",
            "query": query,
            "step": step,
            "priority_reads": [
                "README.md",
                "index/routing_rules.json",
                "index/topic_map.json",
                "index/template_index.json",
            ],
            "available_tools": [
                {"name": "shell_list_directory"},
                {"name": "shell_search_text"},
                {"name": "shell_read_file"},
            ],
            "history": history,
            "output_contract": {
                "tool_call": {
                    "action_type": "tool_call",
                    "tool_name": "shell_list_directory | shell_search_text | shell_read_file",
                    "tool_arguments": {},
                },
                "done": {
                    "action_type": "done",
                    "template_paths": ["category/example.py"],
                    "message": "模板类型",
                },
            },
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @staticmethod
    def _normalize_action(decision: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        normalized = dict(decision)
        action_type = str(normalized.get("action_type", "")).strip().lower()

        # 兼容模型把 action_type 直接写成工具名（例如 shell_read_file）。
        if action_type in _ALLOWED_SHELL_TOOLS:
            normalized["action_type"] = "tool_call"
            normalized["tool_name"] = action_type
            action_type = "tool_call"

        if not action_type:
            tool_name = str(normalized.get("tool_name", "")).strip()
            if tool_name in _ALLOWED_SHELL_TOOLS:
                normalized["action_type"] = "tool_call"
                action_type = "tool_call"
            elif "template_paths" in normalized or "paths" in normalized:
                normalized["action_type"] = "done"
                action_type = "done"

        return action_type, normalized

    @staticmethod
    def _normalize_tool_call(decision: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        tool_name = str(decision.get("tool_name", "")).strip()
        if tool_name not in _ALLOWED_SHELL_TOOLS:
            raise ValueError(f"模板子代理不允许工具: {tool_name}")
        tool_arguments = decision.get("tool_arguments", {})
        if not isinstance(tool_arguments, dict):
            raise TypeError("tool_arguments 必须是对象")
        return tool_name, dict(tool_arguments)

    def _invoke_shell_tool(
        self,
        *,
        tool_name: str,
        tool_arguments: dict[str, Any],
        context: ToolRuntimeContext,
        step: int,
    ) -> dict[str, Any]:
        payload = dict(tool_arguments)
        payload["workspace_root"] = str(self.template_root)
        payload.setdefault("timeout_seconds", 10)

        if tool_name == "shell_list_directory":
            payload["path"] = _normalize_template_relative_path(str(payload.get("path", ".")), default_path=".")
            payload.setdefault("recursive", False)
            payload.setdefault("include_hidden", False)
            payload.setdefault("max_entries", 2000)
            payload.setdefault("max_depth", 12)
        elif tool_name == "shell_search_text":
            query = str(payload.get("query", payload.get("pattern", ""))).strip()
            if not query:
                raise ValueError("shell_search_text 缺少 query")
            payload["query"] = query
            payload["path"] = _normalize_template_relative_path(str(payload.get("path", ".")), default_path=".")
            payload.setdefault("glob", "*.py")
            payload.setdefault("max_matches", 200)
            payload.setdefault("case_sensitive", False)
        elif tool_name == "shell_read_file":
            path = _normalize_template_relative_path(str(payload.get("path", "")), default_path="")
            if not path or path == ".":
                raise ValueError("shell_read_file 缺少 path")
            payload["path"] = path
            payload.setdefault("start_line", 1)
            payload.setdefault("end_line", 0)
            payload.setdefault("max_chars", 200_000)

        result = self.tool_service.invoke(
            tool_name=tool_name,
            arguments=payload,
            context=context,
            call_id=f"template-scout-{step}",
        )
        if not result.success:
            error_type = result.error.error_type if result.error else "ToolInvocationError"
            message = result.error.message if result.error else f"{tool_name} 调用失败"
            raise RuntimeError(f"{error_type}: {message}")
        if not isinstance(result.output, dict):
            return {"value": result.output}
        return result.output

    @staticmethod
    def _compact_observation(tool_name: str, output: dict[str, Any]) -> dict[str, Any]:
        if tool_name == "shell_list_directory":
            return {
                "tool_name": tool_name,
                "path": output.get("path", ""),
                "entries_count": output.get("entries_count", 0),
                "entries_preview": output.get("entries", [])[:20],
            }
        if tool_name == "shell_search_text":
            return {
                "tool_name": tool_name,
                "query": output.get("query", ""),
                "match_count": output.get("match_count", 0),
                "matches_preview": output.get("matches", [])[:20],
            }
        if tool_name == "shell_read_file":
            return {
                "tool_name": tool_name,
                "path": _relative_to_template_root(str(output.get("path", ""))),
                "total_lines": output.get("total_lines", 0),
                "truncated": output.get("truncated", False),
                "content_preview": str(output.get("content", ""))[:1000],
            }
        return {
            "tool_name": tool_name,
            "output": output,
        }

    def _finalize_result(
        self,
        *,
        decision: dict[str, Any],
        read_cache: dict[str, str],
        context: ToolRuntimeContext,
    ) -> TemplateScoutResult:
        raw_paths = decision.get("template_paths", decision.get("paths", []))
        if isinstance(raw_paths, str):
            candidate_paths = [raw_paths]
        elif isinstance(raw_paths, list):
            candidate_paths = [str(item) for item in raw_paths]
        else:
            candidate_paths = []

        seen: set[str] = set()
        templates: list[str] = []
        for raw_path in candidate_paths:
            path = _normalize_template_relative_path(raw_path, default_path="")
            if not path or path == "." or path in seen:
                continue
            seen.add(path)
            code = read_cache.get(path)
            if code is None:
                try:
                    output = self._invoke_shell_tool(
                        tool_name="shell_read_file",
                        tool_arguments={"path": path},
                        context=context,
                        step=self.max_turns + 1,
                    )
                    code = str(output.get("content", ""))
                except Exception:
                    code = ""
            if code.strip():
                templates.append(code)

        message = str(decision.get("message", "")).strip()
        if not templates:
            return TemplateScoutResult(templates=[], message="")
        return TemplateScoutResult(templates=templates, message=message)

    def _load_index_bundle(self) -> dict[str, Any]:
        index_root = self.template_root / "index"
        routing_path = index_root / "routing_rules.json"
        topic_map_path = index_root / "topic_map.json"
        template_index_path = index_root / "template_index.json"
        try:
            if not routing_path.exists() or not topic_map_path.exists() or not template_index_path.exists():
                return {}
            routing = json.loads(routing_path.read_text(encoding="utf-8"))
            topic_map = json.loads(topic_map_path.read_text(encoding="utf-8"))
            template_index = json.loads(template_index_path.read_text(encoding="utf-8"))
            if not isinstance(routing, dict) or not isinstance(topic_map, dict) or not isinstance(template_index, dict):
                return {}
            return {
                "routing": routing,
                "topic_map": topic_map,
                "template_index": template_index,
            }
        except Exception:
            return {}

    @staticmethod
    def _query_tokens(query: str) -> set[str]:
        raw = str(query or "").strip().lower()
        parts = [x for x in re.split(r"[^a-z0-9_\u4e00-\u9fff]+", raw) if x]
        tokens = set(parts)
        tokens.add(raw)
        return {x for x in tokens if x}

    def _retrieve_by_index(self, query: str) -> TemplateScoutResult | None:
        bundle = self._index_bundle
        if not bundle:
            return None

        routing = bundle.get("routing", {})
        topic_map = bundle.get("topic_map", {})
        template_index = bundle.get("template_index", {})
        rules = routing.get("rules", []) if isinstance(routing, dict) else []
        topics = topic_map.get("topics", []) if isinstance(topic_map, dict) else []
        templates = template_index.get("templates", []) if isinstance(template_index, dict) else []
        if not isinstance(rules, list) or not isinstance(topics, list) or not isinstance(templates, list):
            return None

        tokens = self._query_tokens(query)
        matched_topic_ids: list[str] = []
        for item in rules:
            if not isinstance(item, dict):
                continue
            topic_id = str(item.get("topic_id", "")).strip()
            kws = item.get("keywords", [])
            if not topic_id or not isinstance(kws, list):
                continue
            for kw in kws:
                sk = str(kw).strip().lower()
                if not sk:
                    continue
                if sk in tokens or any(sk in token for token in tokens):
                    matched_topic_ids.append(topic_id)
                    break

        if not matched_topic_ids:
            return None
        topic_set = set(matched_topic_ids)

        topic_to_templates: dict[str, list[str]] = {}
        topic_titles: dict[str, str] = {}
        for item in topics:
            if not isinstance(item, dict):
                continue
            topic_id = str(item.get("topic_id", "")).strip()
            if not topic_id or topic_id not in topic_set:
                continue
            tpls = item.get("template_ids", [])
            if isinstance(tpls, list):
                topic_to_templates[topic_id] = [str(x) for x in tpls if str(x).strip()]
            title = str(item.get("title", "")).strip()
            if title:
                topic_titles[topic_id] = title

        if not topic_to_templates:
            return None

        template_id_to_path: dict[str, str] = {}
        for item in templates:
            if not isinstance(item, dict):
                continue
            tid = str(item.get("template_id", "")).strip()
            rel = str(item.get("rel_path", "")).strip()
            if tid and rel:
                template_id_to_path[tid] = rel

        collected_codes: list[str] = []
        seen_paths: set[str] = set()
        for topic_id in matched_topic_ids:
            for tid in topic_to_templates.get(topic_id, []):
                rel = template_id_to_path.get(tid, "")
                if not rel or rel in seen_paths:
                    continue
                seen_paths.add(rel)
                abs_path = self.template_root / rel
                if not abs_path.exists() or not abs_path.is_file():
                    continue
                if abs_path.suffix != ".py":
                    continue
                try:
                    code = abs_path.read_text(encoding="utf-8")
                except Exception:
                    code = ""
                if code.strip():
                    collected_codes.append(code)

        if not collected_codes:
            return None

        topic_names = [topic_titles.get(tid, tid) for tid in matched_topic_ids if tid in topic_to_templates]
        dedup_topic_names: list[str] = []
        for item in topic_names:
            if item not in dedup_topic_names:
                dedup_topic_names.append(item)
        message = "模板类型：" + " / ".join(dedup_topic_names) if dedup_topic_names else ""
        self.event_logger.event(
            "template_scout.index_hit",
            level="INFO",
            matched_topics=dedup_topic_names,
            template_count=len(collected_codes),
        )
        return TemplateScoutResult(templates=collected_codes, message=message)
