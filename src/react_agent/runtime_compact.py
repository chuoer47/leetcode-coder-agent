"""工具输出压缩与摘要。"""
from __future__ import annotations

import json
from typing import Any, Callable


def _safe_int(value: Any) -> int:
    try:
        return int(value or 0)
    except Exception:
        return 0


def _truncate_text(value: Any, max_chars: int = 300) -> str:
    return str(value or "")[:max_chars]


def preview(value: Any, max_chars: int) -> str:
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        text = repr(value)
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "...(truncated)"


def compact_run_result(run_payload: dict[str, Any], failed_top_k: int = 2) -> dict[str, Any]:
    results = run_payload.get("results", [])
    failed = []
    if isinstance(results, list):
        failed = [item for item in results if isinstance(item, dict) and not bool(item.get("passed", False))]
    return {
        "total": int(run_payload.get("total", len(results) if isinstance(results, list) else 0)),
        "passed_count": int(run_payload.get("passed_count", 0)),
        "failed_count": int(run_payload.get("failed_count", len(failed))),
        "pass_ratio": float(run_payload.get("pass_ratio", 0.0)),
        "elapsed_ms": float(run_payload.get("elapsed_ms", 0.0)),
        "runtime_error_type": str(run_payload.get("runtime_error_type", "")),
        "runtime_error": str(run_payload.get("runtime_error", "")),
        "failed_samples": failed[: max(1, failed_top_k)],
    }


def compact_duel_result(duel_payload: dict[str, Any]) -> dict[str, Any]:
    mismatches = duel_payload.get("mismatches", [])
    if not isinstance(mismatches, list):
        mismatches = []
    return {
        "total": int(duel_payload.get("total", 0)),
        "passed": int(duel_payload.get("passed", 0)),
        "failed": int(duel_payload.get("failed", 0)),
        "pass_ratio": float(duel_payload.get("pass_ratio", 0.0)),
        "elapsed_ms": float(duel_payload.get("elapsed_ms", 0.0)),
        "all_passed": bool(duel_payload.get("all_passed", False)),
        "mismatch_total": int(duel_payload.get("mismatch_total", len(mismatches))),
        "mismatches": mismatches[:2],
        "runtime_error_type": str(duel_payload.get("runtime_error_type", "")),
        "runtime_error": str(duel_payload.get("runtime_error", "")),
    }


def _compact_submission_diagnostics(diagnostics: dict[str, Any]) -> dict[str, Any]:
    total_correct = _safe_int(diagnostics.get("total_correct", 0))
    total_testcases = _safe_int(diagnostics.get("total_testcases", 0))
    correct_ratio = round(total_correct / total_testcases, 4) if total_testcases > 0 else 0.0
    return {
        "total_correct": total_correct,
        "total_testcases": total_testcases,
        "correct_ratio": correct_ratio,
        "last_testcase": _truncate_text(diagnostics.get("last_testcase", "")),
        "expected_output": _truncate_text(diagnostics.get("expected_output", "")),
        "code_output": _truncate_text(diagnostics.get("code_output", "")),
    }


def _build_submission_hint(status_msg: str, diagnostics: dict[str, Any]) -> str:
    normalized = str(status_msg or "").strip().lower()
    total_correct = _safe_int(diagnostics.get("total_correct", 0))
    total_testcases = _safe_int(diagnostics.get("total_testcases", 0))
    progress = ""
    if total_testcases > 0:
        progress = f"已通过 {total_correct}/{total_testcases} 个在线用例。"

    if normalized in {"accepted", "accepted!", "通过"}:
        return "在线已通过，可准备结束。"
    if "time limit" in normalized or normalized == "tle":
        return f"{progress}在线超时，优先切换算法或复杂度级别，不要只做常数优化。".strip()
    if "wrong answer" in normalized or normalized == "wa":
        return f"{progress}在线答案错误，优先检查边界、特判和状态定义。".strip()
    if "memory limit" in normalized or normalized == "mle":
        return f"{progress}在线内存超限，优先压缩状态或避免构造大对象。".strip()
    if "runtime error" in normalized or normalized == "re":
        return f"{progress}在线运行错误，优先检查异常分支、下标与空输入。".strip()
    if not normalized and not progress:
        return ""
    return f"{progress}在线状态：{status_msg}".strip()


