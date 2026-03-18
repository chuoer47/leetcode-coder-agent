from __future__ import annotations

from typing import Literal


StateName = Literal[
    "analyze",
    "implement",
    "base_test",
    "duel_generate",
    "duel_validate",
    "finalize",
]
