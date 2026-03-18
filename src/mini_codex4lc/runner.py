from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from activity_log import NOOP_EVENT_LOGGER, create_run_event_logger, setup_application_logger
from leetcode_multi_agent.llm import BaseLLMBackend
from leetcode_multi_agent.model import Problem, RunResult

from .backend import build_backend
from .errors import MiniCodexError
from .gateway import ToolGateway
from .model import MiniCodexSettings, PlanResult, ReactTraceEntry, SingleAgentPolicy, SingleRunSummary
from .planner_agent import PlannerAgent
from .react_agent import ReActAgent

_ALLOWED_TOOL_NAMES = {
    "run_solution_tests",
    "retrieve_memories",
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

        self.planner = PlannerAgent(
            self.backend,
            temperature=settings.temperature,
            prompt_profile=getattr(settings, "mini_codex4lc_prompt_profile", "default"),
            prompt_config_path=getattr(settings, "mini_codex4lc_prompt_config_path", "") or None,
            debug_tag="mini_codex4lc.debug.planner" if self._debug_enabled else "",
        )
        self.react = ReActAgent(
            self.backend,
            temperature=settings.temperature,
            prompt_profile=getattr(settings, "mini_codex4lc_prompt_profile", "default"),
            prompt_config_path=getattr(settings, "mini_codex4lc_prompt_config_path", "") or None,
            debug_tag="mini_codex4lc.debug.react" if self._debug_enabled else "",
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
        catalog: list[dict[str, Any]] = []
        for item in self.gateway.list_available_tools():
            name = self._canonical_tool_name(str(item.get("name", "")))
            if name not in _ALLOWED_TOOL_NAMES:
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

        return payload

    def _summarize_tool_output(self, tool_name: str, output: Any) -> str:
        base_name = self._canonical_tool_name(tool_name)
        max_chars = self.policy.observation_preview_chars

        if base_name == "run_solution_tests" and isinstance(output, dict):
            summary = {
                "total": output.get("total"),
                "passed_count": output.get("passed_count"),
                "failed_count": output.get("failed_count"),
                "pass_ratio": output.get("pass_ratio"),
                "elapsed_ms": output.get("elapsed_ms"),
                "runtime_error_type": output.get("runtime_error_type"),
                "runtime_error": output.get("runtime_error"),
            }
            results = output.get("results", [])
            if isinstance(results, list):
                failed = [item for item in results if isinstance(item, dict) and not bool(item.get("passed", False))]
                summary["failed_samples"] = failed[:2]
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

    def _write_artifacts(
        self,
        *,
        output_dir: Path,
        problem: Problem,
        plan: PlanResult,
        trace: list[ReactTraceEntry],
        retrieved_memories: list[dict[str, Any]],
        final_code: str,
        final_run: RunResult,
        summary: SingleRunSummary,
        working_state: dict[str, Any],
    ) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)

        (output_dir / "solution.py").write_text(final_code, encoding="utf-8")
        (output_dir / "plan.json").write_text(
            json.dumps(plan.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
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
                    "plan": plan.to_dict(),
                    "working_state": working_state,
                    "retrieved_memories": retrieved_memories,
                    "final_run": final_run.to_dict(),
                    "trace_size": len(trace),
                    "logs": {
                        "run_jsonl": str(output_dir / "logs" / "run.jsonl") if self.settings.log_jsonl_per_run else None,
                    },
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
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
            llm_call_mode="react",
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
            plan = self.planner.plan(
                problem=problem_payload,
                retrieved_memories=retrieved_memories,
                policy=self.policy,
            )
            self._log("planner.end", status="ok", steps=len(plan.steps))

            trace: list[ReactTraceEntry] = []
            available_tools = self._allowed_tool_catalog()
            working_state: dict[str, Any] = {
                "candidate_code": "",
                "approach": "",
                "time_complexity": "",
                "space_complexity": "",
            }

            tool_calls = 0
            tool_errors = 0
            stopped_reason = "max_steps_reached"
            final_code = ""

            for turn_index in range(1, self.policy.max_steps + 1):
                decision = self.react.decide(
                    problem=problem_payload,
                    plan=plan,
                    retrieved_memories=retrieved_memories,
                    trace_tail=trace[-self.policy.observation_window :],
                    turn_index=turn_index,
                    policy=self.policy,
                    available_tools=available_tools,
                    working_state=working_state,
                )

                if decision.candidate_code.strip():
                    working_state["candidate_code"] = decision.candidate_code
                if decision.approach.strip():
                    working_state["approach"] = decision.approach
                if decision.time_complexity.strip():
                    working_state["time_complexity"] = decision.time_complexity
                if decision.space_complexity.strip():
                    working_state["space_complexity"] = decision.space_complexity

                if decision.action_type == "final_answer":
                    final_code = decision.final_code
                    if decision.approach.strip():
                        working_state["approach"] = decision.approach
                    if decision.time_complexity.strip():
                        working_state["time_complexity"] = decision.time_complexity
                    if decision.space_complexity.strip():
                        working_state["space_complexity"] = decision.space_complexity

                    trace.append(
                        ReactTraceEntry(
                            turn_index=turn_index,
                            action_type="final_answer",
                            tool_name="",
                            thought=decision.thought,
                            observation_summary="最终答案已产出",
                            status="ok",
                            metadata={},
                        )
                    )
                    stopped_reason = "final_answer"
                    break

                base_tool_name = self._canonical_tool_name(decision.tool_name)
                if base_tool_name not in _ALLOWED_TOOL_NAMES:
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
                            metadata={
                                "error_type": err_type,
                                "error_msg": err_msg,
                            },
                        )
                    )
                    if tool_errors > self.policy.max_tool_errors:
                        stopped_reason = "max_tool_errors_exceeded"
                        break

            if not final_code.strip():
                final_code = str(working_state.get("candidate_code", ""))
                if final_code.strip():
                    stopped_reason = "fallback_candidate_code"
                else:
                    raise MiniCodexError("ReAct 循环未产出 final_code")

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
                plan=plan,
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
