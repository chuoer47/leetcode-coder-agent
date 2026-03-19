from __future__ import annotations

from typing import Any

from ...shell_tools.base import ShellToolRuntime
from ...shell_tools.commands.read_file import execute as shell_read_file_execute



def execute(arguments: dict[str, Any], runtime: ShellToolRuntime) -> dict[str, Any]:
    result = shell_read_file_execute(arguments, runtime)
    result["template_root"] = str(runtime.workspace_root)
    return result
