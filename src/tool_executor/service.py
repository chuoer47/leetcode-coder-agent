from __future__ import annotations

import functools
import inspect
from dataclasses import replace
from pathlib import Path
from typing import Any

from execution.model import ExecutionError, TestScriptExecutionResult
from multi_agent.model import Problem, RetrievedMemory, RunResult, TestCase, TestCaseResult

from .executor import ToolExecutor
from .loader import load_registry_from_config
from .model import ToolCallRequest, ToolCallResult, ToolRuntimeContext


class ToolInvocationError(RuntimeError):
    """工具调用失败异常。"""


def tool_method(fn):
    """标记一个方法为 tool_executor 便捷方法，自动生成样板代码。

    装饰器从函数签名中提取参数名，自动构建 arguments dict，
    过滤 None 值，然后调用 invoke_or_raise 并校验返回格式。
    """
    sig = inspect.signature(fn)
    param_names = [
        name
        for name, p in sig.parameters.items()
        if name != "self" and p.kind in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        )
    ]

    @functools.wraps(fn)
    def wrapper(self, *args, **kwargs):
        bound = sig.bind_partial(self, *args, **kwargs)
        bound.apply_defaults()
        context = bound.arguments.get("context")
        arguments = {
            k: v for k, v in bound.arguments.items()
            if k not in ("self", "context") and v is not None
        }
        tool_name = fn.__name__
        payload = self.invoke_or_raise(tool_name=tool_name, arguments=arguments, context=context)
        if not isinstance(payload, dict):
            raise ToolInvocationError(f"{tool_name} 返回结果格式异常")
        return payload

    wrapper._is_tool_method = True
    return wrapper


