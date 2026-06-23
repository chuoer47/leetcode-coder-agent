from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

import structlog

from .event_logger import EventLogger
from .sqlite_store import SQLiteEventStore
from .utils import get_setting, normalize_log_level

_structlog_configured = False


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
    """Formatter for JSON file output."""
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
    """Formatter for console output."""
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
# Application logger setup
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

    resolved_log_dir = Path(log_dir or get_setting(settings, "log_dir", Path("data/activity_log/logs")))
    resolved_log_level = str(log_level or get_setting(settings, "log_level", "INFO"))
    resolved_log_format = str(log_format or get_setting(settings, "log_format", "both")).strip().lower()
    resolved_log_max_bytes = int(log_max_bytes or get_setting(settings, "log_max_bytes", 5_000_000))
    resolved_log_backup_count = int(log_backup_count or get_setting(settings, "log_backup_count", 5))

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
# Factory functions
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
    if bool(get_setting(settings, "log_jsonl_per_run", True)):
        jsonl_path = output_dir / "logs" / "run.jsonl"

    sqlite_db_path: Path | None = None
    if bool(get_setting(settings, "log_sqlite_enabled", True)):
        sqlite_db_path = Path(get_setting(settings, "log_db_path", Path("data/activity_log/logs/events.db")))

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
    if bool(get_setting(settings, "log_sqlite_enabled", True)):
        sqlite_db_path = Path(get_setting(settings, "log_db_path", Path("data/activity_log/logs/events.db")))

    merged_fields = dict(base_fields or {})
    merged_fields["component"] = component
    return create_event_logger(
        sqlite_db_path=sqlite_db_path,
        base_fields=merged_fields,
    )
