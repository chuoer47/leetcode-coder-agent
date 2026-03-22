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
from .model import MiniCodexSettings, ReactTraceEntry, SingleAgentPolicy, SingleRunSummary
from .react_loop_agent import ReActLoopAgent

_ALLOWED_TOOL_NAMES = {
    "run_solution_tests",
    "retrieve_memories",
    "generate_duel_cases",
    "generate_duel_dataset",
    "run_duel",
    "template_retrieve",
}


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

    def _allowed_tool_catalog(self) -> list[dict[str, Any]]:
        allowed_tools = self._allowed_tool_names()
        catalog: list[dict[str, Any]] = []
        for item in self.gateway.list_available_tools():
            name = self._canonical_tool_name(str(item.get("name", "")))
            if name not in allowed_tools:
                continue
            catalog.append(
                {
                    "name": name,
                    "description": str(item.get("description", "")).strip(),
                    "readonly": bool(item.get("readonly", True)),
                }
            )
        return catalog

    def _allowed_tool_names(self) -> set[str]:
        allowed = set(_ALLOWED_TOOL_NAMES)
        if not bool(self.policy.enable_duel):
            allowed.discard("generate_duel_cases")
            allowed.discard("generate_duel_dataset")
            allowed.discard("run_duel")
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
                duel_cases = [{"input": item.input} for item in problem.tests]
            payload["candidate_code"] = candidate_code
            payload["oracle_code"] = oracle_code
            payload.setdefault("function_name", problem.function_name)
            payload["cases"] = duel_cases
            payload.setdefault("top_k", int(self.policy.duel_top_k))
            payload.setdefault("timeout_seconds", float(self.settings.generated_test_timeout_seconds))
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
            "candidate_code": str(working_state.get("candidate_code", "")),
            "oracle_code": str(working_state.get("oracle_code", "")),
            "approach": str(working_state.get("approach", "")),
            "time_complexity": str(working_state.get("time_complexity", "")),
            "space_complexity": str(working_state.get("space_complexity", "")),
            "base_run": working_state.get("base_run_summary", {}),
            "duel_cases_count": int(working_state.get("duel_cases_count", 0)),
            "duel_case_summary": working_state.get("duel_case_summary", {}),
            "duel_case_preview": working_state.get("duel_case_preview", []),
            "duel_dataset_path": str(working_state.get("duel_dataset_path", "")),
            "duel_run": working_state.get("duel_run_summary", {}),
            "template_retrieval": {
                "message": str(working_state.get("template_message", "")),
                "count": int(working_state.get("template_count", 0)),
                "templates": working_state.get("template_codes", []),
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
                "output_dir": str(output_dir),
                "duel_cases": [],
                "duel_cases_count": 0,
                "template_codes": [],
                "template_count": 0,
                "template_message": "",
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

            for turn_index in range(1, self.policy.max_steps + 1):
                allowed_tool_names = self._allowed_tool_names()
                available_tools = self._allowed_tool_catalog()
                loop_metrics = {
                    "tool_calls": tool_calls,
                    "tool_errors": tool_errors,
                    "steps_remaining": self.policy.max_steps - turn_index + 1,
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
                        call_args = self._normalize_tool_arguments(
                            tool_name=decision.tool_name,
                            arguments=decision.tool_arguments,
                            problem=problem,
                            working_state=working_state,
                            output_dir=output_dir,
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
                                metadata={"error_type": type(exc).__name__},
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
                                metadata={"error_type": err_type, "error_msg": err_msg},
                            )
                        )
                        if tool_errors > self.policy.max_tool_errors:
                            stopped_reason = "max_tool_errors_exceeded"
                            break
                    continue

                if decision.action_type == "final_answer":
                    final_code = decision.final_code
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

                    # 最薄完成性判断：final_code 必须通过本地样例，否则继续循环让模型修复。
                    final_check = self.gateway.run_solution(
                        code=final_code,
                        function_name=problem.function_name,
                        tests=problem.tests,
                        timeout_seconds=float(self.settings.timeout_seconds),
                    )
                    if final_check.all_passed:
                        stopped_reason = "final_answer"
                        break

                    tool_errors += 1
                    failed_payload = final_check.to_dict()
                    working_state["base_run"] = failed_payload
                    working_state["base_run_summary"] = self._compact_run_result(failed_payload)
                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="final_answer_rejected",
                            tool_name="",
                            thought="本地样例未通过，继续修复。",
                            observation_summary=self._preview(
                                self._compact_run_result(final_check.to_dict()),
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
