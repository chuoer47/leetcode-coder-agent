from __future__ import annotations


class RiskTracker:
    __slots__ = (
        "protocol_errors",
        "tool_not_allowed",
        "tool_normalize_errors",
        "submission_attempts",
        "sandbox_degrade_events",
    )

    def __init__(self) -> None:
        self.protocol_errors: int = 0
        self.tool_not_allowed: int = 0
        self.tool_normalize_errors: int = 0
        self.submission_attempts: int = 0
        self.sandbox_degrade_events: int = 0

    def inc(self, key: str, delta: int = 1) -> None:
        if not hasattr(self, key):
            raise KeyError(f"未知的 risk metric: {key}")
        current = int(getattr(self, key, 0))
        setattr(self, key, current + int(delta))

    def to_dict(self) -> dict[str, int]:
        return {
            "protocol_errors": int(self.protocol_errors),
            "tool_not_allowed": int(self.tool_not_allowed),
            "tool_normalize_errors": int(self.tool_normalize_errors),
            "submission_attempts": int(self.submission_attempts),
            "sandbox_degrade_events": int(self.sandbox_degrade_events),
        }
