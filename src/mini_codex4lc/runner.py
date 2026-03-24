from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from activity_log import NOOP_EVENT_LOGGER, create_run_event_logger, setup_application_logger
from leetcode_multi_agent.llm import BaseLLMBackend
from leetcode_multi_agent.model import Problem, RunResult
from execution.workspace_tools.layout import RunWorkspace

from .backend import build_backend
from .errors import ProtocolParseError
from .gateway import ToolGateway
from .model import MiniCodexSettings, ReactTraceEntry, SingleAgentPolicy, SingleRunSummary
from .react_loop_agent import ReActLoopAgent
from .risk_tracker import RiskTracker
from .runtime_helpers import (
    apply_decision_state_updates,
    build_memory_query,
    compact_duel_result,
    compact_run_result,
    normalize_tool_arguments,
    on_tool_success,
    preview,
    prompt_working_state,
    summarize_tool_output,
)
from .runtime_io import (
    inject_gateway_runtime_context,
    placeholder_code,
    read_workspace_solution,
    workspace_solution_path,
    write_artifacts,
)
from .tool_catalog import (
    build_allowed_tool_catalog,
    canonical_tool_name,
    load_tool_allowlist,
    select_allowed_tool_names,
)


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
    def _canonical_tool_name(tool_name: str) -> str:
        return canonical_tool_name(tool_name)

    @staticmethod
    def _preview(value: Any, max_chars: int) -> str:
        return preview(value, max_chars=max_chars)

    @classmethod
    def _load_tool_allowlist(cls, *, profile: str, config_path: str) -> set[str]:
        _ = cls
        return load_tool_allowlist(profile=profile, config_path=config_path)

    def _allowed_tool_catalog(self) -> list[dict[str, Any]]:
        return build_allowed_tool_catalog(
            available_tools=self.gateway.list_available_tools(),
            allowed_tools=self._allowed_tool_names(),
        )

    def _allowed_tool_names(self) -> set[str]:
        return select_allowed_tool_names(
            base_allowed_tools=self._base_allowed_tool_names,
            enable_duel=bool(self.policy.enable_duel),
            enable_memory_retrieval=bool(self.policy.enable_memory_retrieval),
        )

    def _normalize_tool_arguments(
        self,
        *,
        tool_name: str,
        arguments: dict[str, Any],
        problem: Problem,
        working_state: dict[str, Any],
        output_dir: Path,
    ) -> dict[str, Any]:
        _ = output_dir
        return normalize_tool_arguments(
            tool_name=tool_name,
            arguments=arguments,
            problem=problem,
            working_state=working_state,
            settings=self.settings,
            policy=self.policy,
            canonicalize=self._canonical_tool_name,
        )

    def _summarize_tool_output(self, tool_name: str, output: Any) -> str:
        return summarize_tool_output(
            tool_name=tool_name,
            output=output,
            observation_preview_chars=int(self.policy.observation_preview_chars),
            canonicalize=self._canonical_tool_name,
        )

    def _collect_memories(self, problem: Problem) -> list[dict[str, Any]]:
        if not self.policy.enable_memory_retrieval:
            return []
        memories = self.gateway.retrieve_memories(
            query_text=build_memory_query(problem),
            top_k=self.policy.memory_top_k,
        )
        return [item.to_prompt_payload() for item in memories]

    @staticmethod
    def _compact_run_result(run_payload: dict[str, Any], failed_top_k: int = 2) -> dict[str, Any]:
        return compact_run_result(run_payload, failed_top_k=failed_top_k)

    @staticmethod
    def _compact_duel_result(duel_payload: dict[str, Any]) -> dict[str, Any]:
        return compact_duel_result(duel_payload)

    def _prompt_working_state(self, working_state: dict[str, Any]) -> dict[str, Any]:
        return prompt_working_state(working_state)

    def _apply_decision_state_updates(self, working_state: dict[str, Any], decision) -> None:
        apply_decision_state_updates(working_state, decision)

    def _on_tool_success(self, tool_name: str, output: Any, working_state: dict[str, Any]) -> None:
        on_tool_success(
            tool_name=tool_name,
            output=output,
            working_state=working_state,
            canonicalize=self._canonical_tool_name,
        )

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
        write_artifacts(
            output_dir=output_dir,
            problem=problem,
            trace=trace,
            retrieved_memories=retrieved_memories,
            final_code=final_code,
            final_run=final_run,
            summary=summary,
            working_state=working_state,
            prompt_working_state_builder=self._prompt_working_state,
            log_jsonl_per_run=bool(self.settings.log_jsonl_per_run),
        )

    @staticmethod
    def _placeholder_code(function_name: str) -> str:
        return placeholder_code(function_name)

    @staticmethod
    def _workspace_solution_path(output_dir: Path) -> Path:
        return workspace_solution_path(output_dir)

    def _read_workspace_solution(self, output_dir: Path) -> str:
        return read_workspace_solution(
            output_dir=output_dir,
            on_warning=lambda event, fields: self._log(event, level="WARNING", **fields),
        )

    def _maybe_set_gateway_runtime_context(self, *, run_id: str, output_dir: Path, problem: Problem) -> None:
        inject_gateway_runtime_context(
            gateway=self.gateway,
            run_id=run_id,
            output_dir=output_dir,
            problem=problem,
            on_warning=lambda event, fields: self._log(event, level="WARNING", **fields),
        )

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
            risk_metrics = RiskTracker()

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
                    risk_metrics.inc("protocol_errors")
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
                        risk_metrics.inc("tool_not_allowed")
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
                        risk_metrics.inc("tool_normalize_errors")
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
                        risk_metrics.inc("submission_attempts")

                    if result.success:
                        if isinstance(result.output, dict) and bool(result.output.get("sandbox_degraded", False)):
                            risk_metrics.inc("sandbox_degrade_events")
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
                online_attempted=int(risk_metrics.submission_attempts) > 0,
                online_accepted=bool(online_summary.get("accepted", False)),
                online_status_msg=str(online_summary.get("status_msg", "") or ""),
                online_submission_id=str(online_summary.get("submission_id", "") or ""),
                risk_metrics=risk_metrics.to_dict(),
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
