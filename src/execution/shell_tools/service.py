from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ..model import SandboxPolicy
from .base import ShellToolRuntime
from .commands import environment_info, list_directory, read_file, search_text, write_file


ShellToolHandler = Callable[[dict[str, Any], ShellToolRuntime], dict[str, Any]]


_TOOL_HANDLERS: dict[str, ShellToolHandler] = {
    "shell_list_directory": list_directory.execute,
    "shell_read_file": read_file.execute,
    "shell_search_text": search_text.execute,
    "shell_write_file": write_file.execute,
    "shell_environment_info": environment_info.execute,
}


class ShellToolService:
    def __init__(
        self,
        *,
        sandbox_policy: SandboxPolicy,
        workspace_root: Path,
        default_timeout_seconds: float = 5.0,
    ) -> None:
        self.sandbox_policy = sandbox_policy
        self.workspace_root = workspace_root.resolve()
        self.default_timeout_seconds = max(0.2, float(default_timeout_seconds))

    def execute(self, tool_name: str, arguments: dict[str, Any] | None = None, *, allow_mutation: bool = False) -> dict[str, Any]:
        name = str(tool_name).strip()
        if name not in _TOOL_HANDLERS:
            raise KeyError(f"未注册 shell 工具: {tool_name}")

        runtime = ShellToolRuntime(
            sandbox_policy=self.sandbox_policy,
            workspace_root=self.workspace_root,
            allow_mutation=allow_mutation,
            default_timeout_seconds=self.default_timeout_seconds,
        )
        return _TOOL_HANDLERS[name](arguments or {}, runtime)

    def list_directory(self, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.execute("shell_list_directory", arguments=arguments, allow_mutation=False)

    def read_file(self, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.execute("shell_read_file", arguments=arguments, allow_mutation=False)

    def search_text(self, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.execute("shell_search_text", arguments=arguments, allow_mutation=False)

    def write_file(self, arguments: dict[str, Any] | None = None, *, allow_mutation: bool = False) -> dict[str, Any]:
        return self.execute("shell_write_file", arguments=arguments, allow_mutation=allow_mutation)

    def environment_info(self, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.execute("shell_environment_info", arguments=arguments, allow_mutation=False)
