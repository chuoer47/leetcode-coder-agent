from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from .model import DuelMismatch, DuelRunResult, ExecutionError, SandboxPolicy
from .sandbox_runner import SandboxConfigError, run_python_file

DUEL_HARNESS = r'''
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


def compile_function(code, function_name, label):
    namespace = seed_namespace()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            exec(code, namespace)
    except Exception:
        return None, {
            "error": f"{label}_compile_error",
            "detail": traceback.format_exc(),
        }

    fn = namespace.get(function_name)
    if fn is None:
        return None, {
            "error": f"{label}_missing_function",
            "detail": f"Function {function_name} not found in {label} code.",
        }
    return fn, None


def run_once(fn, kwargs):
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result = fn(**kwargs)
        return {
            "ok": True,
            "output": make_json_safe(result),
            "error_type": "",
            "error_message": "",
        }
    except Exception as exc:
        return {
            "ok": False,
            "output": None,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
        }


payload_path = sys.argv[1]
with open(payload_path, "r", encoding="utf-8") as f:
    payload = json.load(f)

candidate_fn, candidate_err = compile_function(
    payload["candidate_code"],
    payload["candidate_function_name"],
    "candidate",
)
if candidate_err is not None:
    print(json.dumps(candidate_err))
    raise SystemExit(0)

oracle_fn, oracle_err = compile_function(
    payload["oracle_code"],
    payload["oracle_function_name"],
    "oracle",
)
if oracle_err is not None:
    print(json.dumps(oracle_err))
    raise SystemExit(0)

top_k = int(payload.get("top_k", 5) or 5)
cases = payload.get("cases", [])

total = len(cases)
passed = 0
mismatch_total = 0
mismatches = []

for idx, case in enumerate(cases):
    kwargs = case.get("input", case)
    if not isinstance(kwargs, dict):
        mismatch_total += 1
        if len(mismatches) < top_k:
            mismatches.append({
                "index": idx,
                "input": make_json_safe(case if isinstance(case, dict) else {"raw": case}),
                "error_type": "invalid_input",
                "message": "duel case input must be dict",
                "candidate_output": None,
                "oracle_output": None,
                "candidate_error": "",
                "oracle_error": "",
            })
        continue

    candidate = run_once(candidate_fn, kwargs)
    oracle = run_once(oracle_fn, kwargs)

    is_pass = False
    error_type = ""
    message = ""

    if candidate["ok"] and oracle["ok"]:
        if normalize(candidate["output"]) == normalize(oracle["output"]):
            is_pass = True
        else:
            error_type = "output_mismatch"
            message = "candidate output is different from oracle output"
    elif (not candidate["ok"]) and (not oracle["ok"]):
        if candidate["error_type"] == oracle["error_type"]:
            is_pass = True
        else:
            error_type = "exception_mismatch"
            message = (
                f"candidate raised {candidate['error_type']} "
                f"but oracle raised {oracle['error_type']}"
            )
    elif not candidate["ok"]:
        error_type = "candidate_runtime_error"
        message = f"{candidate['error_type']}: {candidate['error_message']}".strip()
    else:
        error_type = "oracle_runtime_error"
        message = f"{oracle['error_type']}: {oracle['error_message']}".strip()

    if is_pass:
        passed += 1
        continue

    mismatch_total += 1
    if len(mismatches) < top_k:
        mismatches.append({
            "index": idx,
            "input": make_json_safe(kwargs),
            "error_type": error_type,
            "message": message,
            "candidate_output": candidate["output"],
            "oracle_output": oracle["output"],
            "candidate_error": (
                f"{candidate['error_type']}: {candidate['error_message']}".strip()
                if not candidate["ok"] else ""
            ),
            "oracle_error": (
                f"{oracle['error_type']}: {oracle['error_message']}".strip()
                if not oracle["ok"] else ""
            ),
        })

failed = total - passed
pass_ratio = (passed / total) if total > 0 else 0.0

print(json.dumps({
    "total": total,
    "passed": passed,
    "failed": failed,
    "pass_ratio": pass_ratio,
    "all_passed": mismatch_total == 0,
    "mismatch_total": mismatch_total,
    "mismatches": mismatches,
}))
'''


def _runtime_failure(
    *,
    cases: list[dict[str, Any]],
    error: ExecutionError,
    elapsed_ms: float,
) -> DuelRunResult:
    total = len(cases)
    return DuelRunResult(
        total=total,
        passed=0,
        failed=total,
        pass_ratio=0.0,
        elapsed_ms=elapsed_ms,
        all_passed=False,
        mismatch_total=total,
        mismatches=[],
        runtime_error=error.message,
        runtime_error_type=error.error_type,
    )


