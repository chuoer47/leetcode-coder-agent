from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from activity_log import NOOP_EVENT_LOGGER, create_run_event_logger, setup_application_logger
from leetcode_multi_agent.llm import BaseLLMBackend
from leetcode_multi_agent.model import Problem, RunResult
from execution.workspace_tools.layout import RunWorkspace

from .backend import build_backend
from .errors import MiniCodexError, ProtocolParseError
from .gateway import ToolGateway
from .model import MiniCodexSettings, ReactTraceEntry, SingleAgentPolicy, SingleRunSummary
from .react_loop_agent import ReActLoopAgent

_LEGACY_TOOL_NAME_MAP = {
    "run_solution_tests": "workspace_run_solution_tests",
    "generate_duel_dataset": "workspace_generate_duel_dataset",
    "run_duel": "workspace_run_duel",
}

_DEFAULT_TOOL_ALLOWLIST_PATH = Path(__file__).resolve().parent / "resources" / "tool_allowlist.v2.json"


class MiniCodexRunner:
    """mini_codex4lc 的单 ReAct loop 运行器。

    约束：
    - 不做外部编排（无状态机）。
    - 只负责：构建上下文 -> 请求模型 -> 执行工具 -> 追加观测 -> 继续循环 -> 预算控制。
    """

    def __init__(
        self,
        settings: MiniCodexSettings,
        backend: BaseLLMBackend | None = None,
        tool_gateway: ToolGateway | None = None,
        policy: SingleAgentPolicy | None = None,
    ) -> None:
        self.settings = settings
        self.policy = policy or SingleAgentPolicy.from_settings(settings)
        self.backend = backend or build_backend(settings)
        self.gateway = tool_gateway or ToolGateway.from_settings(settings)
        self._debug_enabled = str(self.settings.log_level).strip().upper() == "DEBUG"

        self.react = ReActLoopAgent(
            self.backend,
            temperature=settings.temperature,
            prompt_profile=getattr(settings, "mini_codex4lc_prompt_profile", "default"),
            prompt_config_path=getattr(settings, "mini_codex4lc_prompt_config_path", "") or None,
            debug_tag="mini_codex4lc.debug.react-loop" if self._debug_enabled else "",
        )

        self.app_logger = setup_application_logger(settings, logger_namespace="mini_codex4lc")
        self._run_logger = NOOP_EVENT_LOGGER
        self._base_allowed_tool_names = self._load_tool_allowlist(
            profile=str(getattr(self.settings, "mini_codex4lc_tool_allowlist_profile", "default") or "default"),
            config_path=str(getattr(self.settings, "mini_codex4lc_tool_allowlist_path", "") or ""),
        )

    def _log(self, event_name: str, level: str = "INFO", **fields: Any) -> None:
        self._run_logger.event(event_name, level=level, **fields)

    @staticmethod
    def _build_run_id(slug: str) -> str:
        return f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{slug}"

    @staticmethod
    def _strip_tool_prefix(tool_name: str) -> str:
        name = tool_name.strip()
        if ":" in name:
            name = name.split(":", 1)[1].strip()
        if "." in name:
            left, right = name.split(".", 1)
            if left.strip().lower() in {"builtin", "mcp", "special"}:
                name = right.strip()
        return name

    @staticmethod
    def _canonical_tool_name(tool_name: str) -> str:
        stripped = MiniCodexRunner._strip_tool_prefix(tool_name)
        return _LEGACY_TOOL_NAME_MAP.get(stripped, stripped)

    @staticmethod
    def _preview(value: Any, max_chars: int) -> str:
        try:
            text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            text = repr(value)
        if len(text) <= max_chars:
            return text
        return text[:max_chars] + "...(truncated)"

    @staticmethod
    def _build_memory_query(problem: Problem) -> str:
        return "\n".join(
            [
                problem.slug,
                problem.title,
                problem.description,
                "\n".join(problem.constraints),
            ]
        )

    @staticmethod
    def _resolve_allowlist_path(config_path: str) -> Path:
        raw = str(config_path or "").strip()
        if raw:
            return Path(raw).expanduser().resolve()
        return _DEFAULT_TOOL_ALLOWLIST_PATH

    @classmethod
    def _load_tool_allowlist(cls, *, profile: str, config_path: str) -> set[str]:
        path = cls._resolve_allowlist_path(config_path)
        if not path.exists() or not path.is_file():
            raise MiniCodexError(f"工具白名单配置不存在: {path}")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise MiniCodexError(f"工具白名单配置解析失败: {path}: {exc}") from exc

        if not isinstance(payload, dict):
            raise MiniCodexError("工具白名单配置必须为 JSON 对象")
        profiles = payload.get("profiles")
        if not isinstance(profiles, dict):
            raise MiniCodexError("工具白名单配置缺少 profiles 对象")

        selected_profile = str(profile or payload.get("default_profile", "default")).strip() or "default"
        selected = profiles.get(selected_profile)
        if not isinstance(selected, dict):
            raise MiniCodexError(f"工具白名单 profile 不存在: {selected_profile}")
        raw_tools = selected.get("allowed_tools", [])
        if not isinstance(raw_tools, list):
            raise MiniCodexError("工具白名单 allowed_tools 必须为数组")

        result: set[str] = set()
        for item in raw_tools:
            canonical = cls._canonical_tool_name(str(item))
            if canonical:
                result.add(canonical)
        if not result:
            raise MiniCodexError(f"工具白名单为空: profile={selected_profile}")
        return result

    def _allowed_tool_catalog(self) -> list[dict[str, Any]]:
        allowed_tools = self._allowed_tool_names()
        selected: dict[str, dict[str, Any]] = {}
        selected_exact: dict[str, bool] = {}
        for item in self.gateway.list_available_tools():
            raw_name = str(item.get("name", ""))
            stripped = self._strip_tool_prefix(raw_name)
            canonical = _LEGACY_TOOL_NAME_MAP.get(stripped, stripped)
            if canonical not in allowed_tools:
                continue

            # tools.v2.json 同时存在 legacy 与 workspace 工具时，会因为 canonicalize 映射导致重复项。
            # 这里按 canonical name 去重，并优先保留“未经过 legacy 映射”的条目（通常是 workspace_*）。
            is_exact = stripped == canonical
            entry = {
                "name": canonical,
                "description": str(item.get("description", "")).strip(),
                "readonly": bool(item.get("readonly", True)),
            }
            if canonical not in selected:
                selected[canonical] = entry
                selected_exact[canonical] = is_exact
                continue
            if is_exact and not bool(selected_exact.get(canonical, False)):
                selected[canonical] = entry
                selected_exact[canonical] = True

        return [selected[name] for name in sorted(selected.keys())]

    def _allowed_tool_names(self) -> set[str]:
        allowed = set(self._base_allowed_tool_names)
        if not bool(self.policy.enable_duel):
            allowed.discard("workspace_write_oracle")
            allowed.discard("workspace_read_oracle")
            allowed.discard("workspace_generate_duel_dataset")
            allowed.discard("workspace_run_duel")
        if not bool(self.policy.enable_memory_retrieval):
            allowed.discard("retrieve_memories")
        return allowed

    def _normalize_tool_arguments(
        self,
        *,
        tool_name: str,
        arguments: dict[str, Any],
        problem: Problem,
        working_state: dict[str, Any],
        output_dir: Path,
    ) -> dict[str, Any]:
        base_name = self._canonical_tool_name(tool_name)
        payload = dict(arguments)

        if base_name in {"workspace_write_solution", "workspace_write_oracle", "workspace_write_gen_cases"}:
            # content 由模型提供，runner 不做注入。
            payload.setdefault("timeout_seconds", float(self.settings.timeout_seconds))
            return payload

        if base_name in {"workspace_read_solution", "workspace_read_oracle", "workspace_read_gen_cases"}:
            payload.setdefault("start_line", 1)
            payload.setdefault("end_line", 0)
            payload.setdefault("max_chars", int(self.policy.observation_preview_chars))
            payload.setdefault("timeout_seconds", float(self.settings.timeout_seconds))
            return payload

        if base_name == "workspace_apply_unified_diff":
            # patch_text 由模型提供。
            payload.setdefault("timeout_seconds", float(self.settings.timeout_seconds))
            return payload

        if base_name == "workspace_run_solution_tests":
            payload.setdefault("timeout_seconds", float(self.settings.timeout_seconds))
            return payload

        if base_name == "workspace_leetcode_run":
            payload.setdefault("timeout_seconds", float(self.settings.timeout_seconds))
            return payload

        if base_name == "workspace_leetcode_submit":
            payload.setdefault("slug", problem.slug)
            payload.setdefault("function_name", problem.function_name)
            payload.setdefault("lang", "python3")
            payload.setdefault("wait", True)
            payload.setdefault("poll_interval_seconds", 2.0)
            payload.setdefault("max_polls", 30)
            payload.setdefault(
                "timeout_seconds",
                float(getattr(self.settings, "leetcode_submit_timeout_seconds", self.settings.timeout_seconds)),
            )
            return payload

        if base_name == "workspace_generate_duel_dataset":
            # base_tests 默认从题目 tests 注入（仅 input 字段），用于生成对拍输入集。
            payload.setdefault("base_tests", [item.to_dict() for item in problem.tests])
            payload.setdefault("max_cases", int(self.policy.duel_max_cases))
            payload.setdefault("mutations_per_case", 2)
            payload.setdefault("max_small_cases", min(64, int(self.policy.duel_max_cases)))
            payload.setdefault("max_extreme_cases", 12)
            payload.setdefault("seed", int(self.settings.generated_test_seed))
            payload.setdefault("timeout_seconds", float(self.settings.generated_test_timeout_seconds))
            return payload

        if base_name == "workspace_run_duel":
            payload.setdefault("top_k", int(self.policy.duel_top_k))
            payload.setdefault("timeout_seconds", float(self.settings.generated_test_timeout_seconds))
            return payload

        if base_name == "retrieve_memories":
            payload.setdefault("query_text", self._build_memory_query(problem))
            payload.setdefault("top_k", int(self.policy.memory_top_k))
            return payload

        if base_name == "template_retrieve":
            query = str(payload.get("query", "")).strip()
            if not query:
                query = "\n".join(
                    [
                        str(problem.title).strip(),
                        str(problem.description).strip(),
                        "\n".join(problem.constraints[:5]),
                        str(working_state.get("approach", "")).strip(),
                    ]
                ).strip()
            if not query:
                raise MiniCodexError("template_retrieve 缺少 query")
            payload["query"] = query
            return payload

        raise MiniCodexError(f"不支持的工具: {base_name}")

    def _summarize_tool_output(self, tool_name: str, output: Any) -> str:
        base_name = self._canonical_tool_name(tool_name)
        max_chars = self.policy.observation_preview_chars

        if base_name == "workspace_run_solution_tests" and isinstance(output, dict):
            return self._preview(self._compact_run_result(output), max_chars=max_chars)

        if base_name == "workspace_leetcode_run" and isinstance(output, dict):
            summary = self._compact_run_result(output)
            summary["mode"] = str(output.get("mode", "") or "leetcode_local_run")
            summary["slug"] = str(output.get("slug", ""))
            return self._preview(summary, max_chars=max_chars)

        if base_name == "workspace_leetcode_submit" and isinstance(output, dict):
            diagnostics = output.get("diagnostics")
            if not isinstance(diagnostics, dict):
                diagnostics = {}
            summary = {
                "slug": output.get("slug"),
                "submission_id": output.get("submission_id"),
                "finished": output.get("finished"),
                "accepted": output.get("accepted"),
                "state": output.get("state"),
                "status_msg": output.get("status_msg"),
                "status_runtime": output.get("status_runtime"),
                "status_memory": output.get("status_memory"),
                "compare_result": output.get("compare_result"),
                "poll_count": output.get("poll_count"),
                "poll_error_type": output.get("poll_error_type"),
                "poll_error_message": output.get("poll_error_message"),
                "diagnostics": {
                    "total_correct": diagnostics.get("total_correct"),
                    "total_testcases": diagnostics.get("total_testcases"),
                    "last_testcase": diagnostics.get("last_testcase"),
                    "expected_output": diagnostics.get("expected_output"),
                    "code_output": diagnostics.get("code_output"),
                },
                "artifact_path": output.get("artifact_path"),
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name in {"workspace_write_solution", "workspace_write_oracle", "workspace_write_gen_cases"} and isinstance(output, dict):
            summary = {
                "filename": output.get("filename"),
                "bytes_written": output.get("bytes_written"),
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name in {"workspace_read_solution", "workspace_read_oracle", "workspace_read_gen_cases"} and isinstance(output, dict):
            summary = {
                "filename": output.get("filename"),
                "line_start": output.get("line_start"),
                "line_end": output.get("line_end"),
                "total_lines": output.get("total_lines"),
                "truncated": output.get("truncated"),
                "content_preview": str(output.get("content", ""))[:800],
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "workspace_apply_unified_diff" and isinstance(output, dict):
            summary = {
                "applied": output.get("applied"),
                "changed_files": output.get("changed_files", []),
                "stats": output.get("stats", {}),
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "workspace_generate_duel_dataset" and isinstance(output, dict):
            summary = {
                "generated_count": output.get("generated_count"),
                "source_count": output.get("source_count"),
                "seed": output.get("seed"),
                "truncated": output.get("truncated"),
                "strategy": output.get("strategy"),
                "categories": output.get("categories", {}),
                "artifact_path": output.get("artifact_path", ""),
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "workspace_run_duel" and isinstance(output, dict):
            summary = {
                "total": output.get("total"),
                "passed": output.get("passed"),
                "failed": output.get("failed"),
                "pass_ratio": output.get("pass_ratio"),
                "mismatch_total": output.get("mismatch_total"),
                "runtime_error_type": output.get("runtime_error_type"),
                "runtime_error": output.get("runtime_error"),
                "mismatches": output.get("mismatches", [])[:2],
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "template_retrieve" and isinstance(output, dict):
            summary = {
                "message": str(output.get("message", "")).strip(),
                "template_count": len(output.get("templates", [])) if isinstance(output.get("templates"), list) else 0,
                "templates_preview": [
                    str(item)[:200]
                    for item in (
                        output.get("templates", [])[:2] if isinstance(output.get("templates"), list) else []
                    )
                ],
            }
            return self._preview(summary, max_chars=max_chars)

        return self._preview(output, max_chars=max_chars)

    def _collect_memories(self, problem: Problem) -> list[dict[str, Any]]:
        if not self.policy.enable_memory_retrieval:
            return []
        memories = self.gateway.retrieve_memories(
            query_text=self._build_memory_query(problem),
            top_k=self.policy.memory_top_k,
        )
        return [item.to_prompt_payload() for item in memories]

    @staticmethod
    def _compact_run_result(run_payload: dict[str, Any], failed_top_k: int = 2) -> dict[str, Any]:
        results = run_payload.get("results", [])
        failed = []
        if isinstance(results, list):
            failed = [item for item in results if isinstance(item, dict) and not bool(item.get("passed", False))]
        return {
            "total": int(run_payload.get("total", len(results) if isinstance(results, list) else 0)),
            "passed_count": int(run_payload.get("passed_count", 0)),
            "failed_count": int(run_payload.get("failed_count", len(failed))),
            "pass_ratio": float(run_payload.get("pass_ratio", 0.0)),
            "elapsed_ms": float(run_payload.get("elapsed_ms", 0.0)),
            "runtime_error_type": str(run_payload.get("runtime_error_type", "")),
            "runtime_error": str(run_payload.get("runtime_error", "")),
            "failed_samples": failed[: max(1, failed_top_k)],
        }

    @staticmethod
    def _compact_duel_result(duel_payload: dict[str, Any]) -> dict[str, Any]:
        mismatches = duel_payload.get("mismatches", [])
        if not isinstance(mismatches, list):
            mismatches = []
        return {
            "total": int(duel_payload.get("total", 0)),
            "passed": int(duel_payload.get("passed", 0)),
            "failed": int(duel_payload.get("failed", 0)),
            "pass_ratio": float(duel_payload.get("pass_ratio", 0.0)),
            "elapsed_ms": float(duel_payload.get("elapsed_ms", 0.0)),
            "all_passed": bool(duel_payload.get("all_passed", False)),
            "mismatch_total": int(duel_payload.get("mismatch_total", len(mismatches))),
            "mismatches": mismatches[:2],
            "runtime_error_type": str(duel_payload.get("runtime_error_type", "")),
            "runtime_error": str(duel_payload.get("runtime_error", "")),
        }

    def _prompt_working_state(self, working_state: dict[str, Any]) -> dict[str, Any]:
        return {
            "workspace": working_state.get(
                "workspace",
                {
                    "solution_written": False,
                    "oracle_written": False,
                    "cases_generated": False,
                    "patches_applied": 0,
                },
            ),
            "approach": str(working_state.get("approach", "")),
            "time_complexity": str(working_state.get("time_complexity", "")),
            "space_complexity": str(working_state.get("space_complexity", "")),
            "base_run": working_state.get("base_run_summary", {}),
            "online_submission": working_state.get("online_submission_summary", {}),
            "duel_cases_count": int(working_state.get("duel_cases_count", 0)),
            "duel_case_summary": working_state.get("duel_case_summary", {}),
            "duel_dataset_path": str(working_state.get("duel_dataset_path", "")),
            "duel_run": working_state.get("duel_run_summary", {}),
            "template_retrieval": {
                "message": str(working_state.get("template_message", "")),
                "count": int(working_state.get("template_count", 0)),
                "templates": working_state.get("template_codes", []),
            },
        }

    def _apply_decision_state_updates(self, working_state: dict[str, Any], decision) -> None:
        if decision.approach.strip():
            working_state["approach"] = decision.approach
        if decision.time_complexity.strip():
            working_state["time_complexity"] = decision.time_complexity
        if decision.space_complexity.strip():
            working_state["space_complexity"] = decision.space_complexity

    def _on_tool_success(self, tool_name: str, output: Any, working_state: dict[str, Any]) -> None:
        base_name = self._canonical_tool_name(tool_name)
        if not isinstance(output, dict):
            return

        if base_name == "workspace_write_solution":
            ws = dict(working_state.get("workspace", {}))
            ws["solution_written"] = True
            working_state["workspace"] = ws
            return

        if base_name == "workspace_write_oracle":
            ws = dict(working_state.get("workspace", {}))
            ws["oracle_written"] = True
            working_state["workspace"] = ws
            return

        if base_name == "workspace_apply_unified_diff":
            ws = dict(working_state.get("workspace", {}))
            ws["patches_applied"] = int(ws.get("patches_applied", 0)) + 1
            working_state["workspace"] = ws
            return

        if base_name == "workspace_run_solution_tests":
            working_state["base_run"] = output
            working_state["base_run_summary"] = self._compact_run_result(output)
            return

        if base_name == "workspace_leetcode_run":
            working_state["base_run"] = output
            working_state["base_run_summary"] = self._compact_run_result(output)
            return

        if base_name == "workspace_leetcode_submit":
            diagnostics = output.get("diagnostics")
            if not isinstance(diagnostics, dict):
                diagnostics = {}
            working_state["online_submission_summary"] = {
                "slug": str(output.get("slug", "") or ""),
                "submission_id": str(output.get("submission_id", "") or ""),
                "finished": bool(output.get("finished", False)),
                "accepted": bool(output.get("accepted", False)),
                "state": str(output.get("state", "") or ""),
                "status_msg": str(output.get("status_msg", "") or ""),
                "status_runtime": str(output.get("status_runtime", "") or ""),
                "status_memory": str(output.get("status_memory", "") or ""),
                "compare_result": str(output.get("compare_result", "") or ""),
                "poll_count": int(output.get("poll_count", 0) or 0),
                "poll_error_type": str(output.get("poll_error_type", "") or ""),
                "poll_error_message": str(output.get("poll_error_message", "") or ""),
                "diagnostics": {
                    "total_correct": int(diagnostics.get("total_correct", 0) or 0),
                    "total_testcases": int(diagnostics.get("total_testcases", 0) or 0),
                    "last_testcase": str(diagnostics.get("last_testcase", ""))[:300],
                    "expected_output": str(diagnostics.get("expected_output", ""))[:300],
                    "code_output": str(diagnostics.get("code_output", ""))[:300],
                },
                "artifact_path": str(output.get("artifact_path", "") or ""),
            }
            working_state["online_submission_path"] = str(output.get("artifact_path", "") or "")
            return

        if base_name == "workspace_generate_duel_dataset":
            cases = output.get("cases", [])
            if isinstance(cases, list):
                working_state["duel_cases_count"] = len(cases)
            else:
                working_state["duel_cases_count"] = 0
            working_state["duel_dataset_path"] = str(output.get("artifact_path", "") or "")
            working_state["duel_case_summary"] = {
                "generated_count": output.get("generated_count"),
                "source_count": output.get("source_count"),
                "seed": output.get("seed"),
                "truncated": output.get("truncated"),
                "strategy": output.get("strategy"),
                "categories": output.get("categories", {}),
                "artifact_path": output.get("artifact_path", ""),
            }
            ws = dict(working_state.get("workspace", {}))
            ws["cases_generated"] = True
            working_state["workspace"] = ws
            return

        if base_name == "workspace_run_duel":
            working_state["duel_run"] = output
            working_state["duel_run_summary"] = self._compact_duel_result(output)
            return

        if base_name == "template_retrieve":
            raw_templates = output.get("templates", [])
            templates: list[str] = []
            if isinstance(raw_templates, list):
                templates = [str(item) for item in raw_templates if str(item).strip()]
            working_state["template_codes"] = templates
            working_state["template_count"] = len(templates)
            working_state["template_message"] = str(output.get("message", "")).strip()
            return

    def _write_artifacts(
        self,
        *,
        output_dir: Path,
        problem: Problem,
        trace: list[ReactTraceEntry],
        retrieved_memories: list[dict[str, Any]],
        final_code: str,
        final_run: RunResult,
        summary: SingleRunSummary,
        working_state: dict[str, Any],
    ) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)

        (output_dir / "solution.py").write_text(final_code, encoding="utf-8")
        with (output_dir / "react_trace.jsonl").open("w", encoding="utf-8") as f:
            for item in trace:
                f.write(json.dumps(item.to_dict(), ensure_ascii=False) + "\n")
        (output_dir / "react_trace.json").write_text(
            json.dumps([item.to_dict() for item in trace], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (output_dir / "run_summary.json").write_text(
            json.dumps(
                {
                    "schema_version": "v2",
                    "runner": "mini_codex4lc",
                    "summary": summary.to_dict(),
                    "problem": problem.to_prompt_payload(),
                    "working_state": self._prompt_working_state(working_state),
                    "retrieved_memories": retrieved_memories,
                    "final_run": final_run.to_dict(),
                    "trace_size": len(trace),
                    "logs": {
                        "run_jsonl": str(output_dir / "logs" / "run.jsonl") if self.settings.log_jsonl_per_run else None,
                    },
                    "duel_dataset_path": str(working_state.get("duel_dataset_path", "")),
                    "online_submission_path": str(working_state.get("online_submission_path", "")),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    @staticmethod
    def _placeholder_code(function_name: str) -> str:
        safe_name = function_name.strip() or "solve"
        return (
            f"def {safe_name}(**kwargs):\n"
            "    raise NotImplementedError('mini_codex4lc 未产出可执行代码')\n"
        )

    @staticmethod
    def _workspace_solution_path(output_dir: Path) -> Path:
        return output_dir / "workspace" / "solution.py"

    def _read_workspace_solution(self, output_dir: Path) -> str:
        path = self._workspace_solution_path(output_dir)
        if not path.exists() or not path.is_file():
            return ""
        try:
            return path.read_text(encoding="utf-8")
        except Exception as exc:
            self._log(
                "workspace.read_solution.warn",
                level="WARNING",
                status="warning",
                path=str(path),
                error_type=type(exc).__name__,
                error_msg=str(exc),
            )
            return ""

    def _maybe_set_gateway_runtime_context(self, *, run_id: str, output_dir: Path, problem: Problem) -> None:
        # 兼容：测试桩 gateway 可能不具备 runtime_context。真实 ToolGateway 一定有。
        ctx = getattr(self.gateway, "runtime_context", None)
        if ctx is None:
            return
        try:
            ctx.run_id = run_id
            metadata = getattr(ctx, "metadata", None)
            if isinstance(metadata, dict):
                metadata["run_root"] = str(output_dir)
                metadata["problem_slug"] = problem.slug
                metadata["problem_function_name"] = problem.function_name
                metadata["problem_tests"] = [item.to_dict() for item in problem.tests]
                metadata["problem_base_tests"] = [item.to_dict() for item in problem.tests]
        except Exception as exc:
            # 不让上下文注入影响主流程（工具会自行校验 run_root 是否存在）。
            self._log(
                "gateway.runtime_context.warn",
                level="WARNING",
                status="warning",
                run_id=run_id,
                slug=problem.slug,
                error_type=type(exc).__name__,
                error_msg=str(exc),
            )
            return

    def run_problem(self, problem_path: Path, *, require_online_accept: bool = False) -> SingleRunSummary:
        problem = self.gateway.load_problem(problem_path)
        run_id = self._build_run_id(problem.slug)
        output_dir = self.settings.outputs_dir / problem.slug / run_id
        output_dir.mkdir(parents=True, exist_ok=True)
        run_workspace = RunWorkspace.from_run_root(output_dir)
        run_workspace.ensure_layout()

        self._maybe_set_gateway_runtime_context(run_id=run_id, output_dir=output_dir, problem=problem)

        self._run_logger = create_run_event_logger(
            settings=self.settings,
            app_logger=self.app_logger,
            output_dir=output_dir,
            run_id=run_id,
            slug=problem.slug,
            backend=self.backend.backend_name,
            model=self.backend.model,
            llm_call_mode="react-loop",
        )
        if self._debug_enabled:
            self.backend.set_event_logger(self._run_logger.bind(agent="llm", debug_tag="mini_codex4lc.debug.llm"))
        else:
            self.backend.set_event_logger(self._run_logger.bind(agent="llm"))
        self.gateway.set_event_logger(self._run_logger.bind(agent="tool_executor", component="tool_executor"))

        self._log(
            "run.start",
            status="start",
            problem_path=str(problem_path),
            title=problem.title,
            policy={
                "max_steps": self.policy.max_steps,
                "max_tool_errors": self.policy.max_tool_errors,
                "observation_window": self.policy.observation_window,
                "memory_top_k": self.policy.memory_top_k,
                "enable_memory_retrieval": self.policy.enable_memory_retrieval,
                "enable_duel": self.policy.enable_duel,
                "require_online_accept": bool(require_online_accept),
            },
            debug_enabled=self._debug_enabled,
            log_prompt_mode=self.settings.log_prompt_mode,
            log_code_mode=self.settings.log_code_mode,
            log_preview_chars=self.settings.log_preview_chars,
        )

        try:
            retrieved_memories = self._collect_memories(problem)
            self._log("memory.retrieve", status="ok", hits=len(retrieved_memories))

            problem_payload = problem.to_prompt_payload()
            trace: list[ReactTraceEntry] = []
            working_state: dict[str, Any] = {
                "approach": "",
                "time_complexity": "",
                "space_complexity": "",
                "output_dir": str(output_dir),
                "workspace": {
                    "solution_written": False,
                    "oracle_written": False,
                    "cases_generated": False,
                    "patches_applied": 0,
                },
                "duel_cases_count": 0,
                "template_codes": [],
                "template_count": 0,
                "template_message": "",
                "base_run_summary": {},
                "online_submission_summary": {},
                "online_submission_path": "",
                "duel_case_summary": {},
                "duel_dataset_path": "",
                "duel_run_summary": {},
            }

            tool_calls = 0
            tool_errors = 0
            stopped_reason = "max_steps_reached"
            final_code = ""
            risk_metrics: dict[str, Any] = {
                "protocol_errors": 0,
                "tool_not_allowed": 0,
                "tool_normalize_errors": 0,
                "submission_attempts": 0,
                "sandbox_degrade_events": 0,
            }

            for turn_index in range(1, self.policy.max_steps + 1):
                allowed_tool_names = self._allowed_tool_names()
                available_tools = self._allowed_tool_catalog()
                loop_metrics = {
                    "tool_calls": tool_calls,
                    "tool_errors": tool_errors,
                    "steps_remaining": self.policy.max_steps - turn_index + 1,
                    "require_online_accept": bool(require_online_accept),
                }

                try:
                    decision = self.react.decide(
                        problem=problem_payload,
                        retrieved_memories=retrieved_memories,
                        trace_tail=trace[-self.policy.observation_window :],
                        turn_index=turn_index,
                        policy=self.policy,
                        available_tools=available_tools,
                        working_state=self._prompt_working_state(working_state),
                        loop_metrics=loop_metrics,
                    )
                except ProtocolParseError as exc:
                    tool_errors += 1
                    risk_metrics["protocol_errors"] = int(risk_metrics.get("protocol_errors", 0)) + 1
                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="protocol_error",
                            tool_name="",
                            thought="LLM 响应不符合协议，继续重试。",
                            observation_summary=str(exc),
                            status="error",
                            metadata={"error_type": "ProtocolParseError"},
                        )
                    )
                    if tool_errors > self.policy.max_tool_errors:
                        stopped_reason = "max_tool_errors_exceeded"
                        break
                    continue

                self._apply_decision_state_updates(working_state, decision)

                if decision.action_type == "tool_call":
                    base_tool_name = self._canonical_tool_name(decision.tool_name)
                    if base_tool_name not in allowed_tool_names:
                        tool_errors += 1
                        risk_metrics["tool_not_allowed"] = int(risk_metrics.get("tool_not_allowed", 0)) + 1
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="tool_call",
                                tool_name=decision.tool_name,
                                thought=decision.thought,
                                observation_summary=f"工具未允许: {base_tool_name}",
                                status="error",
                                metadata={"error_type": "ToolNotAllowed"},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                        continue

                    try:
                        normalized_arguments = dict(decision.tool_arguments)
                        if (
                            base_tool_name == "workspace_write_solution"
                            and not str(normalized_arguments.get("content", "")).strip()
                            and decision.candidate_code.strip()
                        ):
                            normalized_arguments["content"] = decision.candidate_code
                        if (
                            base_tool_name == "workspace_write_oracle"
                            and not str(normalized_arguments.get("content", "")).strip()
                            and decision.oracle_code.strip()
                        ):
                            normalized_arguments["content"] = decision.oracle_code

                        call_args = self._normalize_tool_arguments(
                            tool_name=base_tool_name,
                            arguments=normalized_arguments,
                            problem=problem,
                            working_state=working_state,
                            output_dir=output_dir,
                        )
                        call_args.setdefault("__audit_step__", turn_index)
                        call_args.setdefault("__call_id__", f"react-{turn_index}")
                    except Exception as exc:
                        tool_errors += 1
                        risk_metrics["tool_normalize_errors"] = int(risk_metrics.get("tool_normalize_errors", 0)) + 1
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="tool_call",
                                tool_name=decision.tool_name,
                                thought=decision.thought,
                                observation_summary=f"参数归一化失败: {type(exc).__name__}: {exc}",
                                status="error",
                                metadata={"error_type": type(exc).__name__},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                        continue

                    result = self.gateway.call(
                        tool_name=base_tool_name,
                        arguments=call_args,
                        call_id=f"react-{turn_index}",
                    )
                    tool_calls += 1
                    if base_tool_name == "workspace_leetcode_submit":
                        risk_metrics["submission_attempts"] = int(risk_metrics.get("submission_attempts", 0)) + 1

                    if result.success:
                        if isinstance(result.output, dict) and bool(result.output.get("sandbox_degraded", False)):
                            risk_metrics["sandbox_degrade_events"] = int(
                                risk_metrics.get("sandbox_degrade_events", 0)
                            ) + 1
                        self._on_tool_success(base_tool_name, result.output, working_state)
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="tool_call",
                                tool_name=base_tool_name,
                                thought=decision.thought,
                                observation_summary=self._summarize_tool_output(base_tool_name, result.output),
                                status="ok",
                                metadata={
                                    "attempts": result.attempts,
                                    "routed_source": result.routed_source,
                                    "sandbox": result.sandbox,
                                },
                            )
                        )
                    else:
                        tool_errors += 1
                        err_type = result.error.error_type if result.error else "ToolInvocationError"
                        err_msg = result.error.message if result.error else "工具调用失败"
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="tool_call",
                                tool_name=base_tool_name,
                                thought=decision.thought,
                                observation_summary=f"{err_type}: {err_msg}",
                                status="error",
                                metadata={"error_type": err_type, "error_msg": err_msg},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                    continue

                if decision.action_type == "final_answer":
                    if decision.final_code.strip():
                        # 兼容：允许模型在 final_answer 直接给出 final_code。
                        # 这里直接写入 workspace/solution.py，避免本轮引入多次工具调用导致审计 step 冲突。
                        ws_path = self._workspace_solution_path(output_dir)
                        ws_path.parent.mkdir(parents=True, exist_ok=True)
                        ws_path.write_text(decision.final_code, encoding="utf-8")
                        try:
                            ws_path.chmod(0o644)
                        except Exception as exc:
                            self._log(
                                "workspace.write_solution.warn",
                                level="WARNING",
                                status="warning",
                                path=str(ws_path),
                                error_type=type(exc).__name__,
                                error_msg=str(exc),
                            )
                        ws_state = dict(working_state.get("workspace", {}))
                        ws_state["solution_written"] = True
                        working_state["workspace"] = ws_state

                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="final_answer",
                            tool_name="",
                            thought=decision.thought,
                            observation_summary="模型产出 final_answer，开始本地校验。",
                            status="ok",
                            metadata={},
                        )
                    )

                    # 最薄完成性判断：workspace/solution.py 必须通过本地样例，否则继续循环让模型修复。
                    final_check_result = self.gateway.call(
                        tool_name="workspace_run_solution_tests",
                        arguments={
                            "timeout_seconds": float(self.settings.timeout_seconds),
                            "__audit_step__": turn_index,
                            "__call_id__": f"react-{turn_index}-final-check",
                        },
                        call_id=f"react-{turn_index}-final-check",
                    )
                    tool_calls += 1
                    if final_check_result.success and isinstance(final_check_result.output, dict):
                        self._on_tool_success("workspace_run_solution_tests", final_check_result.output, working_state)
                    if (
                        final_check_result.success
                        and isinstance(final_check_result.output, dict)
                        and bool(final_check_result.output.get("all_passed", False))
                    ):
                        if require_online_accept:
                            online = working_state.get("online_submission_summary", {})
                            accepted = bool(online.get("accepted", False)) if isinstance(online, dict) else False
                            if accepted:
                                final_code = self._read_workspace_solution(output_dir)
                                stopped_reason = "final_answer"
                                break

                            tool_errors += 1
                            trace.append(
                                ReactTraceEntry(
                                    turn_index=turn_index,
                                    action_type="final_answer_rejected",
                                    tool_name="",
                                    thought="本地样例通过，但在线未通过或未提交，继续修复。",
                                    observation_summary=self._preview(
                                        {
                                            "reason": "OnlineNotAccepted",
                                            "online_submission": online if isinstance(online, dict) else {},
                                        },
                                        max_chars=self.policy.observation_preview_chars,
                                    ),
                                    status="error",
                                    metadata={"error_type": "OnlineNotAccepted"},
                                )
                            )
                            if tool_errors > self.policy.max_tool_errors:
                                stopped_reason = "max_tool_errors_exceeded"
                                break
                            continue

                        final_code = self._read_workspace_solution(output_dir)
                        stopped_reason = "final_answer"
                        break

                    tool_errors += 1
                    if final_check_result.success and isinstance(final_check_result.output, dict):
                        failed_payload = final_check_result.output
                    else:
                        err_type = final_check_result.error.error_type if final_check_result.error else "ToolInvocationError"
                        err_msg = final_check_result.error.message if final_check_result.error else "workspace_run_solution_tests 失败"
                        failed_payload = {
                            "total": len(problem.tests),
                            "passed_count": 0,
                            "failed_count": len(problem.tests),
                            "pass_ratio": 0.0,
                            "elapsed_ms": 0.0,
                            "runtime_error_type": err_type,
                            "runtime_error": err_msg,
                            "results": [],
                            "all_passed": False,
                        }
                    working_state["base_run"] = failed_payload
                    working_state["base_run_summary"] = self._compact_run_result(failed_payload)
                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="final_answer_rejected",
                            tool_name="",
                            thought="本地样例未通过，继续修复。",
                            observation_summary=self._preview(
                                self._compact_run_result(failed_payload),
                                max_chars=self.policy.observation_preview_chars,
                            ),
                            status="error",
                            metadata={"error_type": "FinalAnswerNotPassed"},
                        )
                    )
                    if tool_errors > self.policy.max_tool_errors:
                        stopped_reason = "max_tool_errors_exceeded"
                        break
                    continue

            if not final_code.strip():
                final_code = self._read_workspace_solution(output_dir)
                if final_code.strip():
                    if stopped_reason == "max_steps_reached":
                        stopped_reason = "fallback_workspace_solution"
                else:
                    final_code = self._placeholder_code(problem.function_name)
                    stopped_reason = "fallback_placeholder_code"

            final_run = self.gateway.run_solution(
                code=final_code,
                function_name=problem.function_name,
                tests=problem.tests,
                timeout_seconds=float(self.settings.timeout_seconds),
            )
            online_summary = working_state.get("online_submission_summary", {})
            if not isinstance(online_summary, dict):
                online_summary = {}

            summary = SingleRunSummary(
                run_id=run_id,
                slug=problem.slug,
                title=problem.title,
                backend=self.backend.backend_name,
                model=self.backend.model,
                output_dir=str(output_dir),
                final_passed=final_run.all_passed,
                final_pass_count=final_run.passed_count,
                total_tests=final_run.total,
                steps_taken=len(trace),
                tool_calls=tool_calls,
                tool_errors=tool_errors,
                stopped_reason=stopped_reason,
                online_attempted=int(risk_metrics.get("submission_attempts", 0)) > 0,
                online_accepted=bool(online_summary.get("accepted", False)),
                online_status_msg=str(online_summary.get("status_msg", "") or ""),
                online_submission_id=str(online_summary.get("submission_id", "") or ""),
                risk_metrics={k: int(v) for k, v in risk_metrics.items()},
            )

            self._write_artifacts(
                output_dir=output_dir,
                problem=problem,
                trace=trace,
                retrieved_memories=retrieved_memories,
                final_code=final_code,
                final_run=final_run,
                summary=summary,
                working_state=working_state,
            )

            self._log(
                "run.end",
                status="ok",
                final_passed=summary.final_passed,
                final_pass_count=summary.final_pass_count,
                total_tests=summary.total_tests,
                steps_taken=summary.steps_taken,
                tool_calls=summary.tool_calls,
                tool_errors=summary.tool_errors,
                stopped_reason=summary.stopped_reason,
                online_attempted=summary.online_attempted,
                online_accepted=summary.online_accepted,
                risk_metrics=summary.risk_metrics,
                output_dir=summary.output_dir,
            )
            return summary
        except Exception as exc:
            self._log(
                "run.end",
                level="ERROR",
                status="error",
                error_type=type(exc).__name__,
                error_msg=str(exc),
            )
            raise
        finally:
            self.backend.set_event_logger(None)
            self.gateway.set_event_logger(None)
            self._run_logger = NOOP_EVENT_LOGGER
