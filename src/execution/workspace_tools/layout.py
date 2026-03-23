from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .errors import WorkspaceNotInitializedError, WorkspaceValidationError

_LOGGER = logging.getLogger(__name__)


WorkspaceFileName = Literal["solution.py", "oracle.py", "gen_cases.py", "cases.json"]

WORKSPACE_DIRNAME = "workspace"
PATCHES_DIRNAME = "patches"
OBSERVATIONS_DIRNAME = "observations"

ALLOWED_WORKSPACE_FILES: set[str] = {
    "solution.py",
    "oracle.py",
    "gen_cases.py",
    "cases.json",
}


def _safe_filename(name: str) -> str:
    text = str(name or "").strip()
    if not text:
        raise WorkspaceValidationError("filename 不能为空")
    if "/" in text or "\\" in text:
        raise WorkspaceValidationError(f"filename 不允许包含路径分隔符: {text!r}")
    if ".." in text:
        raise WorkspaceValidationError(f"filename 不允许包含 '..': {text!r}")
    return text


@dataclass(frozen=True)
class RunWorkspace:
    """本次 run 的工作区约定。

    run_root: outputs/<project>/<slug>/<run_id>/
      workspace/: 供 agent 写代码/补丁的固定目录
      patches/:   每次补丁落盘
      observations/: 每次工具调用的观测落盘
    """

    run_root: Path
    workspace_root: Path
    patches_dir: Path
    observations_dir: Path

    @classmethod
    def from_run_root(cls, run_root: Path | str) -> "RunWorkspace":
        root = Path(run_root).expanduser().resolve()
        if not root.exists() or not root.is_dir():
            raise WorkspaceNotInitializedError(f"run_root 不存在或不是目录: {root}")

        return cls(
            run_root=root,
            workspace_root=root / WORKSPACE_DIRNAME,
            patches_dir=root / PATCHES_DIRNAME,
            observations_dir=root / OBSERVATIONS_DIRNAME,
        )

    def ensure_layout(self) -> None:
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.patches_dir.mkdir(parents=True, exist_ok=True)
        self.observations_dir.mkdir(parents=True, exist_ok=True)

        # 读权限需要对“其他用户”开放，以便 nsjail/rootless 场景可读取（写操作通常走 process backend）。
        for p in (self.workspace_root, self.patches_dir, self.observations_dir):
            try:
                p.chmod(0o755)
            except Exception as exc:
                # chmod 失败不阻断：有些文件系统/权限场景下不允许修改。
                _LOGGER.warning("workspace chmod skipped path=%s error=%s", str(p), exc)

    def resolve_workspace_file(self, filename: str) -> Path:
        clean = _safe_filename(filename)
        if clean not in ALLOWED_WORKSPACE_FILES:
            raise WorkspaceValidationError(f"不允许修改/访问的 workspace 文件: {clean}")
        return (self.workspace_root / clean).resolve()