class ToolExecutionService:
    def __init__(
        self,
        executor: ToolExecutor,
        default_context: ToolRuntimeContext | None = None,
    ):
        self.executor = executor
        self.default_context = default_context or ToolRuntimeContext()
        self._event_logger = None

    @classmethod
    def from_config(
        cls,
        config_path: Path | None = None,
        settings: Any | None = None,
        default_context: ToolRuntimeContext | None = None,
    ) -> "ToolExecutionService":
        registry = load_registry_from_config(config_path)
        context = default_context or ToolRuntimeContext(settings=settings)
        if settings is not None and context.settings is None:
            context = replace(context, settings=settings)
        return cls(executor=ToolExecutor(registry), default_context=context)

    def set_event_logger(self, event_logger: Any | None) -> None:
        self._event_logger = event_logger

    def invoke(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        context: ToolRuntimeContext | None = None,
        call_id: str = "",
    ) -> ToolCallResult:
        request = ToolCallRequest(
            tool_name=tool_name,
            arguments=arguments or {},
            call_id=call_id,
        )
        runtime_context = self._merge_context(context)
        return self.executor.execute(request=request, context=runtime_context)

    def invoke_or_raise(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        context: ToolRuntimeContext | None = None,
        call_id: str = "",
    ) -> Any:
        result = self.invoke(
            tool_name=tool_name,
            arguments=arguments,
            context=context,
            call_id=call_id,
        )
        if result.success:
            return result.output

        if result.error is None:
            raise ToolInvocationError(f"工具调用失败: {tool_name}")

        error_type = result.error.error_type.strip() or "ToolInvocationError"
        message = result.error.message
        exception_type = self._map_error_type_to_exception(error_type)
        raise exception_type(message)

    # -----------------------------------------------------------------------
    # Manual methods (custom deserialization logic)
    # -----------------------------------------------------------------------

    def load_problem(self, problem_path: Path | str, context: ToolRuntimeContext | None = None) -> Problem:
        payload = self.invoke_or_raise(
            tool_name="load_problem",
            arguments={"problem_path": str(problem_path)},
            context=context,
        )
        if not isinstance(payload, dict):
            raise ToolInvocationError("load_problem 返回结果格式异常")
        return Problem.from_dict(payload)

    def run_solution(
        self,
        code: str,
        function_name: str,
        tests: list[TestCase],
        timeout_seconds: float | None = None,
        context: ToolRuntimeContext | None = None,
    ) -> RunResult:
        arguments: dict[str, Any] = {
            "code": code,
            "function_name": function_name,
            "tests": [item.to_dict() if isinstance(item, TestCase) else item for item in tests],
        }
        if timeout_seconds is not None:
            arguments["timeout_seconds"] = float(timeout_seconds)

        payload = self.invoke_or_raise(
            tool_name="run_solution_tests",
            arguments=arguments,
            context=context,
        )
        if not isinstance(payload, dict):
            raise ToolInvocationError("run_solution_tests 返回结果格式异常")
        return self._run_result_from_dict(payload)

    def run_test_generator(
        self,
        script_path: Path,
        timeout_seconds: float | None = None,
        context: ToolRuntimeContext | None = None,
    ) -> TestScriptExecutionResult:
        arguments: dict[str, Any] = {
            "script_path": str(script_path),
        }
        if timeout_seconds is not None:
            arguments["timeout_seconds"] = float(timeout_seconds)

        payload = self.invoke_or_raise(
            tool_name="run_test_generator",
            arguments=arguments,
            context=context,
        )
        if not isinstance(payload, dict):
            raise ToolInvocationError("run_test_generator 返回结果格式异常")

        tests = payload.get("tests", [])
        if not isinstance(tests, list):
            tests = []

        error_payload = payload.get("error")
        error_obj: ExecutionError | None = None
        if isinstance(error_payload, dict) and error_payload.get("error_type") and error_payload.get("message"):
            error_obj = ExecutionError(
                error_type=str(error_payload["error_type"]),
                message=str(error_payload["message"]),
            )
        return TestScriptExecutionResult(tests=tests, error=error_obj)

    def retrieve_memories(
        self,
        query_text: str,
        top_k: int = 3,
        context: ToolRuntimeContext | None = None,
    ) -> list[RetrievedMemory]:
        payload = self.invoke_or_raise(
            tool_name="retrieve_memories",
            arguments={"query_text": query_text, "top_k": int(top_k)},
            context=context,
        )
        if not isinstance(payload, dict):
            raise ToolInvocationError("retrieve_memories 返回结果格式异常")
        raw_items = payload.get("items", [])
        if not isinstance(raw_items, list):
            return []

        result: list[RetrievedMemory] = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            result.append(
                RetrievedMemory(
                    memory_id=int(item.get("memory_id", 0)),
                    slug=str(item.get("slug", "")),
                    title=str(item.get("title", "")),
                    score=float(item.get("score", 0.0)),
                    template_card=str(item.get("template_card", "")),
                    reflection=str(item.get("reflection", "")),
                    mistake_patterns=[str(v) for v in item.get("mistake_patterns", []) if str(v)],
                    trigger_signals=[str(v) for v in item.get("trigger_signals", []) if str(v)],
                    keywords=[str(v) for v in item.get("keywords", []) if str(v)],
                )
            )
        return result

    def list_runs(self, limit: int = 20, context: ToolRuntimeContext | None = None) -> list[dict[str, Any]]:
        payload = self.invoke_or_raise(
            tool_name="list_runs",
            arguments={"limit": int(limit)},
            context=context,
        )
        if not isinstance(payload, dict):
            raise ToolInvocationError("list_runs 返回结果格式异常")
        rows = payload.get("items", [])
        if isinstance(rows, list):
            return [item for item in rows if isinstance(item, dict)]
        return []

    def score_trend(self, limit: int = 30, context: ToolRuntimeContext | None = None) -> list[dict[str, Any]]:
        payload = self.invoke_or_raise(
            tool_name="score_trend",
            arguments={"limit": int(limit)},
            context=context,
        )
        if not isinstance(payload, dict):
            raise ToolInvocationError("score_trend 返回结果格式异常")
        rows = payload.get("items", [])
        if isinstance(rows, list):
            return [item for item in rows if isinstance(item, dict)]
        return []

    # -----------------------------------------------------------------------
    # Auto-generated methods (decorator-based)
    # -----------------------------------------------------------------------

    @tool_method
    def generate_duel_cases(
        self,
        base_inputs: list[dict[str, Any]] | None = None,
        base_tests: list[dict[str, Any]] | None = None,
        max_cases: int = 200,
        mutations_per_case: int = 2,
        seed: int | None = None,
        include_original: bool = True,
        deduplicate: bool = True,
        extra_inputs: list[dict[str, Any]] | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def generate_duel_dataset(
        self,
        base_inputs: list[dict[str, Any]] | None = None,
        base_tests: list[dict[str, Any]] | None = None,
        max_cases: int = 200,
        mutations_per_case: int = 2,
        max_small_cases: int = 48,
        max_extreme_cases: int = 12,
        seed: int | None = None,
        include_original: bool = True,
        deduplicate: bool = True,
        extra_inputs: list[dict[str, Any]] | None = None,
        output_path: Path | str | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def run_duel(
        self,
        candidate_code: str,
        oracle_code: str,
        function_name: str,
        cases: list[dict[str, Any]],
        oracle_function_name: str | None = None,
        timeout_seconds: float | None = None,
        top_k: int = 5,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def serp_search(
        self,
        query: str,
        top_k: int | None = None,
        timeout_seconds: float | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def fetch_leetcode_problem(
        self,
        url_or_slug: str,
        refresh: bool = False,
        timeout_seconds: float = 30.0,
        cache_dir: Path | None = None,
        output_path: Path | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def prepare_submission(
        self,
        output_dir: Path,
        url_or_slug: str | None = None,
        lang: str = "python3",
        timeout_seconds: float | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def submit_solution(
        self,
        slug: str,
        question_id: str,
        typed_code: str,
        confirm: bool = True,
        lang: str = "python3",
        cookie: str | None = None,
        csrf_token: str | None = None,
        timeout_seconds: float | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def shell_list_directory(
        self,
        path: str = ".",
        recursive: bool = False,
        include_hidden: bool = True,
        max_entries: int = 200,
        max_depth: int = 3,
        timeout_seconds: float | None = None,
        workspace_root: Path | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def shell_read_file(
        self,
        path: str,
        start_line: int = 1,
        end_line: int = 0,
        max_chars: int = 20_000,
        timeout_seconds: float | None = None,
        workspace_root: Path | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def shell_search_text(
        self,
        query: str,
        path: str = ".",
        glob: str = "*",
        max_matches: int = 20,
        case_sensitive: bool = False,
        timeout_seconds: float | None = None,
        workspace_root: Path | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def shell_write_file(
        self,
        path: str,
        content: str,
        append: bool = False,
        create_parents: bool = True,
        timeout_seconds: float | None = None,
        workspace_root: Path | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def shell_environment_info(
        self,
        env_keys: list[str] | None = None,
        timeout_seconds: float | None = None,
        workspace_root: Path | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def check_submission_status(
        self,
        slug: str,
        submission_id: str,
        cookie: str | None = None,
        csrf_token: str | None = None,
        timeout_seconds: float | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def workspace_leetcode_run(
        self,
        *,
        function_name: str | None = None,
        tests: list[dict[str, Any]] | list[TestCase] | None = None,
        timeout_seconds: float | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    @tool_method
    def workspace_leetcode_submit(
        self,
        *,
        slug: str | None = None,
        url_or_slug: str | None = None,
        function_name: str | None = None,
        lang: str = "python3",
        wait: bool = True,
        poll_interval_seconds: float = 2.0,
        max_polls: int = 30,
        timeout_seconds: float | None = None,
        cookie: str | None = None,
        csrf_token: str | None = None,
        context: ToolRuntimeContext | None = None,
    ): ...

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    def _merge_context(self, override: ToolRuntimeContext | None) -> ToolRuntimeContext:
        base = self.default_context
        ext = override or ToolRuntimeContext()
        metadata = {**base.metadata, **ext.metadata}
        if self._event_logger is not None:
            metadata["execution_event_logger"] = self._event_logger

        return ToolRuntimeContext(
            run_id=ext.run_id or base.run_id,
            settings=ext.settings if ext.settings is not None else base.settings,
            allow_mutation=bool(base.allow_mutation or ext.allow_mutation),
            approved_tools=set(base.approved_tools) | set(ext.approved_tools),
            approval_callback=ext.approval_callback or base.approval_callback,
            sandbox_preference=ext.sandbox_preference or base.sandbox_preference,
            metadata=metadata,
        )

    @staticmethod
    def _map_error_type_to_exception(error_type: str):
        mapping = {
            "ValueError": ValueError,
            "TypeError": TypeError,
            "FileNotFoundError": FileNotFoundError,
            "PermissionError": PermissionError,
            "TimeoutError": TimeoutError,
            "ConnectionError": ConnectionError,
            "ApprovalDenied": PermissionError,
            "ToolInvocationError": ToolInvocationError,
        }
        return mapping.get(error_type, RuntimeError)

    @staticmethod
    def _run_result_from_dict(payload: dict[str, Any]) -> RunResult:
        raw_results = payload.get("results", [])
        results: list[TestCaseResult] = []
        if isinstance(raw_results, list):
            for item in raw_results:
                if not isinstance(item, dict):
                    continue
                results.append(
                    TestCaseResult(
                        index=int(item.get("index", len(results))),
                        passed=bool(item.get("passed", False)),
                        input=item.get("input", {}),
                        expected=item.get("expected"),
                        actual=item.get("actual"),
                        error=str(item.get("error", "")),
                    )
                )

        return RunResult(
            results=results,
            runtime_error=str(payload.get("runtime_error", "")),
            runtime_error_type=str(payload.get("runtime_error_type", "")),
            elapsed_ms=float(payload.get("elapsed_ms", 0.0)),
        )
