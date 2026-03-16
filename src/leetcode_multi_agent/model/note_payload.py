from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NotePayload:
    schema_version: str
    template_card: str
    reflection: str
    mistake_patterns: list[str]
    trigger_signals: list[str]