def _normalize_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for item in cases:
        if not isinstance(item, dict):
            continue
        if "input" in item and isinstance(item["input"], dict):
            normalized.append({"input": dict(item["input"])})
        else:
            normalized.append({"input": dict(item)})
    return normalized


def run_duel(
    *,
    candidate_code: str,
    oracle_code: str,
    function_name: str,
    cases: list[dict[str, Any]],
    oracle_function_name: str | None = None,
    timeout_seconds: float = 8.0,
    top_k: int = 5,
    policy: SandboxPolicy | None = None,
    settings: Any | None = None,
) -> DuelRunResult:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds 必须 > 0")
    if top_k <= 0:
        raise ValueError("top_k 必须 > 0")
    if not function_name.strip():
        raise ValueError("function_name 不能为空")
    if not candidate_code.strip():
        raise ValueError("candidate_code 不能为空")
    if not oracle_code.strip():
        raise ValueError("oracle_code 不能为空")

    clean_cases = _normalize_cases(cases)
    if not clean_cases:
        raise ValueError("cases 不能为空")

    payload = {
        "candidate_code": candidate_code,
        "candidate_function_name": function_name.strip(),
        "oracle_code": oracle_code,
        "oracle_function_name": (oracle_function_name or function_name).strip(),
        "cases": clean_cases,
        "top_k": int(top_k),
    }

    with tempfile.TemporaryDirectory(prefix="lma-duel-runner-") as temp_dir:
        tmp_root = Path(temp_dir)
        harness_path = tmp_root / "duel_harness.py"
        payload_path = tmp_root / "duel_payload.json"
        harness_path.write_text(DUEL_HARNESS, encoding="utf-8")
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
            return _runtime_failure(
                cases=clean_cases,
                error=ExecutionError("sandbox_config", f"Sandbox config error: {exc}"),
                elapsed_ms=0.0,
            )

    if exec_result.timed_out:
        return _runtime_failure(
            cases=clean_cases,
            error=ExecutionError("timeout", f"Timeout after {timeout_seconds} seconds"),
            elapsed_ms=exec_result.elapsed_ms,
        )

    output = exec_result.stdout.strip()
    if not output:
        stderr = exec_result.stderr.strip() or "Runner produced no output"
        return _runtime_failure(
            cases=clean_cases,
            error=ExecutionError("runtime", f"Runner error: {stderr}"),
            elapsed_ms=exec_result.elapsed_ms,
        )

    try:
        parsed = json.loads(output)
    except json.JSONDecodeError:
        return _runtime_failure(
            cases=clean_cases,
            error=ExecutionError("runtime", f"Invalid runner JSON output: {output}"),
            elapsed_ms=exec_result.elapsed_ms,
        )

    if "error" in parsed:
        detail = str(parsed.get("detail", parsed["error"]))
        return _runtime_failure(
            cases=clean_cases,
            error=ExecutionError("runtime", detail),
            elapsed_ms=exec_result.elapsed_ms,
        )

    raw_mismatches = parsed.get("mismatches", [])
    mismatches: list[DuelMismatch] = []
    if isinstance(raw_mismatches, list):
        for item in raw_mismatches:
            if not isinstance(item, dict):
                continue
            mismatch_input = item.get("input", {})
            if not isinstance(mismatch_input, dict):
                mismatch_input = {"raw": mismatch_input}
            mismatches.append(
                DuelMismatch(
                    index=int(item.get("index", len(mismatches))),
                    input=mismatch_input,
                    error_type=str(item.get("error_type", "")),
                    message=str(item.get("message", "")),
                    candidate_output=item.get("candidate_output"),
                    oracle_output=item.get("oracle_output"),
                    candidate_error=str(item.get("candidate_error", "")),
                    oracle_error=str(item.get("oracle_error", "")),
                )
            )

    total = int(parsed.get("total", len(clean_cases)))
    passed = int(parsed.get("passed", max(0, total - len(mismatches))))
    failed = int(parsed.get("failed", max(0, total - passed)))
    mismatch_total = int(parsed.get("mismatch_total", failed))
    pass_ratio = float(parsed.get("pass_ratio", (passed / total) if total > 0 else 0.0))

    return DuelRunResult(
        total=total,
        passed=passed,
        failed=failed,
        pass_ratio=pass_ratio,
        elapsed_ms=exec_result.elapsed_ms,
        all_passed=bool(parsed.get("all_passed", mismatch_total == 0)),
        mismatch_total=mismatch_total,
        mismatches=mismatches,
        runtime_error="",
        runtime_error_type="",
    )
