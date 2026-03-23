from __future__ import annotations

from pathlib import Path
from typing import Any

from leetcode_multi_agent.model import Settings
from tool_executor.model import ToolCallResult, ToolRuntimeContext
from tool_executor.template_scout import TemplateScoutRunner


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        backend="openai",
        model="qwen3-coder-next:latest",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )


class _FakeBackend:
    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self.responses = list(responses)
        self._event_logger = None

    def set_event_logger(self, event_logger) -> None:
        self._event_logger = event_logger

    def chat_json(self, *args, **kwargs) -> dict[str, Any]:
        _ = args, kwargs
        assert self.responses, "no fake response left"
        return self.responses.pop(0)


class _NeverCallBackend:
    def set_event_logger(self, _event_logger) -> None:
        return None

    def chat_json(self, *args, **kwargs):  # pragma: no cover - should not run
        _ = args, kwargs
        raise AssertionError("chat_json should not be called when index routing hits")


class _FakeToolService:
    def __init__(self) -> None:
        self.called: list[tuple[str, dict[str, Any]]] = []

    def set_event_logger(self, _event_logger) -> None:
        return None

    def invoke(self, tool_name: str, arguments: dict[str, Any], context: ToolRuntimeContext, call_id: str = "") -> ToolCallResult:
        _ = context, call_id
        self.called.append((tool_name, dict(arguments)))
        if tool_name == "shell_search_text":
            return ToolCallResult(
                tool_name=tool_name,
                call_id="c1",
                success=True,
                attempts=1,
                output={
                    "query": arguments.get("query", ""),
                    "path": ".",
                    "match_count": 1,
                    "matches": [{"path": "arrays/prefix_sum_1d.py", "line": 1, "preview": "prefix"}],
                },
            )
        if tool_name == "shell_read_file":
            rel_path = str(arguments.get("path", ""))
            return ToolCallResult(
                tool_name=tool_name,
                call_id="c2",
                success=True,
                attempts=1,
                output={
                    "path": str(Path(arguments["workspace_root"]) / rel_path),
                    "content": f"def from_{rel_path.replace('/', '_').replace('.', '_')}():\n    return 1\n",
                    "total_lines": 2,
                    "truncated": False,
                },
            )
        return ToolCallResult(
            tool_name=tool_name,
            call_id="c3",
            success=True,
            attempts=1,
            output={"entries": [], "entries_count": 0},
        )


def test_template_scout_runner_returns_templates_from_selected_paths(monkeypatch, tmp_path: Path) -> None:
    fake_tool_service = _FakeToolService()
    fake_backend = _FakeBackend(
        responses=[
            {
                "action_type": "tool_call",
                "tool_name": "shell_search_text",
                "tool_arguments": {"query": "prefix"},
            },
            {
                "action_type": "done",
                "template_paths": ["arrays/prefix_sum_1d.py"],
                "message": "模板类型：前缀和",
            },
        ]
    )

    monkeypatch.setattr("tool_executor.template_scout.ToolExecutionService.from_config", lambda settings: fake_tool_service)
    monkeypatch.setattr(TemplateScoutRunner, "_build_backend", lambda self, settings: fake_backend)

    runner = TemplateScoutRunner(settings=_settings(tmp_path), max_turns=4)
    result = runner.run(query="前缀和", context=ToolRuntimeContext(settings=_settings(tmp_path)))

    assert result["message"] == "模板类型：前缀和"
    assert len(result["templates"]) == 1
    assert "from_arrays_prefix_sum_1d_py" in result["templates"][0]


def test_template_scout_runner_returns_empty_when_tool_protocol_invalid(monkeypatch, tmp_path: Path) -> None:
    fake_tool_service = _FakeToolService()
    fake_backend = _FakeBackend(
        responses=[
            {
                "action_type": "tool_call",
                "tool_name": "submit_solution",
                "tool_arguments": {},
            }
        ]
    )

    monkeypatch.setattr("tool_executor.template_scout.ToolExecutionService.from_config", lambda settings: fake_tool_service)
    monkeypatch.setattr(TemplateScoutRunner, "_build_backend", lambda self, settings: fake_backend)

    runner = TemplateScoutRunner(settings=_settings(tmp_path), max_turns=2)
    result = runner.run(query="并查集", context=ToolRuntimeContext(settings=_settings(tmp_path)))

    assert result == {"templates": [], "message": ""}


def test_template_scout_runner_accepts_action_type_as_tool_name(monkeypatch, tmp_path: Path) -> None:
    fake_tool_service = _FakeToolService()
    fake_backend = _FakeBackend(
        responses=[
            {
                "action_type": "shell_read_file",
                "tool_arguments": {"path": "data_structures/union_find.py"},
            },
            {
                "action_type": "done",
                "template_paths": ["data_structures/union_find.py"],
                "message": "并查集",
            },
        ]
    )

    monkeypatch.setattr("tool_executor.template_scout.ToolExecutionService.from_config", lambda settings: fake_tool_service)
    monkeypatch.setattr(TemplateScoutRunner, "_build_backend", lambda self, settings: fake_backend)

    runner = TemplateScoutRunner(settings=_settings(tmp_path), max_turns=4)
    result = runner.run(query="并查集", context=ToolRuntimeContext(settings=_settings(tmp_path)))

    assert result["message"] == "并查集"
    assert len(result["templates"]) == 1
    assert "from_data_structures_union_find_py" in result["templates"][0]


def test_template_scout_runner_can_hit_index_without_llm(monkeypatch, tmp_path: Path) -> None:
    fake_tool_service = _FakeToolService()
    monkeypatch.setattr("tool_executor.template_scout.ToolExecutionService.from_config", lambda settings: fake_tool_service)
    monkeypatch.setattr(TemplateScoutRunner, "_build_backend", lambda self, settings: _NeverCallBackend())

    runner = TemplateScoutRunner(settings=_settings(tmp_path), max_turns=2)
    result = runner.run(query="dijkstra shortest path", context=ToolRuntimeContext(settings=_settings(tmp_path)))

    assert str(result.get("message", "")).startswith("模板类型：")
    assert isinstance(result.get("templates"), list)
    assert len(result["templates"]) >= 1
