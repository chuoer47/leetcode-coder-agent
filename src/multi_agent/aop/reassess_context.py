from __future__ import annotations

import json
import os
import re
from typing import Any

from ..model.reassess_failed_case_summary import ReassessFailedCaseSummary
from ..model.reassess_run_summary import ReassessRunSummary


def _read_int_env(name: str, default: int, lower: int, upper: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(lower, min(upper, value))


def _preview_json(value: Any, preview_chars: int) -> str:
    try:
        dumped = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        dumped = repr(value)
    byte_size = len(dumped.encode("utf-8"))
    preview = dumped[:preview_chars]
    if len(dumped) > preview_chars:
        preview += "...(truncated)"
    return f"bytes={byte_size}; preview={preview}"


def _parse_error(error_text: str, expected: Any, actual: Any, preview_chars: int) -> tuple[str, str]:
    text = str(error_text or "").strip()
    if text:
        match = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_\.]*)\s*:\s*(.+)$", text, re.S)
        if match:
            error_type = match.group(1).strip()
            message = match.group(2).strip()
            if len(message) > preview_chars:
                message = message[:preview_chars] + "...(truncated)"
            return error_type, message
        if len(text) > preview_chars:
            text = text[:preview_chars] + "...(truncated)"
        return "RuntimeError", text

    message = f"expected={_preview_json(expected, preview_chars)}; actual={_preview_json(actual, preview_chars)}"
    if len(message) > preview_chars * 2:
        message = message[: preview_chars * 2] + "...(truncated)"
    return "WrongAnswer", message


def _build_failed_case_summary(case: dict[str, Any], preview_chars: int) -> ReassessFailedCaseSummary:
    expected = case.get("expected")
    actual = case.get("actual")
    error_type, message = _parse_error(case.get("error", ""), expected, actual, preview_chars=preview_chars)
    return ReassessFailedCaseSummary(
        index=int(case.get("index", -1)),
        error_type=error_type,
        message=message,
        input_summary=_preview_json(case.get("input"), preview_chars=preview_chars),
        expected_summary=_preview_json(expected, preview_chars=preview_chars),
        actual_summary=_preview_json(actual, preview_chars=preview_chars),
    )


def compact_reviewer_reassess_payload(payload: dict[str, Any], _context: dict[str, Any]) -> dict[str, Any]:
    """将 reassess 阶段 ext_run 从全量明细压缩为统计 + 失败样例摘要。"""
    ext_run = payload.get("ext_run")
    if not isinstance(ext_run, dict):
        return payload

    top_k = _read_int_env("MA_REASSESS_FAILED_TOP_K", default=5, lower=1, upper=20)
    preview_chars = _read_int_env("MA_REASSESS_VALUE_PREVIEW_CHARS", default=220, lower=64, upper=4000)

    results = ext_run.get("results", [])
    if not isinstance(results, list):
        results = []
    failed_cases = [item for item in results if isinstance(item, dict) and not bool(item.get("passed", False))]
    failed_samples = [
        _build_failed_case_summary(item, preview_chars=preview_chars)
        for item in failed_cases[:top_k]
    ]

    summary = ReassessRunSummary(
        total=int(ext_run.get("total", len(results))),
        passed_count=int(ext_run.get("passed_count", sum(1 for item in results if bool(item.get("passed", False))))),
        failed_count=int(ext_run.get("failed_count", len(failed_cases))),
        pass_ratio=float(ext_run.get("pass_ratio", 0.0)),
        elapsed_ms=float(ext_run.get("elapsed_ms", 0.0)),
        runtime_error_type=str(ext_run.get("runtime_error_type", "") or ""),
        runtime_error=str(ext_run.get("runtime_error", "") or ""),
        failed_samples_total=len(failed_cases),
        failed_samples_included=len(failed_samples),
        failed_samples=failed_samples,
    )

    compact = dict(payload)
    compact["ext_run"] = summary.to_dict()
    return compact
