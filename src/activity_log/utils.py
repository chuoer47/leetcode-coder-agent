from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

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


def to_jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_jsonable(item) for item in value]
    return str(value)


def strip_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def get_setting(settings: Any | None, key: str, default: Any) -> Any:
    if settings is None:
        return default
    return getattr(settings, key, default)