def compact_online_submission(output: dict[str, Any]) -> dict[str, Any]:
    diagnostics = output.get("diagnostics")
    if not isinstance(diagnostics, dict):
        diagnostics = {}
    compact_diagnostics = _compact_submission_diagnostics(diagnostics)
    status_msg = str(output.get("status_msg", "") or "")
    return {
        "slug": str(output.get("slug", "") or ""),
        "submission_id": str(output.get("submission_id", "") or ""),
        "finished": bool(output.get("finished", False)),
        "accepted": bool(output.get("accepted", False)),
        "state": str(output.get("state", "") or ""),
        "status_msg": status_msg,
        "status_runtime": str(output.get("status_runtime", "") or ""),
        "status_memory": str(output.get("status_memory", "") or ""),
        "poll_count": _safe_int(output.get("poll_count", 0)),
        "poll_error_type": str(output.get("poll_error_type", "") or ""),
        "poll_error_message": _truncate_text(output.get("poll_error_message", "")),
        "diagnostics": compact_diagnostics,
        "hint": _build_submission_hint(status_msg, compact_diagnostics),
        "artifact_path": str(output.get("artifact_path", "") or ""),
    }


def summarize_tool_output(
    *,
    tool_name: str,
    output: Any,
    observation_preview_chars: int,
    canonicalize: Callable[[str], str],
) -> str:
    base_name = canonicalize(tool_name)
    max_chars = int(observation_preview_chars)

    if base_name == "workspace_run_solution_tests" and isinstance(output, dict):
        return preview(compact_run_result(output), max_chars=max_chars)

    if base_name == "workspace_leetcode_run" and isinstance(output, dict):
        summary = compact_run_result(output)
        summary["mode"] = str(output.get("mode", "") or "leetcode_local_run")
        summary["slug"] = str(output.get("slug", ""))
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_leetcode_submit" and isinstance(output, dict):
        summary = compact_online_submission(output)
        return preview(summary, max_chars=max_chars)

    if base_name in {"workspace_write_solution", "workspace_write_oracle", "workspace_write_gen_cases"} and isinstance(output, dict):
        summary = {
            "filename": output.get("filename"),
            "bytes_written": output.get("bytes_written"),
        }
        return preview(summary, max_chars=max_chars)

    if base_name in {"workspace_read_solution", "workspace_read_oracle", "workspace_read_gen_cases"} and isinstance(output, dict):
        summary = {
            "filename": output.get("filename"),
            "line_start": output.get("line_start"),
            "line_end": output.get("line_end"),
            "total_lines": output.get("total_lines"),
            "truncated": output.get("truncated"),
            "content_preview": str(output.get("content", ""))[:800],
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_apply_unified_diff" and isinstance(output, dict):
        summary = {
            "applied": output.get("applied"),
            "changed_files": output.get("changed_files", []),
            "stats": output.get("stats", {}),
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_generate_duel_dataset" and isinstance(output, dict):
        summary = {
            "generated_count": output.get("generated_count"),
            "source_count": output.get("source_count"),
            "seed": output.get("seed"),
            "truncated": output.get("truncated"),
            "strategy": output.get("strategy"),
            "categories": output.get("categories", {}),
            "artifact_path": output.get("artifact_path", ""),
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_run_duel" and isinstance(output, dict):
        summary = {
            "total": output.get("total"),
            "passed": output.get("passed"),
            "failed": output.get("failed"),
            "pass_ratio": output.get("pass_ratio"),
            "mismatch_total": output.get("mismatch_total"),
            "runtime_error_type": output.get("runtime_error_type"),
            "runtime_error": output.get("runtime_error"),
            "mismatches": output.get("mismatches", [])[:2],
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "template_retrieve" and isinstance(output, dict):
        summary = {
            "message": str(output.get("message", "")).strip(),
            "template_count": len(output.get("templates", [])) if isinstance(output.get("templates"), list) else 0,
            "templates_preview": [
                str(item)[:200]
                for item in (output.get("templates", [])[:2] if isinstance(output.get("templates"), list) else [])
            ],
        }
        return preview(summary, max_chars=max_chars)

    return preview(output, max_chars=max_chars)
