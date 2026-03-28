from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class LeetCodeCacheResult:
    slug: str
    title: str
    tests_count: int
    raw_path: Path
    normalized_path: Path
    cache_hit: bool
