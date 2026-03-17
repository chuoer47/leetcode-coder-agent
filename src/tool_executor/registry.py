from __future__ import annotations

from dataclasses import dataclass

from .model import ToolDefinition


@dataclass(frozen=True)
class _ToolNameBinding:
    primary_name: str


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}
        self._name_bindings: dict[str, _ToolNameBinding] = {}

    def register(self, definition: ToolDefinition, overwrite: bool = False) -> None:
        primary = definition.name
        existing = self._tools.get(primary)
        if existing is not None and not overwrite:
            raise ValueError(f"工具已存在: {primary}")
        self._tools[primary] = definition

        names = [primary, *definition.aliases]
        for name in names:
            if not overwrite and name in self._name_bindings and self._name_bindings[name].primary_name != primary:
                raise ValueError(f"工具别名冲突: {name}")
            self._name_bindings[name] = _ToolNameBinding(primary_name=primary)

    def unregister(self, name: str) -> None:
        definition = self.get(name)
        del self._tools[definition.name]
        for alias in [definition.name, *definition.aliases]:
            self._name_bindings.pop(alias, None)

    def get(self, name: str) -> ToolDefinition:
        key = name.strip()
        if key not in self._name_bindings:
            raise KeyError(f"未注册工具: {name}")
        primary = self._name_bindings[key].primary_name
        return self._tools[primary]

    def has(self, name: str) -> bool:
        return name.strip() in self._name_bindings

    def list_definitions(self) -> list[ToolDefinition]:
        return sorted(self._tools.values(), key=lambda item: item.name)

    def list_names(self) -> list[str]:
        return sorted(self._tools.keys())
