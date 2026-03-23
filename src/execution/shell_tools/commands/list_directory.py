from __future__ import annotations

from typing import Any

from ..base import ShellToolRuntime, as_bool, as_float, as_int


def execute(arguments: dict[str, Any], runtime: ShellToolRuntime) -> dict[str, Any]:
    target = runtime.resolve_path(
        str(arguments.get("path", ".")),
        allow_missing=False,
        require_directory=True,
    )
    recursive = as_bool(arguments, "recursive", default=False)
    include_hidden = as_bool(arguments, "include_hidden", default=True)
    max_entries = as_int(arguments, "max_entries", default=200, min_value=1, max_value=2000)
    timeout_seconds = as_float(arguments, "timeout_seconds", default=5.0, min_value=0.2, max_value=60.0)

    if recursive:
        max_depth = as_int(arguments, "max_depth", default=3, min_value=1, max_value=12)
        command = ["find", str(target), "-maxdepth", str(max_depth)]
        if not include_hidden:
            command.extend(["-not", "-path", "*/.*"])
    else:
        command = ["ls", "-la" if include_hidden else "-l", str(target)]

    result = runtime.run(command, cwd=target, timeout_seconds=timeout_seconds)
    if result.timed_out:
        raise TimeoutError(f"命令超时: {' '.join(command)}")
    if result.returncode != 0:
        stderr = result.stderr.strip() or "unknown error"
        raise RuntimeError(f"命令执行失败: {stderr}")

    lines = [line for line in (result.stdout or "").splitlines() if line.strip()]
    truncated = len(lines) > max_entries
    if truncated:
        lines = lines[:max_entries]

    return {
        "path": str(target),
        "recursive": recursive,
        "include_hidden": include_hidden,
        "entries": lines,
        "entries_count": len(lines),
        "truncated": truncated,
        "backend": result.backend,
        "sandbox_degraded": bool(getattr(result, "sandbox_degraded", False)),
        "degrade_reason": str(getattr(result, "degrade_reason", "") or ""),
        "elapsed_ms": round(result.elapsed_ms, 2),
        "command": result.command,
    }
