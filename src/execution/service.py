from __future__ import annotations

from pathlib import Path
from typing import Protocol

from activity_log import EventLogger, NOOP_EVENT_LOGGER
from leetcode_multi_agent.model import RunResult, TestCase
from .code_runner import run_python_solution
from .policy import AgentRuntimeSettings, SandboxPolicy
from .test_script_runner import TestScriptExecutionResult, execute_test_generator_script


class ExecutionService(Protocol):
    def run_solution(
        self,
        code: str,
        function_name: str,
        tests: list[TestCase],
        timeout_seconds: float | None = None,
    ) -> RunResult:
        ...

    def run_test_generator(
        self,
        script_path: Path,
        timeout_seconds: float | None = None,
    ) -> TestScriptExecutionResult:
        ...


class SandboxExecutionService:
    def __init__(
        self,
        sandbox_policy: SandboxPolicy,
        agent_settings: AgentRuntimeSettings,
        event_logger: EventLogger | None = None,
    ):
        self.sandbox_policy = sandbox_policy
        self.agent_settings = agent_settings
        self.event_logger = event_logger or NOOP_EVENT_LOGGER.bind(component="execution")

    def set_event_logger(self, event_logger: EventLogger | None) -> None:
        self.event_logger = event_logger or NOOP_EVENT_LOGGER.bind(component="execution")

    def run_solution(
        self,
        code: str,
        function_name: str,
        tests: list[TestCase],
        timeout_seconds: float | None = None,
    ) -> RunResult:
        self.event_logger.event(
            "execution.run_solution.start",
            status="start",
            function_name=function_name,
            tests_count=len(tests),
        )
        timeout = (
            float(timeout_seconds)
            if timeout_seconds is not None
            else float(self.agent_settings.timeout_seconds)
        )
        result = run_python_solution(
            code=code,
            function_name=function_name,
            tests=tests,
            timeout_seconds=timeout,
            policy=self.sandbox_policy,
        )
        self.event_logger.event(
            "execution.run_solution.end",
            status="ok",
            function_name=function_name,
            tests_count=len(tests),
            passed_count=result.passed_count,
            total=result.total,
            duration_ms=round(result.elapsed_ms, 2),
            runtime_error_type=result.runtime_error_type or None,
        )
        return result

    def run_test_generator(
        self,
        script_path: Path,
        timeout_seconds: float | None = None,
    ) -> TestScriptExecutionResult:
        self.event_logger.event(
            "execution.run_test_generator.start",
            status="start",
            script_path=str(script_path),
        )
        timeout = (
            float(timeout_seconds)
            if timeout_seconds is not None
            else float(self.agent_settings.generated_test_timeout_seconds)
        )
        result = execute_test_generator_script(
            script_path=script_path,
            timeout_seconds=timeout,
            policy=self.sandbox_policy,
        )
        self.event_logger.event(
            "execution.run_test_generator.end",
            status="ok" if result.error is None else "error",
            script_path=str(script_path),
            tests_count=len(result.tests),
            error_type=result.error.error_type if result.error else None,
            error_msg=result.error.message if result.error else None,
        )
        return result
