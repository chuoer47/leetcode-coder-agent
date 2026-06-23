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

import structlog

LOG_SCHEMA_VERSION = "v1"
_VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}
_VALID_TEXT_LOG_MODES = {"off", "hash", "preview"}

_structlog_configured = False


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


# ---------------------------------------------------------------------------
# structlog configuration
# ---------------------------------------------------------------------------

def _configure_structlog_once() -> None:
    """Configure structlog globally. Idempotent — safe to call multiple times."""
    global _structlog_configured
    if _structlog_configured:
        return
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    _structlog_configured = True


def _build_json_formatter() -> structlog.stdlib.ProcessorFormatter:
    """Formatter for JSON file output (replaces JsonlWriter)."""
    return structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
        foreign_pre_chain=[
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
        ],
    )


def _build_console_formatter(colors: bool = True) -> structlog.stdlib.ProcessorFormatter:
    """Formatter for console output (replaces _render_console_message)."""
    return structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.dev.ConsoleRenderer(colors=colors),
        ],
        foreign_pre_chain=[
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
        ],
    )


# ---------------------------------------------------------------------------
# SQLite event store (no structlog equivalent — kept as-is)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# EventLogger — same public API, backed by structlog
# ---------------------------------------------------------------------------

class EventLogger:
    def __init__(
        self,
        sqlite_store: SQLiteEventStore | None = None,
        file_logger: logging.Logger | None = None,
        base_fields: dict[str, Any] | None = None,
    ):
        self.sqlite_store = sqlite_store
        self.file_logger = file_logger
        self.base_fields = dict(base_fields or {})
        self._log = structlog.get_logger("activity_log.event")
        if self.base_fields:
            self._log = self._log.bind(**self.base_fields)

    def bind(self, **fields: Any) -> "EventLogger":
        merged = dict(self.base_fields)
        merged.update(_strip_none(fields))
        return EventLogger(
            sqlite_store=self.sqlite_store,
            file_logger=self.file_logger,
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
        if self.sqlite_store:
            self.sqlite_store.write(payload)
        if self.file_logger:
            level_no = getattr(logging, normalize_log_level(level), logging.INFO)
            self.file_logger.log(level_no, event_name, extra={"_payload": payload})
        # structlog 输出（绑定的上下文自动包含）
        log_func = getattr(self._log, normalize_log_level(level).lower(), self._log.info)
        extra = {k: v for k, v in payload.items() if k not in ("event", "level", "schema_version", "ts")}
        log_func(event_name, **extra)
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


# ---------------------------------------------------------------------------
# Application logger setup (uses structlog)
# ---------------------------------------------------------------------------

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
    _configure_structlog_once()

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

    if resolved_log_format in {"console", "both"}:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(_build_console_formatter(colors=True))
        logger.addHandler(console_handler)

    file_handler = RotatingFileHandler(
        filename=resolved_log_dir / "app.log",
        maxBytes=max(1024, resolved_log_max_bytes),
        backupCount=max(1, resolved_log_backup_count),
        encoding="utf-8",
    )
    file_handler.setFormatter(_build_json_formatter())
    logger.addHandler(file_handler)

    logger._activity_log_configured = True  # type: ignore[attr-defined]
    return logger


# ---------------------------------------------------------------------------
# Per-run JSONL file logger
# ---------------------------------------------------------------------------

class _JsonlFormatter(logging.Formatter):
    """Formats log records as JSON lines, extracting the payload from extra."""

    def format(self, record: logging.LogRecord) -> str:
        payload = getattr(record, "_payload", None)
        if isinstance(payload, dict):
            return json.dumps(payload, ensure_ascii=False, sort_keys=True)
        # fallback: minimal JSON envelope
        return json.dumps({
            "event": record.getMessage(),
            "level": record.levelname,
            "ts": datetime.now(timezone.utc).isoformat(),
        }, ensure_ascii=False, sort_keys=True)


def _create_run_file_logger(run_id: str, jsonl_path: Path) -> logging.Logger:
    """Create a dedicated stdlib logger that writes JSONL to a per-run file."""
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"activity_log.run.{run_id}")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    if not getattr(logger, "_run_file_configured", False):
        handler = RotatingFileHandler(
            filename=jsonl_path,
            maxBytes=10_000_000,
            backupCount=1,
            encoding="utf-8",
        )
        handler.setFormatter(_JsonlFormatter())
        logger.addHandler(handler)
        logger._run_file_configured = True  # type: ignore[attr-defined]
    return logger


# ---------------------------------------------------------------------------
# Factory functions (signatures unchanged)
# ---------------------------------------------------------------------------

def create_event_logger(
    *,
    sqlite_db_path: Path | None = None,
    file_logger: logging.Logger | None = None,
    base_fields: dict[str, Any] | None = None,
) -> EventLogger:
    sqlite_store = SQLiteEventStore(sqlite_db_path) if sqlite_db_path else None
    return EventLogger(
        sqlite_store=sqlite_store,
        file_logger=file_logger,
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

    file_logger = _create_run_file_logger(run_id, jsonl_path) if jsonl_path else None

    return create_event_logger(
        sqlite_db_path=sqlite_db_path,
        file_logger=file_logger,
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
    sqlite_db_path: Path | None = None
    if bool(_get_value(settings, "log_sqlite_enabled", True)):
        sqlite_db_path = Path(_get_value(settings, "log_db_path", Path("data/activity_log/logs/events.db")))

    merged_fields = dict(base_fields or {})
    merged_fields["component"] = component
    return create_event_logger(
        sqlite_db_path=sqlite_db_path,
        base_fields=merged_fields,
    )
