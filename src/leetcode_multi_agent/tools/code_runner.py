from __future__ import annotations

import json
import subprocess
import sys
import time
from typing import Any

from ..models import RunResult, TestCase, TestCaseResult

HARNESS = r'''
import contextlib
import io
import json
import traceback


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


payload = json.loads(input())
namespace = {}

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


def _failure_for_all(tests: list[TestCase], error: str) -> RunResult:
    results = [
        TestCaseResult(
            index=i,
            passed=False,
            input=test_case.input,
            expected=test_case.expected,
            actual=None,
            error=error,
        )
        for i, test_case in enumerate(tests)
    ]
    return RunResult(results=results, runtime_error=error, elapsed_ms=0.0)


def run_python_solution(
    code: str,
    function_name: str,
    tests: list[TestCase],
    timeout_seconds: float = 8.0,
) -> RunResult:
    start = time.perf_counter()
    payload: dict[str, Any] = {
        "code": code,
        "function_name": function_name,
        "tests": [test_case.to_dict() for test_case in tests],
    }

    try:
        proc = subprocess.run(
            [sys.executable, "-c", HARNESS],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        failed = _failure_for_all(tests, f"Timeout after {timeout_seconds} seconds")
        failed.elapsed_ms = (time.perf_counter() - start) * 1000
        return failed

    output = proc.stdout.strip()
    if not output:
        stderr = proc.stderr.strip() or "Runner produced no output"
        failed = _failure_for_all(tests, f"Runner error: {stderr}")
        failed.elapsed_ms = (time.perf_counter() - start) * 1000
        return failed

    try:
        parsed = json.loads(output)
    except json.JSONDecodeError:
        failed = _failure_for_all(tests, f"Invalid runner JSON output: {output}")
        failed.elapsed_ms = (time.perf_counter() - start) * 1000
        return failed

    if "error" in parsed:
        detail = str(parsed.get("detail", parsed["error"]))
        failed = _failure_for_all(tests, detail)
        failed.elapsed_ms = (time.perf_counter() - start) * 1000
        return failed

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

    elapsed_ms = (time.perf_counter() - start) * 1000
    return RunResult(results=results, elapsed_ms=elapsed_ms)
