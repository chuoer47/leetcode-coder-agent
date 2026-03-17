from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from ..constants import SOURCE_BUILTIN, SUPPORTED_TOOL_SOURCES


ToolHandler = Callable[[dict[str, Any], "ToolRuntimeContext"], Any]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    handler: ToolHandler
    source: str = SOURCE_BUILTIN
    readonly: bool = True
    approval_required: bool = False
    sandbox: str = "auto"
    retry_attempts: int = 1
    retry_backoff_seconds: float = 0.0
    degrade_to: str | None = None
    timeout_seconds: float | None = None
    description: str = ""
    aliases: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        name = self.name.strip()
        if not name:
            raise ValueError("工具名不能为空")
        source = self.source.strip().lower()
        if source not in SUPPORTED_TOOL_SOURCES:
            raise ValueError(f"不支持的工具来源: {self.source}")
        if self.retry_attempts < 1:
            raise ValueError("retry_attempts 必须 >= 1")
        if self.retry_backoff_seconds < 0:
            raise ValueError("retry_backoff_seconds 必须 >= 0")
        if self.timeout_seconds is not None and self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds 必须 > 0")

        clean_aliases: list[str] = []
        seen: set[str] = set()
        for alias in self.aliases:
            item = alias.strip()
            if not item or item == name or item in seen:
                continue
            seen.add(item)
            clean_aliases.append(item)

        object.__setattr__(self, "name", name)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "aliases", tuple(clean_aliases))


from .tool_runtime_context import ToolRuntimeContext
