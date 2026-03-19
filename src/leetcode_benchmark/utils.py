from __future__ import annotations

import ast
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from leetcode_multi_agent.model import Problem


_CODE_FENCE = "```"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_run_id(prefix: str, slug: str) -> str:
    safe_prefix = str(prefix or "run").strip().replace(" ", "-") or "run"
    safe_slug = str(slug or "problem").strip().replace(" ", "-") or "problem"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return f"{safe_prefix}_{stamp}_{safe_slug}"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_problem_with_raw(problem_path: Path) -> tuple[Problem, dict[str, Any]]:
    raw = read_json(problem_path)
    if not isinstance(raw, dict):
        raise ValueError(f"题目文件格式错误: {problem_path}")
    return Problem.from_dict(raw), raw


def topic_tags_from_raw(raw_problem: dict[str, Any]) -> list[str]:
    metadata = raw_problem.get("metadata")
    if not isinstance(metadata, dict):
        return []
    raw_tags = metadata.get("topic_tags")
    if not isinstance(raw_tags, list):
        return []
    tags: list[str] = []
    for item in raw_tags:
        if isinstance(item, dict):
            name = str(item.get("name", "")).strip()
            if name:
                tags.append(name)
            continue
        text = str(item).strip()
        if text:
            tags.append(text)
    return tags


def difficulty_from_raw(raw_problem: dict[str, Any]) -> str:
    metadata = raw_problem.get("metadata")
    if not isinstance(metadata, dict):
        return ""
    return str(metadata.get("difficulty", "")).strip()


def normalize_code_text(raw: Any) -> str:
    text = str(raw or "")
    if not text.strip():
        return ""

    candidate = text.strip()
    if candidate.startswith(_CODE_FENCE):
        stripped = _extract_first_fenced_block(candidate)
        if stripped:
            candidate = stripped

    if len(candidate) >= 2 and candidate[0] == candidate[-1] and candidate[0] in {'"', "'"}:
        try:
            parsed = json.loads(candidate) if candidate[0] == '"' else ast.literal_eval(candidate)
            if isinstance(parsed, str):
                candidate = parsed
        except Exception:
            pass

    if "\n" not in candidate and ("\\n" in candidate or "\\r\\n" in candidate):
        try:
            decoded = bytes(candidate, "utf-8").decode("unicode_escape")
            if "\n" in decoded:
                candidate = decoded
        except Exception:
            pass

    candidate = _trim_non_code_lines(candidate)
    candidate = _trim_trailing_non_code(candidate)
    return candidate.strip()


def _extract_first_fenced_block(text: str) -> str:
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if line.strip().startswith(_CODE_FENCE):
            start = idx + 1
            break
    if start is None:
        return text
    for idx in range(start, len(lines)):
        if lines[idx].strip().startswith(_CODE_FENCE):
            return "\n".join(lines[start:idx]).strip()
    return "\n".join(lines[start:]).strip()


def _trim_non_code_lines(text: str) -> str:
    lines = text.splitlines()
    code_markers = ("from ", "import ", "def ", "class ", "@", "if ", "for ", "while ", "try:", "#")
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(code_markers) or stripped.startswith(("\"\"\"", "'''")):
            return "\n".join(lines[idx:])
    return text


def _trim_trailing_non_code(text: str) -> str:
    lines = text.splitlines()
    if not lines:
        return text
    for end in range(len(lines), 0, -1):
        candidate = "\n".join(lines[:end]).strip()
        if not candidate:
            continue
        try:
            ast.parse(candidate)
            return candidate
        except Exception:
            continue
    return text


def ensure_callable_entrypoint(code: str, function_name: str) -> str:
    raw = str(code or "").strip()
    if not raw:
        return raw
    try:
        module = ast.parse(raw)
    except Exception:
        return raw

    if _has_top_level_function(module, function_name):
        return raw
    if _has_solution_method(module, function_name):
        wrapper = "\n\n".join(
            [
                raw,
                f"def {function_name}(*args, **kwargs):\n    return Solution().{function_name}(*args, **kwargs)\n",
            ]
        )
        return wrapper
    return raw


def _has_top_level_function(module: ast.Module, function_name: str) -> bool:
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            return True
    return False


def _has_solution_method(module: ast.Module, function_name: str) -> bool:
    for node in module.body:
        if not isinstance(node, ast.ClassDef) or node.name != "Solution":
            continue
        for child in node.body:
            if isinstance(child, ast.FunctionDef) and child.name == function_name:
                return True
    return False


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists() or not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except Exception:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows
