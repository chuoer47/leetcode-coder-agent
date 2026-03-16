from __future__ import annotations

import hashlib
import json
import logging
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


class EventLogger:
    def __init__(
        self,
        app_logger: logging.Logger | None = None,
        jsonl_writer: JsonlWriter | None = None,
        base_fields: dict[str, Any] | None = None,
    ):
        self.app_logger = app_logger
        self.jsonl_writer = jsonl_writer
        self.base_fields = dict(base_fields or {})

    def bind(self, **fields: Any) -> "EventLogger":
        merged = dict(self.base_fields)
        merged.update(_strip_none(fields))
        return EventLogger(
            app_logger=self.app_logger,
            jsonl_writer=self.jsonl_writer,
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


def setup_application_logger(settings: Any) -> logging.Logger:
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    logger_id = hashlib.sha1(str(log_dir.resolve()).encode("utf-8")).hexdigest()[:10]
    logger = logging.getLogger(f"leetcode_multi_agent.{logger_id}")
    logger.setLevel(getattr(logging, normalize_log_level(settings.log_level), logging.INFO))
    logger.propagate = False

    if getattr(logger, "_lma_configured", False):
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    log_format = (settings.log_format or "both").strip().lower()
    if log_format in {"console", "both"}:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    file_handler = RotatingFileHandler(
        filename=log_dir / "app.log",
        maxBytes=max(1024, int(settings.log_max_bytes)),
        backupCount=max(1, int(settings.log_backup_count)),
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger._lma_configured = True  # type: ignore[attr-defined]
    return logger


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
    writer: JsonlWriter | None = None
    if bool(getattr(settings, "log_jsonl_per_run", True)):
        writer = JsonlWriter(output_dir / "logs" / "run.jsonl")

    return EventLogger(
        app_logger=app_logger,
        jsonl_writer=writer,
        base_fields={
            "run_id": run_id,
            "slug": slug,
            "backend": backend,
            "model": model,
            "llm_call_mode": llm_call_mode,
        },
    )


def _render_console_message(payload: dict[str, Any]) -> str:
    parts = [str(payload.get("event", "unknown.event"))]
    for key in (
        "status",
        "run_id",
        "slug",
        "candidate_id",
        "agent",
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
    return " ".join(parts)
