from __future__ import annotations

from typing import Any

from ..base import ShellToolRuntime, as_float, as_int


def execute(arguments: dict[str, Any], runtime: ShellToolRuntime) -> dict[str, Any]:
    target = runtime.resolve_path(str(arguments.get("path", "")), allow_missing=False, require_directory=False)
    if target.is_dir():
        raise IsADirectoryError(f"目标是目录，无法读取文件: {target}")

    start_line = as_int(arguments, "start_line", default=1, min_value=1, max_value=1_000_000)
    end_line = as_int(arguments, "end_line", default=0, min_value=0, max_value=1_000_000)
    max_chars = as_int(arguments, "max_chars", default=20_000, min_value=64, max_value=200_000)
    timeout_seconds = as_float(arguments, "timeout_seconds", default=5.0, min_value=0.2, max_value=60.0)

    result = runtime.run(["cat", str(target)], cwd=target.parent, timeout_seconds=timeout_seconds)
    if result.timed_out:
        raise TimeoutError(f"读取文件超时: {target}")
    if result.returncode != 0:
        stderr = result.stderr.strip() or "unknown error"
        raise RuntimeError(f"读取文件失败: {stderr}")

    all_lines = (result.stdout or "").splitlines()
    start_idx = start_line - 1
    if end_line > 0 and end_line >= start_line:
        selected_lines = all_lines[start_idx:end_line]
    else:
        selected_lines = all_lines[start_idx:]

    content = "\n".join(selected_lines)
    truncated = len(content) > max_chars
    if truncated:
        content = content[:max_chars] + "...(truncated)"

    return {
        "path": str(target),
        "line_start": start_line,
        "line_end": end_line if end_line > 0 else None,
        "total_lines": len(all_lines),
        "content": content,
        "truncated": truncated,
        "backend": result.backend,
        "sandbox_degraded": bool(getattr(result, "sandbox_degraded", False)),
        "degrade_reason": str(getattr(result, "degrade_reason", "") or ""),
        "elapsed_ms": round(result.elapsed_ms, 2),
        "command": result.command,
    }
