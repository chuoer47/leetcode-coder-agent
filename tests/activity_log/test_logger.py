from pathlib import Path

from activity_log import SQLiteEventStore, create_event_logger, EventLogger
from execution import AgentRuntimeSettings, SandboxExecutionService, SandboxPolicy
from multi_agent.model import TestCase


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


def test_event_logger_event_returns_correct_payload(tmp_path: Path) -> None:
    db_path = tmp_path / "events.db"
    logger = EventLogger(
        sqlite_store=SQLiteEventStore(db_path),
        base_fields={"run_id": "r1", "slug": "two-sum"},
    )

    payload = logger.event("test.event", level="INFO", extra_field="hello")

    assert payload["schema_version"] == "v1"
    assert payload["event"] == "test.event"
    assert payload["level"] == "INFO"
    assert payload["run_id"] == "r1"
    assert payload["slug"] == "two-sum"
    assert payload["extra_field"] == "hello"
    assert "ts" in payload

    # verify persisted to SQLite
    rows = logger.sqlite_store.query_recent(limit=5, event="test.event")
    assert len(rows) == 1
    assert rows[0]["extra_field"] == "hello"


def test_event_logger_bind_creates_new_instance() -> None:
    logger = EventLogger(base_fields={"run_id": "r1"})
    bound = logger.bind(agent="solver", round=1)

    assert bound.base_fields["run_id"] == "r1"
    assert bound.base_fields["agent"] == "solver"
    assert bound.base_fields["round"] == 1
    # original unchanged
    assert "agent" not in logger.base_fields


def test_event_logger_span_records_duration(tmp_path: Path) -> None:
    db_path = tmp_path / "events.db"
    logger = EventLogger(sqlite_store=SQLiteEventStore(db_path))

    with logger.span("test.op"):
        pass  # simulate work

    events = logger.sqlite_store.query_recent(limit=10)
    names = {e["event"] for e in events}
    assert "test.op.start" in names
    assert "test.op.end" in names

    end_event = next(e for e in events if e["event"] == "test.op.end")
    assert end_event["status"] == "ok"
    assert "duration_ms" in end_event
