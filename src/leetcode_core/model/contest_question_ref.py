from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ContestQuestionRef:
    id: int
    question_id: str
    credit: int
    title: str
    english_title: str
    title_slug: str
    category_slug: str
    difficulty: int

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ContestQuestionRef":
        return cls(
            id=int(payload.get("id", 0) or 0),
            question_id=str(payload.get("question_id", "") or ""),
            credit=int(payload.get("credit", 0) or 0),
            title=str(payload.get("title", "") or ""),
            english_title=str(payload.get("english_title", "") or ""),
            title_slug=str(payload.get("title_slug", "") or "").strip().lower(),
            category_slug=str(payload.get("category_slug", "") or ""),
            difficulty=int(payload.get("difficulty", 0) or 0),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "question_id": self.question_id,
            "credit": self.credit,
            "title": self.title,
            "english_title": self.english_title,
            "title_slug": self.title_slug,
            "category_slug": self.category_slug,
            "difficulty": self.difficulty,
        }
