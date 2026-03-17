from __future__ import annotations

from tool_executor.executor import ToolExecutor
from tool_executor.model import ToolCallRequest, ToolDefinition, ToolRuntimeContext
from tool_executor.registry import ToolRegistry


class _State:
    def __init__(self) -> None:
        self.count = 0


def test_executor_readonly_success() -> None:
    registry = ToolRegistry()

    def handler(args: dict, _ctx: ToolRuntimeContext):
        return {"x": args["x"]}

    registry.register(ToolDefinition(name="echo", handler=handler, readonly=True))
    executor = ToolExecutor(registry)

    result = executor.execute(ToolCallRequest(tool_name="echo", arguments={"x": 1}))
    assert result.success is True
    assert result.output == {"x": 1}
    assert result.attempts == 1
    assert result.sandbox == "none"


def test_executor_retry_then_success() -> None:
    registry = ToolRegistry()
    state = _State()

    def unstable(_args: dict, _ctx: ToolRuntimeContext):
        state.count += 1
        if state.count == 1:
            raise TimeoutError("first call timeout")
        return {"ok": True}

    registry.register(
        ToolDefinition(
            name="unstable",
            handler=unstable,
            readonly=False,
            retry_attempts=2,
        )
    )
    executor = ToolExecutor(registry)

    result = executor.execute(ToolCallRequest(tool_name="unstable"), context=ToolRuntimeContext(allow_mutation=True))
    assert result.success is True
    assert result.attempts == 2


def test_executor_approval_denied() -> None:
    registry = ToolRegistry()

    def mutating(_args: dict, _ctx: ToolRuntimeContext):
        return {"ok": True}

    registry.register(
        ToolDefinition(
            name="submit",
            handler=mutating,
            readonly=False,
            approval_required=True,
        )
    )
    executor = ToolExecutor(registry)

    result = executor.execute(ToolCallRequest(tool_name="submit"), context=ToolRuntimeContext())
    assert result.success is False
    assert result.error is not None
    assert result.error.error_type == "ApprovalDenied"


def test_executor_degrade_to_fallback() -> None:
    registry = ToolRegistry()

    def fail(_args: dict, _ctx: ToolRuntimeContext):
        raise RuntimeError("boom")

    def fallback(_args: dict, _ctx: ToolRuntimeContext):
        return {"used": "fallback"}

    registry.register(ToolDefinition(name="fallback_tool", handler=fallback, readonly=True))
    registry.register(
        ToolDefinition(
            name="primary",
            handler=fail,
            readonly=True,
            retry_attempts=1,
            degrade_to="fallback_tool",
        )
    )
    executor = ToolExecutor(registry)

    result = executor.execute(ToolCallRequest(tool_name="primary"))
    assert result.success is True
    assert result.output == {"used": "fallback"}
    assert result.metadata["degraded_from"] == "primary"
