from __future__ import annotations

from dataclasses import dataclass

from .execution_error import ExecutionError


@dataclass
class TestScriptExecutionResult:
    tests: list[dict]
    error: ExecutionError | None = None
