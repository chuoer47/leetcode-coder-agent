from __future__ import annotations

from pathlib import Path

from tool_executor.model import ToolRuntimeContext
from tool_executor.service import ToolExecutionService


def test_service_can_invoke_default_registered_tool(tmp_path: Path) -> None:
    service = ToolExecutionService.from_config()

    problem_path = tmp_path / "p.json"
    problem_path.write_text(
        '{"slug":"x","title":"X","description":"d","function_name":"f","signature":"def f():","tests":[]}',
        encoding="utf-8",
    )

    result = service.invoke(
        tool_name="load_problem",
        arguments={"problem_path": str(problem_path)},
        context=ToolRuntimeContext(),
    )
    assert result.success is True
    assert result.output["slug"] == "x"


def test_service_approval_required_tool_denied_by_default() -> None:
    service = ToolExecutionService.from_config()
    result = service.invoke(
        tool_name="submit_solution",
        arguments={"confirm": True, "slug": "two-sum", "question_id": "1", "typed_code": "pass"},
        context=ToolRuntimeContext(),
    )
    assert result.success is False
    assert result.error is not None
    assert result.error.error_type == "ApprovalDenied"
