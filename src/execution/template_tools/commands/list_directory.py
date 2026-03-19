from __future__ import annotations

from typing import Any

from ...shell_tools.base import ShellToolRuntime
from ...shell_tools.commands.list_directory import execute as shell_list_directory_execute



def execute(arguments: dict[str, Any], runtime: ShellToolRuntime) -> dict[str, Any]:
    payload = dict(arguments)
    payload.setdefault("path", ".")
    payload.setdefault("include_hidden", False)
    result = shell_list_directory_execute(payload, runtime)
    result["template_root"] = str(runtime.workspace_root)
    return result
