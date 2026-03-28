from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .contest_info import ContestInfo


@dataclass
class ContestCacheResult:
    contest: ContestInfo
    raw_path: Path
    cache_hit: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "contest": self.contest.to_dict(),
            "raw_path": str(self.raw_path),
            "cache_hit": self.cache_hit,
        }
