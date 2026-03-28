from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Iterator


LOG_SCHEMA_VERSION = "v1"
_VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}
_VALID_TEXT_LOG_MODES = {"off", "hash", "preview"}


def normalize_log_level(raw: str) -> str:
    value = (raw or "INFO").strip().upper()
    if value == "WARN":
        return "WARNING"
    if value not in _VALID_LOG_LEVELS:
        return "INFO"
    return value


def sanitize_text_snapshot(text: str, mode: str = "hash", preview_chars: int = 160) -> dict[str, Any]:
    value = text or ""
    selected_mode = (mode or "hash").strip().lower()
    if selected_mode not in _VALID_TEXT_LOG_MODES:
        selected_mode = "hash"

    snapshot: dict[str, Any] = {"mode": selected_mode, "length": len(value)}
    if selected_mode == "off":
        return snapshot
    if selected_mode == "hash":
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
        snapshot["sha256"] = digest
        return snapshot

    preview = value[: max(0, preview_chars)]
    snapshot["preview"] = preview
    snapshot["truncated"] = len(value) > len(preview)
    return snapshot


def _to_jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_to_jsonable(item) for item in value]
    return str(value)


def _strip_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def _get_value(settings: Any | None, key: str, default: Any) -> Any:
    if settings is None:
        return default
    return getattr(settings, key, default)


class JsonlWriter:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, payload: dict[str, Any]) -> None:
        line = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")


class SQLiteEventStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    schema_version TEXT NOT NULL,
                    ts TEXT NOT NULL,
                    level TEXT NOT NULL,
                    event TEXT NOT NULL,
                    run_id TEXT,
                    slug TEXT,
                    component TEXT,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_event ON events(event)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_run_id ON events(run_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_component ON events(component)")

    def write(self, payload: dict[str, Any]) -> None:
        payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO events (
                        schema_version, ts, level, event, run_id, slug, component, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(payload.get("schema_version", "v1")),
                        str(payload.get("ts", "")),
                        str(payload.get("level", "INFO")),
                        str(payload.get("event", "unknown.event")),
                        str(payload.get("run_id", "")) or None,
                        str(payload.get("slug", "")) or None,
                        str(payload.get("component", "")) or None,
                        payload_json,
                    ),
                )

    def query_recent(
        self,
        limit: int = 50,
        *,
        event: str | None = None,
        run_id: str | None = None,
        component: str | None = None,
    ) -> list[dict[str, Any]]:
        sql = "SELECT payload_json FROM events"
        params: list[Any] = []
        where: list[str] = []
        if event:
            where.append("event = ?")
            params.append(event)
        if run_id:
            where.append("run_id = ?")
            params.append(run_id)
        if component:
            where.append("component = ?")
            params.append(component)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, int(limit)))

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()

        events: list[dict[str, Any]] = []
        for row in rows:
            try:
                events.append(json.loads(row[0]))
            except Exception:
                continue
        return events


class EventLogger:
    def __init__(
        self,
        app_logger: logging.Logger | None = None,
        jsonl_writer: JsonlWriter | None = None,
        sqlite_store: SQLiteEventStore | None = None,
        base_fields: dict[str, Any] | None = None,
    ):
        self.app_logger = app_logger
        self.jsonl_writer = jsonl_writer
        self.sqlite_store = sqlite_store
        self.base_fields = dict(base_fields or {})

    def bind(self, **fields: Any) -> "EventLogger":
        merged = dict(self.base_fields)
        merged.update(_strip_none(fields))
        return EventLogger(
            app_logger=self.app_logger,
            jsonl_writer=self.jsonl_writer,
            sqlite_store=self.sqlite_store,
            base_fields=merged,
        )

    def event(self, event_name: str, level: str = "INFO", **fields: Any) -> dict[str, Any]:
        payload = {
            "schema_version": LOG_SCHEMA_VERSION,
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": normalize_log_level(level),
            "event": event_name,
            **_strip_none(self.base_fields),
            **_strip_none(fields),
        }
        payload = _to_jsonable(payload)
        if self.jsonl_writer:
            self.jsonl_writer.write(payload)
        if self.sqlite_store:
            self.sqlite_store.write(payload)
        if self.app_logger:
            message = _render_console_message(payload)
            level_no = getattr(logging, str(payload["level"]), logging.INFO)
            self.app_logger.log(level_no, message)
        return payload

    @contextmanager
    def span(self, event_prefix: str, level: str = "INFO", **fields: Any) -> Iterator[None]:
        started = time.perf_counter()
        self.event(f"{event_prefix}.start", level=level, status="start", **fields)
        try:
            yield
        except Exception as exc:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            self.event(
                f"{event_prefix}.end",
                level="ERROR",
                status="error",
                duration_ms=duration_ms,
                error_type=type(exc).__name__,
                error_msg=str(exc),
                **fields,
            )
            raise
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        self.event(
            f"{event_prefix}.end",
            level=level,
            status="ok",
            duration_ms=duration_ms,
            **fields,
        )


NOOP_EVENT_LOGGER = EventLogger()


