from __future__ import annotations


class WorkspaceToolError(RuntimeError):
    """workspace_tools 相关的统一异常基类。"""


class WorkspaceNotInitializedError(WorkspaceToolError):
    """run_root/workspace 未初始化或缺失。"""


class WorkspacePatchError(WorkspaceToolError):
    """unified diff 应用失败。"""


class WorkspaceValidationError(WorkspaceToolError):
    """输入不合法（越界、文件不允许等）。"""

