from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from activity_log import NOOP_EVENT_LOGGER, create_run_event_logger, setup_application_logger
from multi_agent.llm.backend import BaseLLMBackend
from multi_agent.model import Problem, RunResult
from execution.workspace_tools.layout import RunWorkspace

from ..llm.backend import build_backend
from ..errors import ProtocolParseError
from ..tools.gateway import ToolGateway
from ..model import ReactAgentSettings, ReactTraceEntry, SingleAgentPolicy, SingleRunSummary
from .react_loop_agent import ReActLoopAgent
from .risk_tracker import RiskTracker
from .runtime.compact import compact_run_result, preview, summarize_tool_output
from .runtime.normalize import build_memory_query, normalize_tool_arguments
from .runtime.state import apply_decision_state_updates, on_tool_success, prompt_working_state
from .runtime.io import (
    inject_gateway_runtime_context,
    placeholder_code,
    read_workspace_solution,
    workspace_solution_path,
    write_artifacts,
)
from ..tools.tool_catalog import (
    build_allowed_tool_catalog,
    canonical_tool_name,
    load_tool_allowlist,
    select_allowed_tool_names,
)


class _LoopState:
    """ReAct 循环的可变状态。"""

    def __init__(self, working_state: dict[str, Any] | None = None) -> None:
        self.trace: list[ReactTraceEntry] = []
        self.working_state: dict[str, Any] = working_state if working_state is not None else {}
        self.tool_calls: int = 0
        self.tool_errors: int = 0
        self.stopped_reason: str = "max_steps_reached"
        self.final_code: str = ""
        self.risk_metrics: RiskTracker = RiskTracker()


