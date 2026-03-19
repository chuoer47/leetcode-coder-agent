from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from activity_log import NOOP_EVENT_LOGGER, create_run_event_logger, setup_application_logger
from leetcode_multi_agent.llm import BaseLLMBackend
from leetcode_multi_agent.model import Problem, RunResult

from .backend import build_backend
from .errors import MiniCodexError, ProtocolParseError
from .gateway import ToolGateway
from .model import MiniCodexSettings, ReactTraceEntry, SingleAgentPolicy, SingleRunSummary, StateName
from .react_agent import ReActAgent
from .state_machine import (
    ANALYZE,
    BASE_TEST,
    DUEL_GENERATE,
    DUEL_VALIDATE,
    FINALIZE,
    IMPLEMENT,
    STATE_SEQUENCE,
    STATE_SPECS,
    transition_options,
)

_ALLOWED_TOOL_NAMES = {
    "run_solution_tests",
    "retrieve_memories",
    "generate_duel_cases",
    "generate_duel_dataset",
    "run_duel",
    "shell_list_directory",
    "shell_read_file",
    "shell_search_text",
    "template_list_directory",
    "template_read_file",
    "template_search_text",
}


class MiniCodexRunner:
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

        self.react = ReActAgent(
            self.backend,
            temperature=settings.temperature,
            prompt_profile=getattr(settings, "mini_codex4lc_prompt_profile", "default"),
            prompt_config_path=getattr(settings, "mini_codex4lc_prompt_config_path", "") or None,
            debug_tag="mini_codex4lc.debug.state-react" if self._debug_enabled else "",
        )

        self.app_logger = setup_application_logger(settings, logger_namespace="mini_codex4lc")
        self._run_logger = NOOP_EVENT_LOGGER

    def _log(self, event_name: str, level: str = "INFO", **fields: Any) -> None:
        self._run_logger.event(event_name, level=level, **fields)

    @staticmethod
    def _build_run_id(slug: str) -> str:
        return f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{slug}"

    @staticmethod
    def _canonical_tool_name(tool_name: str) -> str:
        name = tool_name.strip()
        if ":" in name:
            return name.split(":", 1)[1].strip()
        if "." in name:
            left, right = name.split(".", 1)
            if left.strip().lower() in {"builtin", "mcp", "special"}:
                return right.strip()
        return name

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
    def _template_library_root() -> Path:
        return Path(__file__).resolve().parents[2] / "templates"

    @classmethod
    def _normalize_template_relative_path(cls, raw_path: str, *, default_path: str = ".") -> str:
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

    @classmethod
    def _relative_to_template_root(cls, raw_path: str) -> str:
        path = Path(str(raw_path or "")).expanduser()
        try:
            return str(path.resolve().relative_to(cls._template_library_root().resolve()))
        except Exception:
            return str(raw_path or "")

    @classmethod
    def _is_template_root_readme_path(cls, raw_path: str) -> bool:
        path = Path(str(raw_path or "")).expanduser()
        try:
            resolved = path.resolve()
            return resolved == (cls._template_library_root() / "README.md").resolve()
        except Exception:
            return False

    def _allowed_tool_catalog(self, state: StateName) -> list[dict[str, Any]]:
        allowed = set(STATE_SPECS[state].allowed_tools)
        catalog: list[dict[str, Any]] = []
        for item in self.gateway.list_available_tools():
            name = self._canonical_tool_name(str(item.get("name", "")))
            if name not in _ALLOWED_TOOL_NAMES:
                continue
            if name not in allowed:
                continue
            catalog.append(
                {
                    "name": name,
                    "description": str(item.get("description", "")).strip(),
                    "readonly": bool(item.get("readonly", True)),
                }
            )
        return catalog

    def _normalize_tool_arguments(
        self,
        *,
        state: StateName,
        tool_name: str,
        arguments: dict[str, Any],
        problem: Problem,
        working_state: dict[str, Any],
    ) -> dict[str, Any]:
        base_name = self._canonical_tool_name(tool_name)
        payload = dict(arguments)

        if base_name == "run_solution_tests":
            code = str(payload.get("code", "") or working_state.get("candidate_code", ""))
            if not code.strip():
                raise MiniCodexError("run_solution_tests 缺少 code 且当前没有 candidate_code")
            payload["code"] = code
            payload.setdefault("function_name", problem.function_name)
            payload.setdefault("tests", [item.to_dict() for item in problem.tests])
            payload.setdefault("timeout_seconds", float(self.settings.timeout_seconds))
            return payload

        if base_name == "retrieve_memories":
            payload.setdefault("query_text", self._build_memory_query(problem))
            payload.setdefault("top_k", int(self.policy.memory_top_k))
            return payload

        if base_name == "generate_duel_cases":
            payload.setdefault("base_tests", [item.to_dict() for item in problem.tests])
            payload.setdefault("max_cases", int(self.policy.duel_max_cases))
            payload.setdefault("mutations_per_case", 2)
            payload.setdefault("seed", int(self.settings.generated_test_seed))
            return payload

        if base_name == "generate_duel_dataset":
            output_dir = Path(str(working_state.get("output_dir", ""))).expanduser()
            duel_output = output_dir / "duel" / "duel_dataset.json"
            payload.setdefault("base_tests", [item.to_dict() for item in problem.tests])
            payload.setdefault("max_cases", int(self.policy.duel_max_cases))
            payload.setdefault("mutations_per_case", 2)
            payload.setdefault("max_small_cases", min(64, int(self.policy.duel_max_cases)))
            payload.setdefault("max_extreme_cases", 12)
            payload.setdefault("seed", int(self.settings.generated_test_seed))
            payload.setdefault("output_path", str(duel_output))
            return payload

        if base_name == "run_duel":
            candidate_code = str(payload.get("candidate_code", "") or working_state.get("candidate_code", ""))
            oracle_code = str(payload.get("oracle_code", "") or working_state.get("oracle_code", ""))
            if not candidate_code.strip():
                raise MiniCodexError("run_duel 缺少 candidate_code")
            if not oracle_code.strip():
                raise MiniCodexError("run_duel 缺少 oracle_code")

            duel_cases = payload.get("cases", working_state.get("duel_cases", []))
            if not isinstance(duel_cases, list) or not duel_cases:
                raise MiniCodexError("run_duel 缺少 cases")

            payload["candidate_code"] = candidate_code
            payload["oracle_code"] = oracle_code
            payload.setdefault("function_name", problem.function_name)
            payload["cases"] = duel_cases
            payload.setdefault("top_k", int(self.policy.duel_top_k))
            payload.setdefault("timeout_seconds", float(self.settings.generated_test_timeout_seconds))
            return payload

        if base_name == "shell_list_directory":
            if not bool(working_state.get("template_root_readme_read", False)):
                raise MiniCodexError("implement 状态首次模板探索必须先用 shell_read_file 读取 README.md")
            payload["path"] = self._normalize_template_relative_path(str(payload.get("path", ".")), default_path=".")
            payload["workspace_root"] = str(self._template_library_root())
            payload.setdefault("recursive", False)
            payload.setdefault("include_hidden", False)
            payload.setdefault("max_entries", 120)
            payload.setdefault("max_depth", 3)
            return payload

        if base_name == "shell_read_file":
            path = self._normalize_template_relative_path(str(payload.get("path", "")), default_path="")
            if not path or path == ".":
                raise MiniCodexError("shell_read_file 缺少 path")
            if not bool(working_state.get("template_root_readme_read", False)) and path != "README.md":
                raise MiniCodexError("implement 状态首次模板探索必须先读取 README.md")
            payload["path"] = path
            payload["workspace_root"] = str(self._template_library_root())
            payload.setdefault("start_line", 1)
            payload.setdefault("end_line", 0)
            payload.setdefault("max_chars", 12_000)
            return payload

        if base_name == "shell_search_text":
            if not bool(working_state.get("template_root_readme_read", False)):
                raise MiniCodexError("implement 状态首次模板探索必须先用 shell_read_file 读取 README.md")
            query = str(payload.get("query", payload.get("pattern", ""))).strip()
            if not query:
                raise MiniCodexError("shell_search_text 缺少 query")
            payload["query"] = query
            payload["path"] = self._normalize_template_relative_path(str(payload.get("path", ".")), default_path=".")
            payload["workspace_root"] = str(self._template_library_root())
            payload.setdefault("glob", "*.py")
            payload.setdefault("max_matches", 20)
            payload.setdefault("case_sensitive", False)
            return payload

        if base_name == "template_list_directory":
            payload.setdefault("path", ".")
            payload.setdefault("recursive", False)
            payload.setdefault("include_hidden", False)
            payload.setdefault("max_entries", 120)
            payload.setdefault("max_depth", 3)
            return payload

        if base_name == "template_read_file":
            path = str(payload.get("path", "")).strip()
            if not path:
                raise MiniCodexError("template_read_file 缺少 path")
            payload.setdefault("start_line", 1)
            payload.setdefault("end_line", 0)
            payload.setdefault("max_chars", 12_000)
            return payload

        if base_name == "template_search_text":
            query = str(payload.get("query", payload.get("pattern", ""))).strip()
            if not query:
                raise MiniCodexError("template_search_text 缺少 query")
            payload["query"] = query
            payload.setdefault("path", ".")
            payload.setdefault("glob", "*.py")
            payload.setdefault("max_matches", 20)
            payload.setdefault("case_sensitive", False)
            return payload

        if state == FINALIZE:
            return payload
        raise MiniCodexError(f"当前状态不支持工具: {base_name}")

    def _summarize_tool_output(self, tool_name: str, output: Any) -> str:
        base_name = self._canonical_tool_name(tool_name)
        max_chars = self.policy.observation_preview_chars

        if base_name == "run_solution_tests" and isinstance(output, dict):
            return self._preview(self._compact_run_result(output), max_chars=max_chars)

        if base_name == "generate_duel_cases" and isinstance(output, dict):
            summary = {
                "generated_count": output.get("generated_count"),
                "source_count": output.get("source_count"),
                "seed": output.get("seed"),
                "truncated": output.get("truncated"),
                "strategy": output.get("strategy"),
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "generate_duel_dataset" and isinstance(output, dict):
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

        if base_name == "run_duel" and isinstance(output, dict):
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

        if base_name == "shell_list_directory" and isinstance(output, dict):
            summary = {
                "path": self._relative_to_template_root(str(output.get("path", "."))),
                "entries_count": output.get("entries_count", 0),
                "entries_preview": output.get("entries", [])[:12],
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "shell_search_text" and isinstance(output, dict):
            summary = {
                "query": output.get("query", ""),
                "path": output.get("path", "."),
                "match_count": output.get("match_count", 0),
                "matches": output.get("matches", [])[:8],
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "shell_read_file" and isinstance(output, dict):
            summary = {
                "path": self._relative_to_template_root(str(output.get("path", ""))),
                "line_start": output.get("line_start"),
                "line_end": output.get("line_end"),
                "content": output.get("content", ""),
                "truncated": output.get("truncated", False),
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "template_list_directory" and isinstance(output, dict):
            summary = {
                "path": output.get("path", "."),
                "entries_count": output.get("entries_count", 0),
                "entries_preview": output.get("entries", [])[:12],
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "template_search_text" and isinstance(output, dict):
            summary = {
                "query": output.get("query", ""),
                "path": output.get("path", "."),
                "match_count": output.get("match_count", 0),
                "matches": output.get("matches", [])[:8],
            }
            return self._preview(summary, max_chars=max_chars)

        if base_name == "template_read_file" and isinstance(output, dict):
            summary = {
                "path": output.get("path", ""),
                "line_start": output.get("line_start"),
                "line_end": output.get("line_end"),
                "content": output.get("content", ""),
                "truncated": output.get("truncated", False),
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
            "candidate_code": str(working_state.get("candidate_code", "")),
            "oracle_code": str(working_state.get("oracle_code", "")),
            "approach": str(working_state.get("approach", "")),
            "time_complexity": str(working_state.get("time_complexity", "")),
            "space_complexity": str(working_state.get("space_complexity", "")),
            "last_state_summary": str(working_state.get("last_state_summary", "")),
            "base_run": working_state.get("base_run_summary", {}),
            "duel_cases_count": int(working_state.get("duel_cases_count", 0)),
            "duel_case_summary": working_state.get("duel_case_summary", {}),
            "duel_case_preview": working_state.get("duel_case_preview", []),
            "duel_dataset_path": str(working_state.get("duel_dataset_path", "")),
            "duel_run": working_state.get("duel_run_summary", {}),
            "freshness": {
                "candidate_revision": int(working_state.get("candidate_revision", 0)),
                "base_run_candidate_revision": int(working_state.get("base_run_candidate_revision", -1)),
            },
            "repair_counters": {
                "base_repairs_used": int(working_state.get("base_repairs_used", 0)),
                "duel_repairs_used": int(working_state.get("duel_repairs_used", 0)),
            },
            "template_exploration": {
                "root_readme_read": bool(working_state.get("template_root_readme_read", False)),
                "last_list": working_state.get("template_last_list", {}),
                "last_search": working_state.get("template_last_search", {}),
                "last_read": working_state.get("template_last_read", {}),
            },
        }

    def _apply_decision_state_updates(self, working_state: dict[str, Any], decision) -> None:
        if decision.candidate_code.strip():
            candidate_code = decision.candidate_code
            prev_code = str(working_state.get("candidate_code", ""))
            if candidate_code != prev_code:
                working_state["candidate_code"] = candidate_code
                working_state["candidate_revision"] = int(working_state.get("candidate_revision", 0)) + 1
        if decision.oracle_code.strip():
            working_state["oracle_code"] = decision.oracle_code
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

        if base_name == "run_solution_tests":
            working_state["base_run"] = output
            working_state["base_run_summary"] = self._compact_run_result(output)
            working_state["base_run_candidate_revision"] = int(working_state.get("candidate_revision", 0))
            return

        if base_name == "generate_duel_cases":
            cases = output.get("cases", [])
            if isinstance(cases, list):
                working_state["duel_cases"] = cases
                working_state["duel_cases_count"] = len(cases)
            else:
                working_state["duel_cases"] = []
                working_state["duel_cases_count"] = 0
            working_state["duel_case_summary"] = {
                "generated_count": output.get("generated_count"),
                "source_count": output.get("source_count"),
                "seed": output.get("seed"),
                "truncated": output.get("truncated"),
                "strategy": output.get("strategy"),
            }
            return

        if base_name == "generate_duel_dataset":
            cases = output.get("cases", [])
            if isinstance(cases, list):
                working_state["duel_cases"] = cases
                working_state["duel_cases_count"] = len(cases)
                working_state["duel_case_preview"] = cases[:3]
            else:
                working_state["duel_cases"] = []
                working_state["duel_cases_count"] = 0
                working_state["duel_case_preview"] = []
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
            return

        if base_name == "run_duel":
            working_state["duel_run"] = output
            working_state["duel_run_summary"] = self._compact_duel_result(output)
            return

        if base_name == "shell_list_directory":
            working_state["template_last_list"] = {
                "path": self._relative_to_template_root(str(output.get("path", "."))),
                "entries_count": output.get("entries_count", 0),
                "entries_preview": output.get("entries", [])[:12],
            }
            return

        if base_name == "shell_search_text":
            working_state["template_last_search"] = {
                "query": output.get("query", ""),
                "path": output.get("path", "."),
                "match_count": output.get("match_count", 0),
                "matches": output.get("matches", [])[:8],
            }
            return

        if base_name == "shell_read_file":
            raw_path = str(output.get("path", ""))
            working_state["template_last_read"] = {
                "path": self._relative_to_template_root(raw_path),
                "line_start": output.get("line_start"),
                "line_end": output.get("line_end"),
                "content_preview": str(output.get("content", ""))[: min(4000, self.policy.observation_preview_chars)],
                "truncated": output.get("truncated", False),
            }
            if self._is_template_root_readme_path(raw_path):
                working_state["template_root_readme_read"] = True
            return

        if base_name == "template_list_directory":
            working_state["template_last_list"] = {
                "path": output.get("path", "."),
                "entries_count": output.get("entries_count", 0),
                "entries_preview": output.get("entries", [])[:12],
            }
            return

        if base_name == "template_search_text":
            working_state["template_last_search"] = {
                "query": output.get("query", ""),
                "path": output.get("path", "."),
                "match_count": output.get("match_count", 0),
                "matches": output.get("matches", [])[:8],
            }
            return

        if base_name == "template_read_file":
            working_state["template_last_read"] = {
                "path": output.get("path", ""),
                "line_start": output.get("line_start"),
                "line_end": output.get("line_end"),
                "content_preview": str(output.get("content", ""))[: min(4000, self.policy.observation_preview_chars)],
                "truncated": output.get("truncated", False),
            }

    @staticmethod
    def _duel_enabled(policy: SingleAgentPolicy) -> bool:
        return bool(policy.enable_duel)

    @staticmethod
    def _state_has_minimum_artifacts(state: StateName, working_state: dict[str, Any]) -> bool:
        if state == IMPLEMENT:
            return bool(str(working_state.get("candidate_code", "")).strip())

        if state == BASE_TEST:
            tested_revision = int(working_state.get("base_run_candidate_revision", -1))
            candidate_revision = int(working_state.get("candidate_revision", 0))
            return bool(working_state.get("base_run_summary")) and tested_revision == candidate_revision

        if state == DUEL_GENERATE:
            return bool(working_state.get("duel_cases"))

        if state == DUEL_VALIDATE:
            return bool(working_state.get("duel_run_summary"))

        return True

    def _move_state(self, current_state: StateName, next_state: StateName, working_state: dict[str, Any]) -> StateName:
        working_state["state_history"].append({"from": current_state, "to": next_state})
        return next_state

    def _transition_options(self, state: StateName, working_state: dict[str, Any]) -> list[StateName]:
        options = transition_options(
            state=state,
            working_state=working_state,
            enable_duel=self._duel_enabled(self.policy),
        )
        filtered: list[StateName] = []
        for item in options:
            if state == BASE_TEST and item == IMPLEMENT:
                if int(working_state.get("base_repairs_used", 0)) >= int(self.policy.max_base_repair_rounds):
                    continue
            if state == DUEL_VALIDATE and item == IMPLEMENT:
                if int(working_state.get("duel_repairs_used", 0)) >= int(self.policy.max_duel_repair_rounds):
                    continue
            filtered.append(item)
        return filtered

    def _resolve_next_state(
        self,
        *,
        current_state: StateName,
        requested_next_state: str,
        working_state: dict[str, Any],
    ) -> tuple[StateName | None, str, bool, list[StateName]]:
        options = self._transition_options(current_state, working_state)
        if current_state == FINALIZE:
            return None, "finalize_terminal", False, options
        if not options:
            return FINALIZE, "no_transition_option_force_finalize", True, options

        requested = requested_next_state.strip().lower()
        if requested and requested in set(options):
            return requested, "model_selected", False, options

        default_next = STATE_SPECS[current_state].default_next_state
        if default_next is not None and default_next in set(options):
            return default_next, "fallback_default_transition", True, options

        return options[0], "fallback_first_transition_option", True, options

    def _on_transition(
        self,
        *,
        current_state: StateName,
        next_state: StateName,
        working_state: dict[str, Any],
        problem: Problem,
    ) -> None:
        if current_state == BASE_TEST and next_state == IMPLEMENT:
            working_state["base_repairs_used"] = int(working_state.get("base_repairs_used", 0)) + 1
        if current_state == DUEL_VALIDATE and next_state == IMPLEMENT:
            working_state["duel_repairs_used"] = int(working_state.get("duel_repairs_used", 0)) + 1
        if next_state == DUEL_VALIDATE and not working_state.get("duel_cases"):
            fallback_cases = [{"input": item.input} for item in problem.tests]
            working_state["duel_cases"] = fallback_cases
            working_state["duel_cases_count"] = len(fallback_cases)
            working_state["duel_case_summary"] = {
                "generated_count": len(fallback_cases),
                "source_count": len(problem.tests),
                "seed": None,
                "truncated": False,
                "strategy": "fallback_problem_tests",
            }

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
        (output_dir / "state_machine.json").write_text(
            json.dumps(
                {
                    "schema_version": "v2",
                    "sequence": list(STATE_SEQUENCE),
                    "state_defaults": {
                        name: {
                            "allowed_tools": list(spec.allowed_tools),
                            "default_next_state": spec.default_next_state,
                        }
                        for name, spec in STATE_SPECS.items()
                    },
                    "history": working_state.get("state_history", []),
                    "base_repairs_used": int(working_state.get("base_repairs_used", 0)),
                    "duel_repairs_used": int(working_state.get("duel_repairs_used", 0)),
                },
                ensure_ascii=False,
                indent=2,
            ),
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

    def run_problem(self, problem_path: Path) -> SingleRunSummary:
        problem = self.gateway.load_problem(problem_path)
        run_id = self._build_run_id(problem.slug)
        output_dir = self.settings.outputs_dir / problem.slug / run_id
        output_dir.mkdir(parents=True, exist_ok=True)

        self._run_logger = create_run_event_logger(
            settings=self.settings,
            app_logger=self.app_logger,
            output_dir=output_dir,
            run_id=run_id,
            slug=problem.slug,
            backend=self.backend.backend_name,
            model=self.backend.model,
            llm_call_mode="state-react",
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
                "state_max_turns": self.policy.state_max_turns,
                "max_tool_errors": self.policy.max_tool_errors,
                "observation_window": self.policy.observation_window,
                "memory_top_k": self.policy.memory_top_k,
                "enable_memory_retrieval": self.policy.enable_memory_retrieval,
                "enable_duel": self.policy.enable_duel,
                "max_base_repair_rounds": self.policy.max_base_repair_rounds,
                "max_duel_repair_rounds": self.policy.max_duel_repair_rounds,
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
                "candidate_code": "",
                "candidate_revision": 0,
                "oracle_code": "",
                "approach": "",
                "time_complexity": "",
                "space_complexity": "",
                "last_state_summary": "",
                "base_repairs_used": 0,
                "duel_repairs_used": 0,
                "state_history": [],
                "output_dir": str(output_dir),
                "duel_cases": [],
                "duel_cases_count": 0,
                "template_root_readme_read": False,
                "base_run_summary": {},
                "base_run_candidate_revision": -1,
                "duel_case_summary": {},
                "duel_case_preview": [],
                "duel_dataset_path": "",
                "duel_run_summary": {},
            }

            tool_calls = 0
            tool_errors = 0
            stopped_reason = "max_steps_reached"
            final_code = ""

            current_state: StateName = ANALYZE
            state_turn = 0

            for turn_index in range(1, self.policy.max_steps + 1):
                spec = STATE_SPECS[current_state]
                available_tools = self._allowed_tool_catalog(current_state)
                transition_opts = self._transition_options(current_state, working_state)

                if state_turn >= self.policy.state_max_turns:
                    if not self._state_has_minimum_artifacts(current_state, working_state):
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="state_forced_retry",
                                tool_name="",
                                thought=f"状态 {current_state} 达到轮次上限，但尚未形成最小产物，留在当前状态继续。",
                                observation_summary="missing_minimum_state_artifacts",
                                status="ok",
                                metadata={"state": current_state},
                            )
                        )
                        state_turn = 0
                        continue
                    if current_state == FINALIZE:
                        stopped_reason = "finalize_state_turn_limit"
                        break
                    next_state, reason, _used_fallback, options = self._resolve_next_state(
                        current_state=current_state,
                        requested_next_state="",
                        working_state=working_state,
                    )
                    if next_state is None:
                        stopped_reason = "finalize_state_turn_limit"
                        break
                    self._on_transition(
                        current_state=current_state,
                        next_state=next_state,
                        working_state=working_state,
                        problem=problem,
                    )
                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="state_forced_done",
                            tool_name="",
                            thought=f"状态 {current_state} 达到轮次上限，触发强制迁移。",
                            observation_summary=reason,
                            status="ok",
                            metadata={"state": current_state, "next_state": next_state, "transition_options": options},
                        )
                    )
                    current_state = self._move_state(current_state, next_state, working_state)
                    state_turn = 0
                    continue

                try:
                    decision = self.react.decide(
                        problem=problem_payload,
                        retrieved_memories=retrieved_memories,
                        trace_tail=trace[-self.policy.observation_window :],
                        turn_index=turn_index,
                        policy=self.policy,
                        available_tools=available_tools,
                        working_state=self._prompt_working_state(working_state),
                        state_name=current_state,
                        state_goal=spec.goal,
                        state_exit_criteria=spec.exit_criteria,
                        transition_options=transition_opts,
                        state_metrics={
                            "state_turn": state_turn + 1,
                            "base_repairs_used": working_state.get("base_repairs_used", 0),
                            "duel_repairs_used": working_state.get("duel_repairs_used", 0),
                        },
                    )
                except ProtocolParseError as exc:
                    tool_errors += 1
                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="protocol_error",
                            tool_name="",
                            thought="LLM 响应不符合协议，继续当前状态重试。",
                            observation_summary=str(exc),
                            status="error",
                            metadata={"state": current_state, "error_type": "ProtocolParseError"},
                        )
                    )
                    if tool_errors > self.policy.max_tool_errors:
                        stopped_reason = "max_tool_errors_exceeded"
                        break
                    continue
                state_turn += 1
                self._apply_decision_state_updates(working_state, decision)

                if decision.action_type == "tool_call":
                    base_tool_name = self._canonical_tool_name(decision.tool_name)
                    if base_tool_name not in _ALLOWED_TOOL_NAMES or base_tool_name not in set(spec.allowed_tools):
                        tool_errors += 1
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="tool_call",
                                tool_name=decision.tool_name,
                                thought=decision.thought,
                                observation_summary=f"工具未允许: {base_tool_name}",
                                status="error",
                                metadata={"state": current_state, "error_type": "ToolNotAllowed"},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                        continue

                    try:
                        call_args = self._normalize_tool_arguments(
                            state=current_state,
                            tool_name=decision.tool_name,
                            arguments=decision.tool_arguments,
                            problem=problem,
                            working_state=working_state,
                        )
                    except Exception as exc:
                        tool_errors += 1
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="tool_call",
                                tool_name=decision.tool_name,
                                thought=decision.thought,
                                observation_summary=f"参数归一化失败: {type(exc).__name__}: {exc}",
                                status="error",
                                metadata={"state": current_state, "error_type": type(exc).__name__},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                        continue

                    result = self.gateway.call(
                        tool_name=decision.tool_name,
                        arguments=call_args,
                        call_id=f"react-{turn_index}",
                    )
                    tool_calls += 1

                    if result.success:
                        self._on_tool_success(decision.tool_name, result.output, working_state)
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="tool_call",
                                tool_name=decision.tool_name,
                                thought=decision.thought,
                                observation_summary=self._summarize_tool_output(decision.tool_name, result.output),
                                status="ok",
                                metadata={
                                    "state": current_state,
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
                                tool_name=decision.tool_name,
                                thought=decision.thought,
                                observation_summary=f"{err_type}: {err_msg}",
                                status="error",
                                metadata={"state": current_state, "error_type": err_type, "error_msg": err_msg},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                    continue

                if decision.action_type == "state_done":
                    if current_state == IMPLEMENT and not decision.candidate_code.strip():
                        tool_errors += 1
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="state_done",
                                tool_name="",
                                thought=decision.thought,
                                observation_summary="implement 状态结束前必须提供 candidate_code。",
                                status="error",
                                metadata={"state": current_state, "error_type": "MissingCandidateCode"},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                        continue
                    if current_state == IMPLEMENT and not bool(working_state.get("template_root_readme_read", False)):
                        tool_errors += 1
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="state_done",
                                tool_name="",
                                thought=decision.thought,
                                observation_summary="implement 状态结束前必须先读取 templates 根目录 README.md。",
                                status="error",
                                metadata={"state": current_state, "error_type": "MissingTemplateReadme"},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                        continue

                    if current_state == BASE_TEST:
                        tested_revision = int(working_state.get("base_run_candidate_revision", -1))
                        candidate_revision = int(working_state.get("candidate_revision", 0))
                        has_base_summary = bool(working_state.get("base_run_summary"))
                        if (not has_base_summary) or tested_revision != candidate_revision:
                            tool_errors += 1
                            trace.append(
                                ReactTraceEntry(
                                    turn_index=turn_index,
                                    action_type="state_done",
                                    tool_name="",
                                    thought=decision.thought,
                                    observation_summary="base_test 状态迁移前必须先对当前 candidate_code 执行 run_solution_tests。",
                                    status="error",
                                    metadata={
                                        "state": current_state,
                                        "error_type": "StaleBaseRun",
                                        "candidate_revision": candidate_revision,
                                        "base_run_candidate_revision": tested_revision,
                                    },
                                )
                            )
                            if tool_errors > self.policy.max_tool_errors:
                                stopped_reason = "max_tool_errors_exceeded"
                                break
                            continue

                    working_state["last_state_summary"] = decision.state_summary
                    next_state, reason, used_fallback, options = self._resolve_next_state(
                        current_state=current_state,
                        requested_next_state=decision.next_state,
                        working_state=working_state,
                    )
                    if next_state is not None:
                        self._on_transition(
                            current_state=current_state,
                            next_state=next_state,
                            working_state=working_state,
                            problem=problem,
                        )
                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="state_done",
                            tool_name="",
                            thought=decision.thought,
                            observation_summary=decision.state_summary,
                            status="ok",
                            metadata={
                                "state": current_state,
                                "requested_next_state": decision.next_state,
                                "next_state": next_state,
                                "reason": reason,
                                "transition_options": options,
                                "transition_fallback_used": used_fallback,
                            },
                        )
                    )

                    if current_state == FINALIZE or next_state is None:
                        stopped_reason = "finalize_state_done"
                        break

                    current_state = self._move_state(current_state, next_state, working_state)
                    state_turn = 0
                    continue

                if decision.action_type == "final_answer":
                    if current_state != FINALIZE:
                        tool_errors += 1
                        trace.append(
                            ReactTraceEntry(
                                turn_index=turn_index,
                                action_type="final_answer",
                                tool_name="",
                                thought=decision.thought,
                                observation_summary="仅 finalize 状态允许 final_answer",
                                status="error",
                                metadata={"state": current_state, "error_type": "FinalAnswerOutsideFinalize"},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                        continue

                    final_code = decision.final_code
                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="final_answer",
                            tool_name="",
                            thought=decision.thought,
                            observation_summary="最终答案已产出",
                            status="ok",
                            metadata={"state": current_state},
                        )
                    )
                    if current_state == FINALIZE:
                        stopped_reason = "final_answer"
                        break

            if not final_code.strip():
                final_code = str(working_state.get("candidate_code", ""))
                if final_code.strip():
                    if stopped_reason == "max_steps_reached":
                        stopped_reason = "fallback_candidate_code"
                else:
                    final_code = self._placeholder_code(problem.function_name)
                    stopped_reason = "fallback_placeholder_code"

            final_run = self.gateway.run_solution(
                code=final_code,
                function_name=problem.function_name,
                tests=problem.tests,
                timeout_seconds=float(self.settings.timeout_seconds),
            )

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
