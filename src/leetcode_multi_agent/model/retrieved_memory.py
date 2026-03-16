from __future__ import annotations

from dataclasses import dataclass, field

from ._helpers import round2


@dataclass
class RetrievedMemory:
    memory_id: int
    slug: str
    title: str
    score: float
    template_card: str
    reflection: str
    mistake_patterns: list[str] = field(default_factory=list)
    trigger_signals: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)

    def to_prompt_payload(self) -> dict[str, object]:
        return {
            "memory_id": self.memory_id,
            "slug": self.slug,
            "title": self.title,
            "score": round2(self.score),
            "template_card": self.template_card,
            "reflection": self.reflection,
            "mistake_patterns": self.mistake_patterns,
            "trigger_signals": self.trigger_signals,
            "keywords": self.keywords,
        }
