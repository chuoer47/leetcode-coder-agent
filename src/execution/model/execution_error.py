from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ExecutionErrorType = Literal[
    "sandbox_config",
    "timeout",
    "runtime",
    "validation",
    "io",
    "network",
    "auth",
    "rate_limit",
]


@dataclass(frozen=True)
class ExecutionError:
    error_type: ExecutionErrorType
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "error_type": self.error_type,
            "message": self.message,
        }
