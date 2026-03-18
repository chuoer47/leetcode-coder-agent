from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .contest_question_ref import ContestQuestionRef


@dataclass
class ContestInfo:
    id: int
    title: str
    title_slug: str
    description: str
    duration: int
    start_time: int
    is_virtual: bool
    origin_start_time: int | None = None
    is_private: bool = False
    current_timestamp: int | None = None
    unrated: bool = False
    ranking_updated: bool = False
    question_refs: list[ContestQuestionRef] = field(default_factory=list)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ContestInfo":
        questions = payload.get("question_refs", payload.get("questions", []))
        question_refs = [
            item if isinstance(item, ContestQuestionRef) else ContestQuestionRef.from_dict(item)
            for item in questions
            if isinstance(item, (dict, ContestQuestionRef))
        ]
        origin_start_time = payload.get("origin_start_time")
        current_timestamp = payload.get("current_timestamp")
        return cls(
            id=int(payload.get("id", 0) or 0),
            title=str(payload.get("title", "") or ""),
            title_slug=str(payload.get("title_slug", "") or "").strip().lower(),
            description=str(payload.get("description", "") or ""),
            duration=int(payload.get("duration", 0) or 0),
            start_time=int(payload.get("start_time", 0) or 0),
            is_virtual=bool(payload.get("is_virtual", False)),
            origin_start_time=int(origin_start_time) if origin_start_time not in (None, "") else None,
            is_private=bool(payload.get("is_private", False)),
            current_timestamp=int(current_timestamp) if current_timestamp not in (None, "") else None,
            unrated=bool(payload.get("unrated", False)),
            ranking_updated=bool(payload.get("ranking_updated", False)),
            question_refs=question_refs,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "title_slug": self.title_slug,
            "description": self.description,
            "duration": self.duration,
            "start_time": self.start_time,
            "is_virtual": self.is_virtual,
            "origin_start_time": self.origin_start_time,
            "is_private": self.is_private,
            "current_timestamp": self.current_timestamp,
            "unrated": self.unrated,
            "ranking_updated": self.ranking_updated,
            "question_refs": [item.to_dict() for item in self.question_refs],
        }
