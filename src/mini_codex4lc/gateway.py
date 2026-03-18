from __future__ import annotations

from pathlib import Path
from typing import Any

from leetcode_multi_agent.model import Problem, RetrievedMemory, RunResult, TestCase
from tool_executor import ToolExecutionService
from tool_executor.model import ToolCallResult, ToolRuntimeContext

from .model import MiniCodexSettings


class ToolGateway:
    def __init__(self, tool_service: ToolExecutionService, runtime_context: ToolRuntimeContext | None = None):
        self.tool_service = tool_service
        self.runtime_context = runtime_context or ToolRuntimeContext()

    @classmethod
    def from_settings(cls, settings: MiniCodexSettings) -> "ToolGateway":
        tool_service = ToolExecutionService.from_config(settings=settings)
        return cls(tool_service=tool_service, runtime_context=ToolRuntimeContext(settings=settings))

    def set_event_logger(self, event_logger: Any | None) -> None:
        self.tool_service.set_event_logger(event_logger)

    def list_available_tools(self) -> list[dict[str, Any]]:
        definitions = self.tool_service.executor.registry.list_definitions()
        return [
            {
                "name": item.name,
                "source": item.source,
                "readonly": item.readonly,
                "approval_required": item.approval_required,
                "description": item.description,
            }
            for item in definitions
        ]

    def call(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        call_id: str = "",
    ) -> ToolCallResult:
        return self.tool_service.invoke(
            tool_name=tool_name,
            arguments=arguments or {},
            context=self.runtime_context,
            call_id=call_id,
        )

    def load_problem(self, problem_path: Path | str) -> Problem:
        return self.tool_service.load_problem(problem_path=problem_path, context=self.runtime_context)

    def retrieve_memories(self, query_text: str, top_k: int) -> list[RetrievedMemory]:
        return self.tool_service.retrieve_memories(
            query_text=query_text,
            top_k=top_k,
            context=self.runtime_context,
        )

    def run_solution(
        self,
        code: str,
        function_name: str,
        tests: list[TestCase],
        timeout_seconds: float,
    ) -> RunResult:
        return self.tool_service.run_solution(
            code=code,
            function_name=function_name,
            tests=tests,
            timeout_seconds=timeout_seconds,
            context=self.runtime_context,
        )
