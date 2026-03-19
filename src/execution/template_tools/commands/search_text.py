from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from ...shell_tools.base import ShellToolRuntime, as_bool, as_float, as_int



def _relative_to_root(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except Exception:
        return str(path)



def execute(arguments: dict[str, Any], runtime: ShellToolRuntime) -> dict[str, Any]:
    query = str(arguments.get("query", arguments.get("pattern", ""))).strip()
    if not query:
        raise ValueError("query 不能为空")

    target = runtime.resolve_path(
        str(arguments.get("path", ".")),
        allow_missing=False,
        require_directory=True,
    )
    glob = str(arguments.get("glob", "*.py")).strip() or "*.py"
    max_matches = as_int(arguments, "max_matches", default=20, min_value=1, max_value=200)
    case_sensitive = as_bool(arguments, "case_sensitive", default=False)
    timeout_seconds = as_float(arguments, "timeout_seconds", default=5.0, min_value=0.2, max_value=60.0)

    if shutil.which("rg"):
        command = ["rg", "-n", "--no-heading", "--color", "never"]
        if not case_sensitive:
            command.append("-i")
        command.extend(["--glob", glob, query, str(target)])
    else:
        command = ["grep", "-RIn", "--binary-files=without-match", "--include", glob]
        if not case_sensitive:
            command.append("-i")
        command.extend([query, str(target)])

    result = runtime.run(command, cwd=target, timeout_seconds=timeout_seconds)
    if result.timed_out:
        raise TimeoutError(f"模板搜索超时: {query}")
    if result.returncode not in {0, 1}:
        stderr = result.stderr.strip() or "unknown error"
        raise RuntimeError(f"模板搜索失败: {stderr}")

    matches: list[dict[str, Any]] = []
    for raw_line in (result.stdout or "").splitlines():
        if not raw_line.strip():
            continue
        parts = raw_line.split(":", 2)
        if len(parts) != 3:
            continue
        file_path, line_no, line_text = parts
        matches.append(
            {
                "path": _relative_to_root(Path(file_path), runtime.workspace_root),
                "line": int(line_no),
                "preview": line_text.strip(),
            }
        )
        if len(matches) >= max_matches:
            break

    return {
        "query": query,
        "path": _relative_to_root(target, runtime.workspace_root),
        "glob": glob,
        "case_sensitive": case_sensitive,
        "matches": matches,
        "match_count": len(matches),
        "truncated": result.returncode == 0 and len((result.stdout or "").splitlines()) > len(matches),
        "backend": result.backend,
        "elapsed_ms": round(result.elapsed_ms, 2),
        "command": result.command,
        "template_root": str(runtime.workspace_root),
    }
