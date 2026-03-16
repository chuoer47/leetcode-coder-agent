from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class NoteResult:
    markdown: str
    template_card: str
    reflection: str
    mistake_patterns: list[str] = field(default_factory=list)
    trigger_signals: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "template_card": self.template_card,
            "reflection": self.reflection,
            "mistake_patterns": self.mistake_patterns,
            "trigger_signals": self.trigger_signals,
        }
