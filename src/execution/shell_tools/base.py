from __future__ import annotations

from pathlib import Path
from typing import Any

from ..model import SandboxPolicy
from ..sandbox.runner import run_command


class ShellToolRuntime:
    def __init__(
        self,
        *,
        sandbox_policy: SandboxPolicy,
        workspace_root: Path,
        allow_mutation: bool,
        default_timeout_seconds: float = 5.0,
    ) -> None:
        self.sandbox_policy = sandbox_policy
        self.workspace_root = workspace_root.resolve()
        self.allow_mutation = bool(allow_mutation)
        self.default_timeout_seconds = max(0.2, float(default_timeout_seconds))

    def resolve_path(
        self,
        raw_path: str,
        *,
        allow_missing: bool = False,
        require_directory: bool = False,
    ) -> Path:
        text = str(raw_path or "").strip()
        if not text:
            raise ValueError("path 不能为空")

        candidate = Path(text)
        if not candidate.is_absolute():
            candidate = self.workspace_root / candidate
        resolved = candidate.resolve()

        if not self._is_within_workspace(resolved):
            raise PermissionError(f"访问路径越界: {resolved}")

        if not allow_missing and not resolved.exists():
            raise FileNotFoundError(f"路径不存在: {resolved}")

        if require_directory and resolved.exists() and not resolved.is_dir():
            raise NotADirectoryError(f"不是目录: {resolved}")

        return resolved

    def run(
        self,
        command: list[str],
        *,
        cwd: Path,
        timeout_seconds: float | None = None,
        input_text: str | None = None,
    ):
        timeout = self.default_timeout_seconds if timeout_seconds is None else max(0.2, float(timeout_seconds))
        return run_command(
            command=command,
            timeout_seconds=timeout,
            policy=self.sandbox_policy,
            cwd=cwd,
            input_text=input_text,
        )

    def ensure_mutation_allowed(self) -> None:
        if not self.allow_mutation:
            raise PermissionError("当前上下文为只读，不允许写入")

    def _is_within_workspace(self, target: Path) -> bool:
        root = self.workspace_root
        if target == root:
            return True
        return root in target.parents


def as_int(arguments: dict[str, Any], key: str, default: int, min_value: int, max_value: int) -> int:
    value = arguments.get(key, default)
    number = int(value)
    return max(min_value, min(max_value, number))


def as_bool(arguments: dict[str, Any], key: str, default: bool = False) -> bool:
    value = arguments.get(key, default)
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    return bool(default)


def as_float(arguments: dict[str, Any], key: str, default: float, min_value: float, max_value: float) -> float:
    value = arguments.get(key, default)
    number = float(value)
    return max(min_value, min(max_value, number))
