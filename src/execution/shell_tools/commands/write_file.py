from __future__ import annotations

import sys
from typing import Any

from ..base import ShellToolRuntime, as_bool, as_float


_PY_WRITE_SNIPPET = (
    "from pathlib import Path\n"
    "import sys\n"
    "target = Path(sys.argv[1])\n"
    "mode = sys.argv[2]\n"
    "data = sys.stdin.read()\n"
    "with target.open(mode, encoding='utf-8') as f:\n"
    "    f.write(data)\n"
)


def execute(arguments: dict[str, Any], runtime: ShellToolRuntime) -> dict[str, Any]:
    runtime.ensure_mutation_allowed()

    target = runtime.resolve_path(str(arguments.get("path", "")), allow_missing=True, require_directory=False)
    create_parents = as_bool(arguments, "create_parents", default=True)
    append = as_bool(arguments, "append", default=False)
    timeout_seconds = as_float(arguments, "timeout_seconds", default=5.0, min_value=0.2, max_value=60.0)
    content = str(arguments.get("content", ""))

    if target.exists() and target.is_dir():
        raise IsADirectoryError(f"目标是目录，无法写入文件: {target}")

    if create_parents:
        target.parent.mkdir(parents=True, exist_ok=True)
    elif not target.parent.exists():
        raise FileNotFoundError(f"父目录不存在: {target.parent}")

    mode = "a" if append else "w"
    command = [sys.executable, "-c", _PY_WRITE_SNIPPET, str(target), mode]
    result = runtime.run(
        command,
        cwd=target.parent,
        timeout_seconds=timeout_seconds,
        input_text=content,
    )
    if result.timed_out:
        raise TimeoutError(f"写入文件超时: {target}")
    if result.returncode != 0:
        stderr = result.stderr.strip() or "unknown error"
        raise RuntimeError(f"写入文件失败: {stderr}")

    return {
        "path": str(target),
        "append": append,
        "bytes_written": len(content.encode("utf-8")),
        "backend": result.backend,
        "sandbox_degraded": bool(getattr(result, "sandbox_degraded", False)),
        "degrade_reason": str(getattr(result, "degrade_reason", "") or ""),
        "elapsed_ms": round(result.elapsed_ms, 2),
        "command": result.command,
    }
