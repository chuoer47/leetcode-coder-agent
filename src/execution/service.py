from __future__ import annotations

from pathlib import Path
from typing import Protocol

from leetcode_multi_agent.models import RunResult, TestCase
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
    def __init__(self, sandbox_policy: SandboxPolicy, agent_settings: AgentRuntimeSettings):
        self.sandbox_policy = sandbox_policy
        self.agent_settings = agent_settings

    def run_solution(
        self,
        code: str,
        function_name: str,
        tests: list[TestCase],
        timeout_seconds: float | None = None,
    ) -> RunResult:
        timeout = (
            float(timeout_seconds)
            if timeout_seconds is not None
            else float(self.agent_settings.timeout_seconds)
        )
        return run_python_solution(
            code=code,
            function_name=function_name,
            tests=tests,
            timeout_seconds=timeout,
            policy=self.sandbox_policy,
        )

    def run_test_generator(
        self,
        script_path: Path,
        timeout_seconds: float | None = None,
    ) -> TestScriptExecutionResult:
        timeout = (
            float(timeout_seconds)
            if timeout_seconds is not None
            else float(self.agent_settings.generated_test_timeout_seconds)
        )
        return execute_test_generator_script(
            script_path=script_path,
            timeout_seconds=timeout,
            policy=self.sandbox_policy,
        )
