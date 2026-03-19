from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ..model import SandboxPolicy
from ..shell_tools.base import ShellToolRuntime
from .commands import list_directory, read_file, search_text


TemplateToolHandler = Callable[[dict[str, Any], ShellToolRuntime], dict[str, Any]]


_TOOL_HANDLERS: dict[str, TemplateToolHandler] = {
    "template_list_directory": list_directory,
    "template_read_file": read_file,
    "template_search_text": search_text,
}


class TemplateToolService:
    def __init__(
        self,
        *,
        sandbox_policy: SandboxPolicy,
        template_root: Path,
        default_timeout_seconds: float = 5.0,
    ) -> None:
        self.sandbox_policy = sandbox_policy
        self.template_root = template_root.resolve()
        self.default_timeout_seconds = max(0.2, float(default_timeout_seconds))

    def execute(self, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        name = str(tool_name).strip()
        if name not in _TOOL_HANDLERS:
            raise KeyError(f"未注册模板工具: {tool_name}")
        runtime = ShellToolRuntime(
            sandbox_policy=self.sandbox_policy,
            workspace_root=self.template_root,
            allow_mutation=False,
            default_timeout_seconds=self.default_timeout_seconds,
        )
        return _TOOL_HANDLERS[name](arguments or {}, runtime)

    def list_directory(self, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.execute("template_list_directory", arguments)

    def read_file(self, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.execute("template_read_file", arguments)

    def search_text(self, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.execute("template_search_text", arguments)
