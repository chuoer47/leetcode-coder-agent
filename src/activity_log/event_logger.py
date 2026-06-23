from __future__ import annotations

import logging
import structlog
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from .sqlite_store import SQLiteEventStore
from .utils import LOG_SCHEMA_VERSION, normalize_log_level, strip_none, to_jsonable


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
        merged.update(strip_none(fields))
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
            **strip_none(self.base_fields),
            **strip_none(fields),
        }
        payload = to_jsonable(payload)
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
