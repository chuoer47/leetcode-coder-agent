from __future__ import annotations

import os
import sys
from typing import Any

from ..base import ShellToolRuntime, as_float


def _run_safe(runtime: ShellToolRuntime, command: list[str], cwd, timeout_seconds: float) -> dict[str, Any]:
    result = runtime.run(command, cwd=cwd, timeout_seconds=timeout_seconds)
    return {
        "command": result.command,
        "returncode": result.returncode,
        "stdout": (result.stdout or "").strip(),
        "stderr": (result.stderr or "").strip(),
        "timed_out": result.timed_out,
        "backend": result.backend,
        "elapsed_ms": round(result.elapsed_ms, 2),
    }


def execute(arguments: dict[str, Any], runtime: ShellToolRuntime) -> dict[str, Any]:
    timeout_seconds = as_float(arguments, "timeout_seconds", default=4.0, min_value=0.2, max_value=30.0)
    cwd = runtime.workspace_root

    commands = {
        "python_version": [sys.executable, "--version"],
        "which_python": ["which", "python"],
        "uname": ["uname", "-a"],
        "whoami": ["whoami"],
        "pwd": ["pwd"],
    }

    outputs = {name: _run_safe(runtime, cmd, cwd=cwd, timeout_seconds=timeout_seconds) for name, cmd in commands.items()}

    env_keys_raw = arguments.get("env_keys")
    env_keys: list[str] = []
    if isinstance(env_keys_raw, list):
        env_keys = [str(item).strip() for item in env_keys_raw if str(item).strip()]

    selected_env = {key: os.getenv(key, "") for key in env_keys}

    return {
        "workspace_root": str(runtime.workspace_root),
        "outputs": outputs,
        "env": selected_env,
    }
