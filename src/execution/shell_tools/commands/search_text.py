from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from ..base import ShellToolRuntime, as_bool, as_float, as_int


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
    glob = str(arguments.get("glob", "*")).strip() or "*"
    max_matches = as_int(arguments, "max_matches", default=20, min_value=1, max_value=200)
    case_sensitive = as_bool(arguments, "case_sensitive", default=False)
    timeout_seconds = as_float(arguments, "timeout_seconds", default=5.0, min_value=0.2, max_value=60.0)

    has_rg = shutil.which("rg") is not None
    rg_json_mode = False
    if has_rg:
        command = ["rg", "-n", "--no-heading", "--color", "never"]
        if not case_sensitive:
            command.append("-i")
        command.extend(["--glob", glob, query, str(target)])
        command_json = ["rg", "--json"]
        if not case_sensitive:
            command_json.append("-i")
        command_json.extend(["--glob", glob, query, str(target)])
        rg_json_mode = True
    else:
        command_json = []
        rg_json_mode = False
    if not has_rg:
        command = ["grep", "-RIn", "--binary-files=without-match", "--include", glob]
        if not case_sensitive:
            command.append("-i")
        command.extend([query, str(target)])

    result = runtime.run(command_json if rg_json_mode else command, cwd=target, timeout_seconds=timeout_seconds)
    if result.timed_out:
        raise TimeoutError(f"文本搜索超时: {query}")
    if result.returncode not in {0, 1}:
        stderr = result.stderr.strip() or "unknown error"
        raise RuntimeError(f"文本搜索失败: {stderr}")

    matches: list[dict[str, Any]] = []
    all_lines = [line for line in (result.stdout or "").splitlines() if line.strip()]
    if rg_json_mode:
        for raw_line in all_lines:
            try:
                payload = json.loads(raw_line)
            except Exception:
                continue
            if not isinstance(payload, dict) or payload.get("type") != "match":
                continue
            data = payload.get("data", {})
            path_obj = data.get("path", {})
            line_no = int(data.get("line_number", 0) or 0)
            submatches = data.get("submatches") or []
            preview = ""
            if isinstance(submatches, list) and submatches:
                first = submatches[0]
                if isinstance(first, dict):
                    preview = str(first.get("match", {}).get("text", "")).strip()
            if not preview:
                preview = str(data.get("lines", {}).get("text", "")).strip()
            file_path = str(path_obj.get("text", "")).strip()
            if not file_path or line_no <= 0:
                continue
            matches.append(
                {
                    "path": _relative_to_root(Path(file_path), runtime.workspace_root),
                    "line": line_no,
                    "preview": preview,
                }
            )
            if len(matches) >= max_matches:
                break
    else:
        for raw_line in all_lines:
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
        "truncated": len(all_lines) > len(matches),
        "backend": result.backend,
        "sandbox_degraded": bool(getattr(result, "sandbox_degraded", False)),
        "degrade_reason": str(getattr(result, "degrade_reason", "") or ""),
        "elapsed_ms": round(result.elapsed_ms, 2),
        "command": result.command,
        "workspace_root": str(runtime.workspace_root),
    }
