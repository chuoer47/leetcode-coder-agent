from __future__ import annotations

import json
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leetcode_multi_agent.model import RunResult, TestCase

from ..model import DuelRunResult, SandboxPolicy
from ..sandbox_runner import run_command
from ..service import SandboxExecutionService
from . import audit
from .errors import WorkspacePatchError, WorkspaceValidationError
from .layout import ALLOWED_WORKSPACE_FILES, RunWorkspace

_LOGGER = logging.getLogger(__name__)


def _coerce_step(arguments: dict[str, Any]) -> int:
    raw = arguments.get("__audit_step__") or arguments.get("__audit_step") or arguments.get("audit_step")
    try:
        value = int(raw)
    except Exception:
        value = 0
    return value if value > 0 else 1


def _coerce_call_id(arguments: dict[str, Any]) -> str:
    return str(arguments.get("__call_id__", "") or arguments.get("__call_id", "") or arguments.get("call_id", "")).strip()


def _count_patch_stats(patch_text: str) -> dict[str, int]:
    added = 0
    deleted = 0
    for line in (patch_text or "").splitlines():
        if line.startswith("+++ ") or line.startswith("--- "):
            continue
        if line.startswith("+"):
            added += 1
        elif line.startswith("-"):
            deleted += 1
    return {"added": added, "deleted": deleted}


def _extract_path_token(header_line: str) -> str:
    # e.g. '--- a/solution.py\t2026-01-01' -> 'a/solution.py'
    line = header_line.strip()
    if "\t" in line:
        line = line.split("\t", 1)[0].strip()
    parts = line.split()
    if len(parts) < 2:
        return ""
    return parts[1].strip()


def _normalize_patch_text(patch_text: str) -> tuple[str, list[str]]:
    if not patch_text or not str(patch_text).strip():
        raise WorkspaceValidationError("patch_text 不能为空")

    text = str(patch_text).replace("\r\n", "\n").replace("\r", "\n")

    forbidden_markers = [
        "GIT binary patch",
        "new file mode",
        "deleted file mode",
        "rename from",
        "rename to",
        "copy from",
        "copy to",
    ]
    for marker in forbidden_markers:
        if marker in text:
            raise WorkspaceValidationError(f"patch_text 包含不允许的指令: {marker}")

    changed_files: list[str] = []
    lines = text.splitlines()
    out_lines: list[str] = []

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("--- "):
            old_path = _extract_path_token(line)
            if old_path in {"/dev/null", "dev/null"}:
                raise WorkspaceValidationError("不允许通过 patch 创建/删除文件（/dev/null）")

            if i + 1 >= len(lines) or not lines[i + 1].startswith("+++ "):
                raise WorkspaceValidationError("patch 头不完整：缺少 +++ 行")

            new_line = lines[i + 1]
            new_path = _extract_path_token(new_line)
            if new_path in {"/dev/null", "dev/null"}:
                raise WorkspaceValidationError("不允许通过 patch 创建/删除文件（/dev/null）")

            def _logical(path_token: str) -> str:
                token = str(path_token or "").strip()
                if token.startswith("a/") or token.startswith("b/"):
                    token = token[2:]
                if token.startswith("./"):
                    token = token[2:]
                if "/" in token or "\\" in token or ".." in token:
                    raise WorkspaceValidationError(f"patch 路径不合法: {path_token!r}")
                return token

            logical_old = _logical(old_path)
            logical_new = _logical(new_path)
            if logical_old != logical_new:
                raise WorkspaceValidationError("不允许通过 patch 重命名文件")
            if logical_new not in ALLOWED_WORKSPACE_FILES:
                raise WorkspaceValidationError(f"patch 目标文件不在白名单: {logical_new}")

            if logical_new not in changed_files:
                changed_files.append(logical_new)

            out_lines.append(f"--- {logical_new}")
            out_lines.append(f"+++ {logical_new}")
            i += 2
            continue

        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) >= 4:
                left = parts[2]
                right = parts[3]
                # normalize a/<file> b/<file>
                def _strip(token: str) -> str:
                    t = token.strip()
                    if t.startswith("a/") or t.startswith("b/"):
                        t = t[2:]
                    return t

                lf = _strip(left)
                rf = _strip(right)
                if lf == rf and lf in ALLOWED_WORKSPACE_FILES:
                    out_lines.append(f"diff --git a/{lf} b/{rf}")
                    i += 1
                    continue
            # keep as-is when unsure
            out_lines.append(line)
            i += 1
            continue

        out_lines.append(line)
        i += 1

    normalized = "\n".join(out_lines).rstrip() + "\n"
    if not changed_files:
        raise WorkspaceValidationError("patch_text 未包含可识别的 ---/+++ 文件头")
    return normalized, changed_files


