from pathlib import Path

from activity_log import SQLiteEventStore, create_event_logger
from activity_log.logger import _render_console_message
from execution import AgentRuntimeSettings, SandboxExecutionService, SandboxPolicy
from leetcode_multi_agent.model import TestCase


def test_sqlite_event_store_write_and_query(tmp_path: Path) -> None:
    db_path = tmp_path / "events.db"
    store = SQLiteEventStore(db_path)
    store.write(
        {
            "schema_version": "v1",
            "ts": "2026-03-16T00:00:00+00:00",
            "level": "INFO",
            "event": "unit.test",
            "component": "activity_log",
            "run_id": "r1",
            "slug": "two-sum",
            "message": "ok",
        }
    )

    rows = store.query_recent(limit=5, component="activity_log")
    assert len(rows) == 1
    assert rows[0]["event"] == "unit.test"
    assert rows[0]["run_id"] == "r1"


def test_execution_service_emits_activity_logs(tmp_path: Path) -> None:
    db_path = tmp_path / "events.db"
    event_logger = create_event_logger(
        sqlite_db_path=db_path,
        base_fields={"component": "execution_test"},
    )
    service = SandboxExecutionService(
        sandbox_policy=SandboxPolicy(backend="process"),
        agent_settings=AgentRuntimeSettings(timeout_seconds=2),
        event_logger=event_logger,
    )

    code = "def add(a, b):\n    return a + b\n"
    tests = [TestCase(input={"a": 1, "b": 2}, expected=3)]
    result = service.run_solution(code=code, function_name="add", tests=tests)

    assert result.passed_count == 1

    store = SQLiteEventStore(db_path)
    events = store.query_recent(limit=20, component="execution_test")
    names = {item.get("event") for item in events}
    assert "execution.run_solution.start" in names
    assert "execution.run_solution.end" in names


def test_render_console_message_contains_llm_input_output_preview() -> None:
    req_message = _render_console_message(
        {
            "event": "llm.request",
            "call_id": "abc",
            "debug_tag": "mini_codex4lc.debug.llm",
            "prompt_system": {"mode": "preview", "preview": "system prompt line 1\nline 2"},
            "prompt_user": {"mode": "preview", "preview": "user prompt"},
        }
    )
    assert "llm.request" in req_message
    assert "call_id=abc" in req_message
    assert "debug_tag=mini_codex4lc.debug.llm" in req_message
    assert "prompt_system=" in req_message
    assert "system prompt line 1" in req_message
    assert "prompt_user=" in req_message

    resp_message = _render_console_message(
        {
            "event": "llm.response",
            "call_id": "abc",
            "response": {"mode": "preview", "preview": "{\"ok\":true}"},
        }
    )
    assert "llm.response" in resp_message
    assert "model_output=" in resp_message
    assert '{"ok":true}' in resp_message
