from __future__ import annotations

from dataclasses import dataclass

from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


@dataclass(frozen=True)
class NotePayload:
    schema_version: str
    template_card: str
    reflection: str
    mistake_patterns: list[str]
    trigger_signals: list[str]


def parse_note_response(response: dict) -> NotePayload:
    schema_version = coerce_schema_version(response)

    template_card = str(response.get("template_card", "")).strip()
    reflection = str(response.get("reflection", "")).strip()
    mistake_patterns = response.get("mistake_patterns", [])
    trigger_signals = response.get("trigger_signals", [])

    if not template_card:
        raise ProtocolValidationError("NoteWriter template_card 为空")
    if not reflection:
        raise ProtocolValidationError("NoteWriter reflection 为空")
    if not isinstance(mistake_patterns, list):
        raise ProtocolValidationError("NoteWriter mistake_patterns 必须为数组")
    if not isinstance(trigger_signals, list):
        raise ProtocolValidationError("NoteWriter trigger_signals 必须为数组")

    return NotePayload(
        schema_version=schema_version,
        template_card=template_card,
        reflection=reflection,
        mistake_patterns=[str(item) for item in mistake_patterns],
        trigger_signals=[str(item) for item in trigger_signals],
    )
