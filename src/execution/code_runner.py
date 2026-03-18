from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path
from typing import Any

from leetcode_multi_agent.model import RunResult, TestCase, TestCaseResult
from .model import ExecutionError, SandboxPolicy
from .sandbox_runner import SandboxConfigError, run_python_file

HARNESS = r'''
import contextlib
import io
import json
import sys
import traceback
import typing


def make_json_safe(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, tuple):
        return [make_json_safe(v) for v in value]
    if isinstance(value, list):
        return [make_json_safe(v) for v in value]
    if isinstance(value, set):
        return sorted([make_json_safe(v) for v in value], key=lambda x: repr(x))
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}
    return repr(value)


def normalize(value):
    if isinstance(value, tuple):
        return [normalize(v) for v in value]
    if isinstance(value, list):
        return [normalize(v) for v in value]
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items()}
    return value


def seed_namespace():
    # LeetCode-like typing aliases: allow annotations such as List[int] without explicit imports.
    namespace = {"__builtins__": __builtins__, "typing": typing}
    for name in (
        "Any",
        "Callable",
        "Dict",
        "FrozenSet",
        "Iterable",
        "Iterator",
        "List",
        "Literal",
        "Mapping",
        "MutableMapping",
        "MutableSequence",
        "MutableSet",
        "Optional",
        "Sequence",
        "Set",
        "Tuple",
        "Union",
    ):
        value = getattr(typing, name, None)
        if value is not None:
            namespace[name] = value
    return namespace


payload_path = sys.argv[1]
with open(payload_path, "r", encoding="utf-8") as _f:
    payload = json.load(_f)
namespace = seed_namespace()

try:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        exec(payload["code"], namespace)
except Exception:
    print(json.dumps({
        "error": "compile_error",
        "detail": traceback.format_exc(),
    }))
    raise SystemExit(0)

fn = namespace.get(payload["function_name"])
if fn is None:
    print(json.dumps({
        "error": "missing_function",
        "detail": f"Function {payload['function_name']} not found in submitted code.",
    }))
    raise SystemExit(0)

all_results = []
for idx, case in enumerate(payload["tests"]):
    test_input = case["input"]
    expected = case["expected"]
    unordered = bool(case.get("unordered", False))

    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            actual = fn(**test_input)

        actual_n = normalize(actual)
        expected_n = normalize(expected)
        if unordered and isinstance(actual_n, list) and isinstance(expected_n, list):
            passed = sorted(actual_n, key=lambda x: repr(x)) == sorted(expected_n, key=lambda x: repr(x))
        else:
            passed = actual_n == expected_n

        all_results.append({
            "index": idx,
            "passed": passed,
            "input": make_json_safe(test_input),
            "expected": make_json_safe(expected),
            "actual": make_json_safe(actual),
            "error": "",
        })
    except Exception:
        all_results.append({
            "index": idx,
            "passed": False,
            "input": make_json_safe(test_input),
            "expected": make_json_safe(expected),
            "actual": None,
            "error": traceback.format_exc(),
        })

print(json.dumps({"results": all_results}))
'''


def _failure_for_all(tests: list[TestCase], error: ExecutionError, elapsed_ms: float = 0.0) -> RunResult:
    results = [
        TestCaseResult(
            index=i,
            passed=False,
            input=test_case.input,
            expected=test_case.expected,
            actual=None,
            error=error.message,
        )
        for i, test_case in enumerate(tests)
    ]
    return RunResult(
        results=results,
        runtime_error=error.message,
        runtime_error_type=error.error_type,
        elapsed_ms=elapsed_ms,
    )


def run_python_solution(
    code: str,
    function_name: str,
    tests: list[TestCase],
    timeout_seconds: float = 8.0,
    policy: SandboxPolicy | None = None,
    settings: Any | None = None,
) -> RunResult:
    start = time.perf_counter()
    payload: dict[str, Any] = {
        "code": code,
        "function_name": function_name,
        "tests": [test_case.to_dict() for test_case in tests],
    }

    with tempfile.TemporaryDirectory(prefix="lma-code-runner-") as temp_dir:
        tmp_root = Path(temp_dir)
        harness_path = tmp_root / "harness.py"
        payload_path = tmp_root / "payload.json"
        harness_path.write_text(HARNESS, encoding="utf-8")
        payload_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

        try:
            exec_result = run_python_file(
                script_path=harness_path,
                args=[str(payload_path)],
                timeout_seconds=timeout_seconds,
                policy=policy,
                settings=settings,
                cwd=tmp_root,
            )
        except SandboxConfigError as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return _failure_for_all(
                tests,
                ExecutionError("sandbox_config", f"Sandbox config error: {exc}"),
                elapsed_ms=elapsed_ms,
            )

    if exec_result.timed_out:
        return _failure_for_all(
            tests,
            ExecutionError("timeout", f"Timeout after {timeout_seconds} seconds"),
            elapsed_ms=exec_result.elapsed_ms,
        )

    output = exec_result.stdout.strip()
    if not output:
        stderr = exec_result.stderr.strip() or "Runner produced no output"
        return _failure_for_all(
            tests,
            ExecutionError("runtime", f"Runner error: {stderr}"),
            elapsed_ms=exec_result.elapsed_ms,
        )

    try:
        parsed = json.loads(output)
    except json.JSONDecodeError:
        return _failure_for_all(
            tests,
            ExecutionError("runtime", f"Invalid runner JSON output: {output}"),
            elapsed_ms=exec_result.elapsed_ms,
        )

    if "error" in parsed:
        detail = str(parsed.get("detail", parsed["error"]))
        return _failure_for_all(
            tests,
            ExecutionError("runtime", detail),
            elapsed_ms=exec_result.elapsed_ms,
        )

    raw_results = parsed.get("results", [])
    results: list[TestCaseResult] = []
    for item in raw_results:
        results.append(
            TestCaseResult(
                index=int(item.get("index", len(results))),
                passed=bool(item.get("passed", False)),
                input=item.get("input", {}),
                expected=item.get("expected"),
                actual=item.get("actual"),
                error=str(item.get("error", "")),
            )
        )

    return RunResult(results=results, elapsed_ms=exec_result.elapsed_ms)
