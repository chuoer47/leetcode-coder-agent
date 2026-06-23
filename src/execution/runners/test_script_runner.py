from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..model import ExecutionError, SandboxPolicy, TestScriptExecutionResult
from ..sandbox.runner import SandboxConfigError, run_python_file


_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", re.S)


def _extract_json_payload(stdout: str) -> Any:
    text = str(stdout or "").strip()
    if not text:
        raise ValueError("empty stdout")

    try:
        return json.loads(text)
    except Exception:
        pass

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        try:
            return json.loads(lines[-1])
        except Exception:
            pass

    blocks = _JSON_BLOCK_RE.findall(text)
    for raw in reversed(blocks):
        try:
            return json.loads(raw)
        except Exception:
            continue

    raise ValueError("stdout 不包含可解析的 JSON 载荷")


def execute_test_generator_script(
    script_path: Path,
    timeout_seconds: float = 10.0,
    policy: SandboxPolicy | None = None,
    settings: Any | None = None,
) -> TestScriptExecutionResult:
    """执行测试生成脚本并解析输出。

    约定：脚本输出 JSON，可以是：
    1. list[dict]，每个元素是测试样例
    2. {"tests": list[dict]}
    """
    try:
        result = run_python_file(
            script_path=script_path,
            args=[],
            timeout_seconds=timeout_seconds,
            policy=policy,
            settings=settings,
            cwd=script_path.parent,
        )
    except SandboxConfigError as exc:
        return TestScriptExecutionResult(
            tests=[],
            error=ExecutionError("sandbox_config", f"沙盒配置错误: {exc}"),
        )

    if result.timed_out:
        return TestScriptExecutionResult(
            tests=[],
            error=ExecutionError("timeout", f"测试生成脚本超时（>{timeout_seconds}s）"),
        )

    if result.returncode != 0:
        stderr = result.stderr.strip() or "unknown error"
        return TestScriptExecutionResult(
            tests=[],
            error=ExecutionError("runtime", f"测试生成脚本失败: {stderr}"),
        )

    stdout = (result.stdout or "").strip()
    if not stdout:
        return TestScriptExecutionResult(
            tests=[],
            error=ExecutionError("runtime", "测试生成脚本未输出数据"),
        )

    try:
        parsed = _extract_json_payload(stdout)
    except Exception:
        stderr_preview = (result.stderr or "").strip()[:200]
        stdout_preview = stdout[:200]
        detail = f"测试生成脚本输出非 JSON: stdout={stdout_preview}"
        if stderr_preview:
            detail += f" stderr={stderr_preview}"
        return TestScriptExecutionResult(
            tests=[],
            error=ExecutionError("runtime", detail),
        )

    if isinstance(parsed, dict):
        tests = parsed.get("tests", [])
    elif isinstance(parsed, list):
        tests = parsed
    else:
        tests = []

    if not isinstance(tests, list):
        return TestScriptExecutionResult(
            tests=[],
            error=ExecutionError("runtime", "测试生成脚本 JSON 结构不符合约定"),
        )

    cleaned: list[dict] = []
    for item in tests:
        if not isinstance(item, dict):
            continue
        if "input" not in item or "expected" not in item:
            continue
        payload = {
            "input": item["input"],
            "expected": item["expected"],
            "unordered": bool(item.get("unordered", False)),
        }
        cleaned.append(payload)

    return TestScriptExecutionResult(tests=cleaned, error=None)


def run_test_generator_script(
    script_path: Path,
    timeout_seconds: float = 10.0,
    policy: SandboxPolicy | None = None,
    settings: Any | None = None,
) -> tuple[list[dict], str]:
    """兼容旧接口：返回 (tests, error_message)。"""
    result = execute_test_generator_script(
        script_path=script_path,
        timeout_seconds=timeout_seconds,
        policy=policy,
        settings=settings,
    )
    if result.error is None:
        return result.tests, ""
    return [], result.error.message


def write_tests_jsonl(tests: list[dict], dataset_path: Path) -> None:
    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    with dataset_path.open("w", encoding="utf-8") as f:
        for item in tests:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