class ReactAgentRunner:
    """react_agent 的单 ReAct loop 运行器。

    约束：
    - 不做外部编排（无状态机）。
    - 只负责：构建上下文 -> 请求模型 -> 执行工具 -> 追加观测 -> 继续循环 -> 预算控制。
    """

    def __init__(
        self,
        settings: ReactAgentSettings,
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
            prompt_profile=getattr(settings, "react_agent_prompt_profile", "default"),
            prompt_config_path=getattr(settings, "react_agent_prompt_config_path", "") or None,
            debug_tag="react_agent.debug.react-loop" if self._debug_enabled else "",
        )

        self.app_logger = setup_application_logger(settings, logger_namespace="react_agent")
        self._run_logger = NOOP_EVENT_LOGGER
        self._base_allowed_tool_names = load_tool_allowlist(
            profile=str(getattr(self.settings, "react_agent_tool_allowlist_profile", "default") or "default"),
            config_path=str(getattr(self.settings, "react_agent_tool_allowlist_path", "") or ""),
        )

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------

    def _log(self, event_name: str, level: str = "INFO", **fields: Any) -> None:
        self._run_logger.event(event_name, level=level, **fields)

    @staticmethod
    def _build_run_id(slug: str) -> str:
        return f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{slug}"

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
    ) -> dict[str, Any]:
        return normalize_tool_arguments(
            tool_name=tool_name,
            arguments=arguments,
            problem=problem,
            working_state=working_state,
            settings=self.settings,
            policy=self.policy,
            canonicalize=canonical_tool_name,
        )

    def _summarize_tool_output(self, tool_name: str, output: Any) -> str:
        return summarize_tool_output(
            tool_name=tool_name,
            output=output,
            observation_preview_chars=int(self.policy.observation_preview_chars),
            canonicalize=canonical_tool_name,
        )

    def _collect_memories(self, problem: Problem) -> list[dict[str, Any]]:
        if not self.policy.enable_memory_retrieval:
            return []
        memories = self.gateway.retrieve_memories(
            query_text=build_memory_query(problem),
            top_k=self.policy.memory_top_k,
        )
        return [item.to_prompt_payload() for item in memories]

    def _on_tool_success(self, tool_name: str, output: Any, working_state: dict[str, Any]) -> None:
        on_tool_success(
            tool_name=tool_name,
            output=output,
            working_state=working_state,
            canonicalize=canonical_tool_name,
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
            prompt_working_state_builder=prompt_working_state,
            log_jsonl_per_run=bool(self.settings.log_jsonl_per_run),
        )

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

    # ------------------------------------------------------------------
    # run_problem 拆分
    # ------------------------------------------------------------------

    def _init_working_state(self, output_dir: Path) -> dict[str, Any]:
        return {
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

    def _execute_tool_call(
        self,
        *,
        decision: Any,
        turn_index: int,
        problem: Problem,
        state: _LoopState,
        allowed_tool_names: set[str],
    ) -> None:
        """处理 tool_call 类型的决策。更新 state 并返回。"""
        base_tool_name = canonical_tool_name(decision.tool_name)
        if base_tool_name not in allowed_tool_names:
            state.tool_errors += 1
            state.risk_metrics.inc("tool_not_allowed")
            state.trace.append(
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
            return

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
                working_state=state.working_state,
            )
            call_args.setdefault("__audit_step__", turn_index)
            call_args.setdefault("__call_id__", f"react-{turn_index}")
        except Exception as exc:
            state.tool_errors += 1
            state.risk_metrics.inc("tool_normalize_errors")
            state.trace.append(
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
            return

        result = self.gateway.call(
            tool_name=base_tool_name,
            arguments=call_args,
            call_id=f"react-{turn_index}",
        )
        state.tool_calls += 1
        if base_tool_name == "workspace_leetcode_submit":
            state.risk_metrics.inc("submission_attempts")

        if result.success:
            if isinstance(result.output, dict) and bool(result.output.get("sandbox_degraded", False)):
                state.risk_metrics.inc("sandbox_degrade_events")
            self._on_tool_success(base_tool_name, result.output, state.working_state)
            state.trace.append(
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
            state.tool_errors += 1
            err_type = result.error.error_type if result.error else "ToolInvocationError"
            err_msg = result.error.message if result.error else "工具调用失败"
            state.trace.append(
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

    def _handle_final_answer(
        self,
        *,
        decision: Any,
        turn_index: int,
        problem: Problem,
        output_dir: Path,
        state: _LoopState,
        require_online_accept: bool,
    ) -> bool:
        """处理 final_answer 类型的决策。返回 True 表示应 break 循环。"""
        if decision.final_code.strip():
            ws_path = workspace_solution_path(output_dir)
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
            ws = dict(state.working_state.get("workspace", {}))
            ws["solution_written"] = True
            state.working_state["workspace"] = ws

        state.trace.append(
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

        final_check_result = self.gateway.call(
            tool_name="workspace_run_solution_tests",
            arguments={
                "timeout_seconds": float(self.settings.timeout_seconds),
                "__audit_step__": turn_index,
                "__call_id__": f"react-{turn_index}-final-check",
            },
            call_id=f"react-{turn_index}-final-check",
        )
        state.tool_calls += 1
        if final_check_result.success and isinstance(final_check_result.output, dict):
            self._on_tool_success("workspace_run_solution_tests", final_check_result.output, state.working_state)

        if (
            final_check_result.success
            and isinstance(final_check_result.output, dict)
            and bool(final_check_result.output.get("all_passed", False))
        ):
            if require_online_accept:
                online = state.working_state.get("online_submission_summary", {})
                accepted = bool(online.get("accepted", False)) if isinstance(online, dict) else False
                if accepted:
                    state.final_code = self._read_workspace_solution(output_dir)
                    state.stopped_reason = "final_answer"
                    return True

                state.tool_errors += 1
                state.trace.append(
                    ReactTraceEntry(
                        turn_index=turn_index,
                        action_type="final_answer_rejected",
                        tool_name="",
                        thought="本地样例通过，但在线未通过或未提交，继续修复。",
                        observation_summary=preview(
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
                return False

            state.final_code = self._read_workspace_solution(output_dir)
            state.stopped_reason = "final_answer"
            return True

        # 测试未通过
        state.tool_errors += 1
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
        state.working_state["base_run"] = failed_payload
        state.working_state["base_run_summary"] = compact_run_result(failed_payload)
        state.trace.append(
            ReactTraceEntry(
                turn_index=turn_index,
                action_type="final_answer_rejected",
                tool_name="",
                thought="本地样例未通过，继续修复。",
                observation_summary=preview(
                    compact_run_result(failed_payload),
                    max_chars=self.policy.observation_preview_chars,
                ),
                status="error",
                metadata={"error_type": "FinalAnswerNotPassed"},
            )
        )
        return False

    def _run_react_loop(
        self,
        *,
        problem: Problem,
        problem_payload: dict[str, Any],
        retrieved_memories: list[dict[str, Any]],
        output_dir: Path,
        require_online_accept: bool,
    ) -> _LoopState:
        """执行 ReAct 循环，返回最终状态。"""
        state = _LoopState(working_state=self._init_working_state(output_dir))

        for turn_index in range(1, self.policy.max_steps + 1):
            allowed_tool_names = self._allowed_tool_names()
            available_tools = self._allowed_tool_catalog()
            loop_metrics = {
                "tool_calls": state.tool_calls,
                "tool_errors": state.tool_errors,
                "steps_remaining": self.policy.max_steps - turn_index + 1,
                "require_online_accept": bool(require_online_accept),
            }

            try:
                decision = self.react.decide(
                    problem=problem_payload,
                    retrieved_memories=retrieved_memories,
                    trace_tail=state.trace[-self.policy.observation_window :],
                    turn_index=turn_index,
                    policy=self.policy,
                    available_tools=available_tools,
                    working_state=prompt_working_state(state.working_state),
                    loop_metrics=loop_metrics,
                )
            except ProtocolParseError as exc:
                state.tool_errors += 1
                state.risk_metrics.inc("protocol_errors")
                state.trace.append(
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
                if state.tool_errors > self.policy.max_tool_errors:
                    state.stopped_reason = "max_tool_errors_exceeded"
                    break
                continue

            apply_decision_state_updates(state.working_state, decision)

            if decision.action_type == "tool_call":
                self._execute_tool_call(
                    decision=decision,
                    turn_index=turn_index,
                    problem=problem,
                    state=state,
                    allowed_tool_names=allowed_tool_names,
                )
                if state.tool_errors > self.policy.max_tool_errors:
                    state.stopped_reason = "max_tool_errors_exceeded"
                    break
                continue

            if decision.action_type == "final_answer":
                should_break = self._handle_final_answer(
                    decision=decision,
                    turn_index=turn_index,
                    problem=problem,
                    output_dir=output_dir,
                    state=state,
                    require_online_accept=require_online_accept,
                )
                if should_break:
                    break
                if state.tool_errors > self.policy.max_tool_errors:
                    state.stopped_reason = "max_tool_errors_exceeded"
                    break
                continue

        return state

    def _resolve_final_code(self, problem: Problem, output_dir: Path, state: _LoopState) -> None:
        """在循环结束后解析最终代码（fallback 逻辑）。"""
        if not state.final_code.strip():
            state.final_code = self._read_workspace_solution(output_dir)
            if state.final_code.strip():
                if state.stopped_reason == "max_steps_reached":
                    state.stopped_reason = "fallback_workspace_solution"
            else:
                state.final_code = placeholder_code(problem.function_name)
                state.stopped_reason = "fallback_placeholder_code"

    def _build_summary(
        self,
        *,
        run_id: str,
        problem: Problem,
        output_dir: Path,
        final_run: RunResult,
        state: _LoopState,
    ) -> SingleRunSummary:
        online_summary = state.working_state.get("online_submission_summary", {})
        if not isinstance(online_summary, dict):
            online_summary = {}

        return SingleRunSummary(
            run_id=run_id,
            slug=problem.slug,
            title=problem.title,
            backend=self.backend.backend_name,
            model=self.backend.model,
            output_dir=str(output_dir),
            final_passed=final_run.all_passed,
            final_pass_count=final_run.passed_count,
            total_tests=final_run.total,
            steps_taken=len(state.trace),
            tool_calls=state.tool_calls,
            tool_errors=state.tool_errors,
            stopped_reason=state.stopped_reason,
            online_attempted=int(state.risk_metrics.submission_attempts) > 0,
            online_accepted=bool(online_summary.get("accepted", False)),
            online_status_msg=str(online_summary.get("status_msg", "") or ""),
            online_submission_id=str(online_summary.get("submission_id", "") or ""),
            risk_metrics=state.risk_metrics.to_dict(),
        )

    # ------------------------------------------------------------------
    # 入口方法
    # ------------------------------------------------------------------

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
            self.backend.set_event_logger(self._run_logger.bind(agent="llm", debug_tag="react_agent.debug.llm"))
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

            state = self._run_react_loop(
                problem=problem,
                problem_payload=problem_payload,
                retrieved_memories=retrieved_memories,
                output_dir=output_dir,
                require_online_accept=require_online_accept,
            )

            self._resolve_final_code(problem, output_dir, state)

            final_run = self.gateway.run_solution(
                code=state.final_code,
                function_name=problem.function_name,
                tests=problem.tests,
                timeout_seconds=float(self.settings.timeout_seconds),
            )

            summary = self._build_summary(
                run_id=run_id,
                problem=problem,
                output_dir=output_dir,
                final_run=final_run,
                state=state,
            )

            self._write_artifacts(
                output_dir=output_dir,
                problem=problem,
                trace=state.trace,
                retrieved_memories=retrieved_memories,
                final_code=state.final_code,
                final_run=final_run,
                summary=summary,
                working_state=state.working_state,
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
