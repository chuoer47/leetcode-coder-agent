from __future__ import annotations

from pydantic import ValidationError

from ..model import NotePayload
from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


def parse_note_response(response: dict) -> NotePayload:
    _ = coerce_schema_version(response)
    try:
        return NotePayload.model_validate(response)
    except ValidationError as exc:
        raise ProtocolValidationError(f"NoteWriter 响应格式错误: {exc}") from exc