def setup_application_logger(
    settings: Any | None = None,
    *,
    log_dir: Path | str | None = None,
    log_level: str | None = None,
    log_format: str | None = None,
    log_max_bytes: int | None = None,
    log_backup_count: int | None = None,
    logger_namespace: str = "activity_log",
) -> logging.Logger:
    resolved_log_dir = Path(log_dir or _get_value(settings, "log_dir", Path("data/activity_log/logs")))
    resolved_log_level = str(log_level or _get_value(settings, "log_level", "INFO"))
    resolved_log_format = str(log_format or _get_value(settings, "log_format", "both")).strip().lower()
    resolved_log_max_bytes = int(log_max_bytes or _get_value(settings, "log_max_bytes", 5_000_000))
    resolved_log_backup_count = int(log_backup_count or _get_value(settings, "log_backup_count", 5))

    resolved_log_dir.mkdir(parents=True, exist_ok=True)

    logger_id = hashlib.sha1(str(resolved_log_dir.resolve()).encode("utf-8")).hexdigest()[:10]
    logger = logging.getLogger(f"{logger_namespace}.{logger_id}")
    logger.setLevel(getattr(logging, normalize_log_level(resolved_log_level), logging.INFO))
    logger.propagate = False

    if getattr(logger, "_activity_log_configured", False):
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if resolved_log_format in {"console", "both"}:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    file_handler = RotatingFileHandler(
        filename=resolved_log_dir / "app.log",
        maxBytes=max(1024, resolved_log_max_bytes),
        backupCount=max(1, resolved_log_backup_count),
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger._activity_log_configured = True  # type: ignore[attr-defined]
    return logger


def create_event_logger(
    *,
    app_logger: logging.Logger | None = None,
    base_fields: dict[str, Any] | None = None,
    jsonl_path: Path | None = None,
    sqlite_db_path: Path | None = None,
) -> EventLogger:
    writer = JsonlWriter(jsonl_path) if jsonl_path else None
    sqlite_store = SQLiteEventStore(sqlite_db_path) if sqlite_db_path else None
    return EventLogger(
        app_logger=app_logger,
        jsonl_writer=writer,
        sqlite_store=sqlite_store,
        base_fields=base_fields,
    )


def create_run_event_logger(
    settings: Any,
    app_logger: logging.Logger,
    output_dir: Path,
    run_id: str,
    slug: str,
    backend: str,
    model: str,
    llm_call_mode: str,
) -> EventLogger:
    jsonl_path: Path | None = None
    if bool(_get_value(settings, "log_jsonl_per_run", True)):
        jsonl_path = output_dir / "logs" / "run.jsonl"

    sqlite_db_path: Path | None = None
    if bool(_get_value(settings, "log_sqlite_enabled", True)):
        sqlite_db_path = Path(_get_value(settings, "log_db_path", Path("data/activity_log/logs/events.db")))

    return create_event_logger(
        app_logger=app_logger,
        jsonl_path=jsonl_path,
        sqlite_db_path=sqlite_db_path,
        base_fields={
            "run_id": run_id,
            "slug": slug,
            "backend": backend,
            "model": model,
            "llm_call_mode": llm_call_mode,
        },
    )


def create_component_event_logger(
    *,
    settings: Any | None = None,
    app_logger: logging.Logger | None = None,
    component: str,
    output_dir: Path | None = None,
    base_fields: dict[str, Any] | None = None,
) -> EventLogger:
    jsonl_path: Path | None = None
    if output_dir and bool(_get_value(settings, "log_jsonl_per_run", True)):
        safe_name = component.replace("/", "_").replace(" ", "_")
        jsonl_path = output_dir / "logs" / f"{safe_name}.jsonl"

    sqlite_db_path: Path | None = None
    if bool(_get_value(settings, "log_sqlite_enabled", True)):
        sqlite_db_path = Path(_get_value(settings, "log_db_path", Path("data/activity_log/logs/events.db")))

    merged_fields = dict(base_fields or {})
    merged_fields["component"] = component
    return create_event_logger(
        app_logger=app_logger,
        jsonl_path=jsonl_path,
        sqlite_db_path=sqlite_db_path,
        base_fields=merged_fields,
    )


def _render_console_message(payload: dict[str, Any]) -> str:
    parts = [str(payload.get("event", "unknown.event"))]
    for key in (
        "status",
        "call_id",
        "debug_tag",
        "run_id",
        "slug",
        "candidate_id",
        "agent",
        "component",
        "round",
        "duration_ms",
        "error_type",
    ):
        if key in payload:
            parts.append(f"{key}={payload[key]}")
    if "error_msg" in payload:
        text = str(payload["error_msg"]).replace("\n", "\\n")
        if len(text) > 200:
            text = text[:200] + "..."
        parts.append(f"error_msg={text}")

    event_name = str(payload.get("event", ""))
    if event_name == "llm.request":
        prompt_system = _extract_preview_for_console(payload.get("prompt_system"), max_chars=2400)
        prompt_user = _extract_preview_for_console(payload.get("prompt_user"), max_chars=3200)
        if prompt_system:
            parts.append(f"\nprompt_system=\n{prompt_system}")
        if prompt_user:
            parts.append(f"\nprompt_user=\n{prompt_user}")
    elif event_name in {"llm.response", "llm.parse_error"}:
        model_output = _extract_preview_for_console(payload.get("response"), max_chars=4000)
        if model_output:
            parts.append(f"\nmodel_output=\n{model_output}")

    return " ".join(parts)


def _extract_preview_for_console(snapshot: Any, max_chars: int) -> str:
    if not isinstance(snapshot, dict):
        return ""
    if str(snapshot.get("mode", "")).strip().lower() != "preview":
        return ""
    text = str(snapshot.get("preview", ""))
    if len(text) > max_chars:
        return text[:max_chars] + "...(console-truncated)"
    return text
