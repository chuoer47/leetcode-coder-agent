from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from activity_log import EventLogger, NOOP_EVENT_LOGGER
from multi_agent.model import RunResult, TestCase
from .runners.code_runner import run_python_solution
from .duel_case_generator import generate_duel_cases
from .duel_dataset_builder import build_duel_dataset
from .runners.duel_runner import run_duel
from .model import AgentRuntimeSettings, DuelCaseGenerationResult, DuelRunResult, SandboxPolicy, TestScriptExecutionResult
from .runners.test_script_runner import execute_test_generator_script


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

    def generate_duel_cases(
        self,
        base_inputs: list[dict[str, Any]],
        *,
        max_cases: int = 200,
        mutations_per_case: int = 2,
        seed: int | None = None,
        include_original: bool = True,
        deduplicate: bool = True,
        extra_inputs: list[dict[str, Any]] | None = None,
    ) -> DuelCaseGenerationResult:
        ...

    def run_duel(
        self,
        *,
        candidate_code: str,
        oracle_code: str,
        function_name: str,
        cases: list[dict[str, Any]],
        oracle_function_name: str | None = None,
        timeout_seconds: float | None = None,
        top_k: int = 5,
    ) -> DuelRunResult:
        ...

    def generate_duel_dataset(
        self,
        base_inputs: list[dict[str, Any]],
        *,
        max_cases: int = 200,
        mutations_per_case: int = 2,
        max_small_cases: int = 48,
        max_extreme_cases: int = 12,
        seed: int | None = None,
        include_original: bool = True,
        deduplicate: bool = True,
        extra_inputs: list[dict[str, Any]] | None = None,
        output_path: Path | str | None = None,
    ) -> DuelCaseGenerationResult:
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

    def generate_duel_cases(
        self,
        base_inputs: list[dict[str, Any]],
        *,
        max_cases: int = 200,
        mutations_per_case: int = 2,
        seed: int | None = None,
        include_original: bool = True,
        deduplicate: bool = True,
        extra_inputs: list[dict[str, Any]] | None = None,
    ) -> DuelCaseGenerationResult:
        self.event_logger.event(
            "execution.generate_duel_cases.start",
            status="start",
            source_count=len(base_inputs),
            max_cases=max_cases,
            mutations_per_case=mutations_per_case,
            include_original=include_original,
        )
        result = generate_duel_cases(
            base_inputs=base_inputs,
            max_cases=max_cases,
            mutations_per_case=mutations_per_case,
            seed=seed,
            include_original=include_original,
            deduplicate=deduplicate,
            extra_inputs=extra_inputs,
        )
        self.event_logger.event(
            "execution.generate_duel_cases.end",
            status="ok",
            source_count=result.source_count,
            generated_count=result.generated_count,
            truncated=result.truncated,
            seed=result.seed,
        )
        return result

    def run_duel(
        self,
        *,
        candidate_code: str,
        oracle_code: str,
        function_name: str,
        cases: list[dict[str, Any]],
        oracle_function_name: str | None = None,
        timeout_seconds: float | None = None,
        top_k: int = 5,
    ) -> DuelRunResult:
        self.event_logger.event(
            "execution.run_duel.start",
            status="start",
            function_name=function_name,
            cases_count=len(cases),
            top_k=top_k,
        )
        timeout = (
            float(timeout_seconds)
            if timeout_seconds is not None
            else float(self.agent_settings.timeout_seconds)
        )
        result = run_duel(
            candidate_code=candidate_code,
            oracle_code=oracle_code,
            function_name=function_name,
            cases=cases,
            oracle_function_name=oracle_function_name,
            timeout_seconds=timeout,
            top_k=top_k,
            policy=self.sandbox_policy,
        )
        self.event_logger.event(
            "execution.run_duel.end",
            status="ok" if not result.runtime_error_type else "error",
            function_name=function_name,
            cases_count=len(cases),
            passed=result.passed,
            total=result.total,
            mismatch_total=result.mismatch_total,
            duration_ms=round(result.elapsed_ms, 2),
            runtime_error_type=result.runtime_error_type or None,
            runtime_error=result.runtime_error or None,
        )
        return result

    def generate_duel_dataset(
        self,
        base_inputs: list[dict[str, Any]],
        *,
        max_cases: int = 200,
        mutations_per_case: int = 2,
        max_small_cases: int = 48,
        max_extreme_cases: int = 12,
        seed: int | None = None,
        include_original: bool = True,
        deduplicate: bool = True,
        extra_inputs: list[dict[str, Any]] | None = None,
        output_path: Path | str | None = None,
    ) -> DuelCaseGenerationResult:
        self.event_logger.event(
            "execution.generate_duel_dataset.start",
            status="start",
            source_count=len(base_inputs),
            max_cases=max_cases,
            mutations_per_case=mutations_per_case,
            max_small_cases=max_small_cases,
            max_extreme_cases=max_extreme_cases,
            include_original=include_original,
            output_path=str(output_path) if output_path is not None else "",
        )
        result = build_duel_dataset(
            base_inputs=base_inputs,
            max_cases=max_cases,
            mutations_per_case=mutations_per_case,
            max_small_cases=max_small_cases,
            max_extreme_cases=max_extreme_cases,
            seed=seed,
            include_original=include_original,
            deduplicate=deduplicate,
            extra_inputs=extra_inputs,
            output_path=output_path,
        )
        self.event_logger.event(
            "execution.generate_duel_dataset.end",
            status="ok",
            source_count=result.source_count,
            generated_count=result.generated_count,
            truncated=result.truncated,
            seed=result.seed,
            categories=result.categories or {},
            artifact_path=result.artifact_path,
        )
        return result