@dataclass
class WorkspaceToolService:
    """面向 run_root/workspace 的高层工具服务（隐藏路径细节）。"""

    run_root: Path
    execution_service: SandboxExecutionService

    def _workspace(self) -> RunWorkspace:
        ws = RunWorkspace.from_run_root(self.run_root)
        ws.ensure_layout()
        return ws

    def _write_text(self, path: Path, content: str) -> int:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(content or ""), encoding="utf-8")
        try:
            path.chmod(0o644)
        except Exception as exc:
            _LOGGER.warning("workspace file chmod skipped path=%s error=%s", str(path), exc)
        return len((content or "").encode("utf-8"))

    def _read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def write_workspace_file(self, *, filename: str, content: str, arguments: dict[str, Any]) -> dict[str, Any]:
        ws = self._workspace()
        step = _coerce_step(arguments)
        call_id = _coerce_call_id(arguments)

        target = ws.resolve_workspace_file(filename)
        bytes_written = self._write_text(target, content)

        obs = {
            "tool_name": "workspace_write_file",
            "call_id": call_id,
            "status": "ok",
            "filename": filename,
            "path": str(target),
            "bytes_written": bytes_written,
        }
        audit.write_observation(workspace=ws, step=step, payload=obs)
        return {
            "filename": filename,
            "bytes_written": bytes_written,
            "path": str(target),
        }

    def read_workspace_file(
        self,
        *,
        filename: str,
        start_line: int = 1,
        end_line: int = 0,
        max_chars: int = 20_000,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        ws = self._workspace()
        step = _coerce_step(arguments)
        call_id = _coerce_call_id(arguments)

        target = ws.resolve_workspace_file(filename)
        if not target.exists():
            raise WorkspaceValidationError(f"文件不存在: {filename}")

        text = self._read_text(target)
        all_lines = text.splitlines()
        s = max(1, int(start_line))
        e = int(end_line)
        start_idx = s - 1
        if e > 0 and e >= s:
            selected = all_lines[start_idx:e]
        else:
            selected = all_lines[start_idx:]
        content = "\n".join(selected)
        truncated = len(content) > int(max_chars)
        if truncated:
            content = content[: int(max_chars)] + "...(truncated)"

        obs = {
            "tool_name": "workspace_read_file",
            "call_id": call_id,
            "status": "ok",
            "filename": filename,
            "path": str(target),
            "start_line": s,
            "end_line": e if e > 0 else None,
            "max_chars": int(max_chars),
            "truncated": truncated,
            "total_lines": len(all_lines),
        }
        audit.write_observation(workspace=ws, step=step, payload=obs)
        return {
            "filename": filename,
            "path": str(target),
            "line_start": s,
            "line_end": e if e > 0 else None,
            "total_lines": len(all_lines),
            "content": content,
            "truncated": truncated,
        }

    def apply_unified_diff(
        self,
        *,
        patch_text: str,
        policy: SandboxPolicy,
        timeout_seconds: float = 8.0,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        ws = self._workspace()
        step = _coerce_step(arguments)
        call_id = _coerce_call_id(arguments)

        patch_path = audit.write_patch(workspace=ws, step=step, patch_text=patch_text)
        normalized, changed_files = _normalize_patch_text(patch_text)
        stats = _count_patch_stats(normalized)

        if not shutil.which("git"):
            raise WorkspacePatchError("git 未安装，无法应用 unified diff")

        check_result = run_command(
            command=["git", "apply", "--check", "-p0", "--"],
            timeout_seconds=float(timeout_seconds),
            policy=policy,
            cwd=ws.workspace_root,
            input_text=normalized,
        )
        if check_result.returncode != 0:
            obs = {
                "tool_name": "workspace_apply_unified_diff",
                "call_id": call_id,
                "status": "error",
                "patch_path": str(patch_path),
                "changed_files": changed_files,
                "stats": stats,
                "error_type": "PatchCheckFailed",
                "error_message": (check_result.stderr or "").strip() or "git apply --check failed",
                "backend": check_result.backend,
                "elapsed_ms": round(check_result.elapsed_ms, 2),
            }
            audit.write_observation(workspace=ws, step=step, payload=obs)
            raise WorkspacePatchError(obs["error_message"])

        apply_result = run_command(
            command=["git", "apply", "-p0", "--"],
            timeout_seconds=float(timeout_seconds),
            policy=policy,
            cwd=ws.workspace_root,
            input_text=normalized,
        )
        if apply_result.returncode != 0:
            obs = {
                "tool_name": "workspace_apply_unified_diff",
                "call_id": call_id,
                "status": "error",
                "patch_path": str(patch_path),
                "changed_files": changed_files,
                "stats": stats,
                "error_type": "PatchApplyFailed",
                "error_message": (apply_result.stderr or "").strip() or "git apply failed",
                "backend": apply_result.backend,
                "elapsed_ms": round(apply_result.elapsed_ms, 2),
            }
            audit.write_observation(workspace=ws, step=step, payload=obs)
            raise WorkspacePatchError(obs["error_message"])

        obs = {
            "tool_name": "workspace_apply_unified_diff",
            "call_id": call_id,
            "status": "ok",
            "patch_path": str(patch_path),
            "changed_files": changed_files,
            "stats": stats,
            "backend": apply_result.backend,
            "elapsed_ms": round(apply_result.elapsed_ms, 2),
        }
        audit.write_observation(workspace=ws, step=step, payload=obs)
        return {
            "applied": True,
            "patch_path": str(patch_path),
            "changed_files": changed_files,
            "stats": stats,
            "backend": apply_result.backend,
            "elapsed_ms": round(apply_result.elapsed_ms, 2),
        }

    def generate_duel_dataset(
        self,
        *,
        base_inputs: list[dict[str, Any]],
        extra_inputs: list[dict[str, Any]] | None = None,
        max_cases: int = 200,
        mutations_per_case: int = 2,
        max_small_cases: int = 48,
        max_extreme_cases: int = 12,
        seed: int | None = None,
        include_original: bool = True,
        deduplicate: bool = True,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        ws = self._workspace()
        step = _coerce_step(arguments)
        call_id = _coerce_call_id(arguments)

        artifact_path = (ws.run_root / "duel" / "duel_dataset.json").resolve()
        result = self.execution_service.generate_duel_dataset(
            base_inputs=base_inputs,
            max_cases=int(max_cases),
            mutations_per_case=int(mutations_per_case),
            max_small_cases=int(max_small_cases),
            max_extreme_cases=int(max_extreme_cases),
            seed=seed,
            include_original=bool(include_original),
            deduplicate=bool(deduplicate),
            extra_inputs=extra_inputs,
            output_path=artifact_path,
        )

        cases_path = ws.resolve_workspace_file("cases.json")
        self._write_text(cases_path, json.dumps(result.cases, ensure_ascii=False, indent=2))

        obs = {
            "tool_name": "workspace_generate_duel_dataset",
            "call_id": call_id,
            "status": "ok",
            "artifact_path": result.artifact_path,
            "cases_path": str(cases_path),
            "seed": result.seed,
            "source_count": result.source_count,
            "generated_count": result.generated_count,
            "truncated": result.truncated,
            "strategy": result.strategy,
            "categories": dict(result.categories or {}),
        }
        audit.write_observation(workspace=ws, step=step, payload=obs)

        payload = result.to_dict()
        payload["artifact_path"] = str(artifact_path)
        payload["cases_path"] = str(cases_path)
        return payload

    def run_solution_tests(
        self,
        *,
        function_name: str,
        tests: list[TestCase],
        timeout_seconds: float | None,
        arguments: dict[str, Any],
    ) -> RunResult:
        ws = self._workspace()
        step = _coerce_step(arguments)
        call_id = _coerce_call_id(arguments)

        solution_path = ws.resolve_workspace_file("solution.py")
        if not solution_path.exists():
            raise WorkspaceValidationError("solution.py 不存在，请先写入候选解")
        code = self._read_text(solution_path)

        result = self.execution_service.run_solution(
            code=code,
            function_name=function_name,
            tests=tests,
            timeout_seconds=timeout_seconds,
        )
        obs = {
            "tool_name": "workspace_run_solution_tests",
            "call_id": call_id,
            "status": "ok" if result.all_passed else "error",
            "solution_path": str(solution_path),
            "total": result.total,
            "passed_count": result.passed_count,
            "failed_count": result.failed_count,
            "pass_ratio": result.pass_ratio,
            "elapsed_ms": result.elapsed_ms,
            "runtime_error_type": result.runtime_error_type,
            "runtime_error": result.runtime_error,
        }
        audit.write_observation(workspace=ws, step=step, payload=obs)
        return result

    def run_duel(
        self,
        *,
        function_name: str,
        timeout_seconds: float | None,
        top_k: int = 5,
        arguments: dict[str, Any],
    ) -> DuelRunResult:
        ws = self._workspace()
        step = _coerce_step(arguments)
        call_id = _coerce_call_id(arguments)

        solution_path = ws.resolve_workspace_file("solution.py")
        oracle_path = ws.resolve_workspace_file("oracle.py")
        cases_path = ws.resolve_workspace_file("cases.json")

        if not solution_path.exists():
            raise WorkspaceValidationError("solution.py 不存在")
        if not oracle_path.exists():
            raise WorkspaceValidationError("oracle.py 不存在")
        if not cases_path.exists():
            raise WorkspaceValidationError("cases.json 不存在，请先生成对拍数据集")

        candidate_code = self._read_text(solution_path)
        oracle_code = self._read_text(oracle_path)

        raw_cases = json.loads(self._read_text(cases_path))
        if isinstance(raw_cases, dict) and isinstance(raw_cases.get("cases"), list):
            case_inputs = raw_cases.get("cases") or []
        elif isinstance(raw_cases, list):
            case_inputs = raw_cases
        else:
            raise WorkspaceValidationError("cases.json 必须为 list 或包含 cases[] 的对象")

        result = self.execution_service.run_duel(
            candidate_code=candidate_code,
            oracle_code=oracle_code,
            function_name=function_name,
            cases=case_inputs,
            timeout_seconds=timeout_seconds,
            top_k=int(top_k),
        )

        obs = {
            "tool_name": "workspace_run_duel",
            "call_id": call_id,
            "status": "ok" if result.all_passed else "error",
            "solution_path": str(solution_path),
            "oracle_path": str(oracle_path),
            "cases_path": str(cases_path),
            "total": result.total,
            "passed": result.passed,
            "failed": result.failed,
            "pass_ratio": result.pass_ratio,
            "elapsed_ms": result.elapsed_ms,
            "all_passed": result.all_passed,
            "mismatch_total": result.mismatch_total,
            "runtime_error_type": result.runtime_error_type,
            "runtime_error": result.runtime_error,
        }
        audit.write_observation(workspace=ws, step=step, payload=obs)
        return result
