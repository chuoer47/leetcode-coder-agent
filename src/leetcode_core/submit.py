from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from activity_log import EventLogger, NOOP_EVENT_LOGGER
from .model import PreparedSubmission
from .sync import extract_leetcode_slug, fetch_leetcode_cn_question


LEETCODE_CN_BASE = "https://leetcode.cn"

def extract_csrf_from_cookie(cookie: str) -> str:
    if not cookie:
        return ""
    match = re.search(r"(?:^|;\s*)csrftoken=([^;]+)", cookie)
    if not match:
        return ""
    return match.group(1).strip()


def build_confirm_token(slug: str, question_id: str, typed_code: str) -> str:
    payload = "\n".join([slug.strip().lower(), question_id.strip(), typed_code.strip()])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_leetcode_submission_code(
    code: str,
    function_name: str,
    *,
    source_function_names: list[str] | None = None,
) -> str:
    raw = (code or "").strip()
    if not raw:
        raise ValueError("solution.py 为空，无法提交")

    module = ast.parse(raw)
    candidates = _ordered_function_names(function_name, source_function_names)

    if _has_solution_method(module, function_name):
        return raw

    target = _find_top_level_function(module, candidates)
    if target is not None:
        signature = _build_method_signature(target.args)
        call_expr = f"{target.name}({_build_call_arguments(target.args)})"
        wrapper = "\n".join(
            [
                "",
                "",
                "class Solution:",
                f"    def {function_name}({signature}):",
                f"        return {call_expr}",
                "",
            ]
        )
        return raw + wrapper

    method = _find_solution_method(module, candidates)
    if method is not None:
        method_args = _drop_self_argument(method.args)
        signature = _build_method_signature(method_args)
        call_expr = f"super().{method.name}({_build_call_arguments(method_args)})"
        alias = "\n".join(
            [
                "",
                "",
                "_LeetCodeSolutionOriginal = Solution",
                "class Solution(_LeetCodeSolutionOriginal):",
                f"    def {function_name}({signature}):",
                f"        return {call_expr}",
                "",
            ]
        )
        return raw + alias

    joined_candidates = ", ".join(f"`{item}`" for item in candidates)
    raise ValueError(f"未找到可提交入口函数/方法（候选: {joined_candidates}），无法自动封装为 LeetCode Solution 方法")


def prepare_submission_from_output(
    output_dir: Path,
    url_or_slug: str | None = None,
    lang: str = "python3",
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> PreparedSubmission:
    logger = event_logger or NOOP_EVENT_LOGGER
    output_dir = output_dir.resolve()
    summary_path = output_dir / "run_summary.json"
    solution_path = output_dir / "solution.py"

    if not output_dir.exists() or not output_dir.is_dir():
        raise FileNotFoundError(f"输出目录不存在: {output_dir}")
    if not summary_path.exists():
        raise FileNotFoundError(f"缺少 run_summary.json: {summary_path}")
    if not solution_path.exists():
        raise FileNotFoundError(f"缺少 solution.py: {solution_path}")

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    problem = summary.get("problem") if isinstance(summary.get("problem"), dict) else {}

    slug = extract_leetcode_slug(url_or_slug or str(problem.get("slug", "")))
    logger.event(
        "leetcode_core.prepare_submission.start",
        status="start",
        component="leetcode_core",
        slug=slug,
        output_dir=str(output_dir),
    )
    local_function_name = str(problem.get("function_name", "")).strip()
    if not local_function_name:
        raise ValueError("run_summary.json 中缺少 problem.function_name，无法构建提交代码")

    solution_code = solution_path.read_text(encoding="utf-8")

    question = fetch_leetcode_cn_question(
        slug=slug,
        timeout_seconds=timeout_seconds,
        event_logger=logger,
    )
    question_id = str(question.get("questionId") or "").strip()
    title = str(question.get("translatedTitle") or question.get("title") or slug)
    if not question_id:
        raise RuntimeError(f"无法获取 question_id: {slug}")

    canonical_function_name = _extract_submission_function_name(question) or local_function_name
    typed_code = build_leetcode_submission_code(
        solution_code,
        function_name=canonical_function_name,
        source_function_names=[local_function_name],
    )

    preview_lines = typed_code.splitlines()[:120]
    preview = "\n".join(preview_lines)
    if len(typed_code.splitlines()) > 120:
        preview += "\n... (已截断)"

    confirm_token = build_confirm_token(slug=slug, question_id=question_id, typed_code=typed_code)
    prepared = PreparedSubmission(
        schema_version="v1",
        slug=slug,
        title=title,
        question_id=question_id,
        function_name=canonical_function_name,
        lang=lang or "python3",
        output_dir=str(output_dir),
        source_solution_path=str(solution_path),
        source_summary_path=str(summary_path),
        typed_code=typed_code,
        typed_code_preview=preview,
        confirm_token=confirm_token,
        submit_endpoint=f"{LEETCODE_CN_BASE}/problems/{slug}/submit/",
        status_endpoint_template=f"{LEETCODE_CN_BASE}/submissions/detail/{{submission_id}}/check/",
    )
    logger.event(
        "leetcode_core.prepare_submission.end",
        status="ok",
        component="leetcode_core",
        slug=prepared.slug,
        question_id=prepared.question_id,
        lang=prepared.lang,
    )
    return prepared


def submit_leetcode_cn_solution(
    slug: str,
    question_id: str,
    typed_code: str,
    lang: str,
    cookie: str,
    csrf_token: str,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> dict[str, Any]:
    logger = event_logger or NOOP_EVENT_LOGGER
    logger.event(
        "leetcode_core.submit.start",
        status="start",
        component="leetcode_core",
        slug=slug,
        question_id=question_id,
        lang=lang,
    )
    payload = {
        "lang": lang,
        "question_id": question_id,
        "typed_code": typed_code,
    }
    submit_endpoint = f"{LEETCODE_CN_BASE}/problems/{slug}/submit/"
    response = _request_json(
        url=submit_endpoint,
        method="POST",
        payload=payload,
        cookie=cookie,
        csrf_token=csrf_token,
        timeout_seconds=timeout_seconds,
        referer=f"{LEETCODE_CN_BASE}/problems/{slug}/description/",
    )

    submission_id = response.get("submission_id")
    if not submission_id:
        raise RuntimeError(f"提交响应中缺少 submission_id: {response}")

    result = {
        "schema_version": "v1",
        "slug": slug,
        "question_id": question_id,
        "submission_id": str(submission_id),
        "submit_endpoint": submit_endpoint,
        "status_endpoint": f"{LEETCODE_CN_BASE}/submissions/detail/{submission_id}/check/",
        "submissions_url": f"{LEETCODE_CN_BASE}/problems/{slug}/submissions/",
        "raw_response": response,
    }
    logger.event(
        "leetcode_core.submit.end",
        status="ok",
        component="leetcode_core",
        slug=slug,
        question_id=question_id,
        submission_id=str(submission_id),
    )
    return result


def check_leetcode_cn_submission(
    slug: str,
    submission_id: str,
    cookie: str,
    csrf_token: str,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> dict[str, Any]:
    logger = event_logger or NOOP_EVENT_LOGGER
    logger.event(
        "leetcode_core.submission_status.start",
        status="start",
        component="leetcode_core",
        slug=slug,
        submission_id=str(submission_id),
    )
    status_endpoint = f"{LEETCODE_CN_BASE}/submissions/detail/{submission_id}/check/"
    response = _request_json(
        url=status_endpoint,
        method="GET",
        payload=None,
        cookie=cookie,
        csrf_token=csrf_token,
        timeout_seconds=timeout_seconds,
        referer=f"{LEETCODE_CN_BASE}/problems/{slug}/submissions/",
    )

    result = {
        "schema_version": "v1",
        "slug": slug,
        "submission_id": str(submission_id),
        "state": response.get("state"),
        "status_msg": response.get("status_msg"),
        "status_runtime": response.get("status_runtime"),
        "status_memory": response.get("status_memory"),
        "compare_result": response.get("compare_result"),
        "finished": str(response.get("state")) == "SUCCESS" and bool(response.get("status_msg")),
        "raw_response": response,
    }
    logger.event(
        "leetcode_core.submission_status.end",
        status="ok",
        component="leetcode_core",
        slug=slug,
        submission_id=str(submission_id),
        state=result.get("state"),
        finished=result.get("finished"),
    )
    return result


def _find_top_level_function(module: ast.Module, function_names: list[str]) -> ast.FunctionDef | None:
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name in function_names:
            return node
    return None


def _has_solution_method(module: ast.Module, function_name: str) -> bool:
    for node in module.body:
        if not isinstance(node, ast.ClassDef) or node.name != "Solution":
            continue
        for child in node.body:
            if not isinstance(child, ast.FunctionDef):
                continue
            if child.name != function_name:
                continue
            if not child.args.args:
                continue
            if child.args.args[0].arg == "self":
                return True
    return False


def _find_solution_method(module: ast.Module, function_names: list[str]) -> ast.FunctionDef | None:
    for node in module.body:
        if not isinstance(node, ast.ClassDef) or node.name != "Solution":
            continue
        for child in node.body:
            if not isinstance(child, ast.FunctionDef):
                continue
            if child.name not in function_names:
                continue
            if not child.args.args:
                continue
            if child.args.args[0].arg == "self":
                return child
    return None


def _ordered_function_names(primary: str, aliases: list[str] | None) -> list[str]:
    ordered: list[str] = []
    for name in [primary, *(aliases or [])]:
        value = str(name or "").strip()
        if value and value not in ordered:
            ordered.append(value)
    return ordered


def _extract_submission_function_name(question: dict[str, Any]) -> str:
    meta = question.get("metaData")
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except Exception:
            meta = {}
    if isinstance(meta, dict):
        value = str(meta.get("name", "")).strip()
        if value:
            return value

    snippets = question.get("codeSnippets")
    if isinstance(snippets, list):
        for item in snippets:
            if not isinstance(item, dict):
                continue
            if str(item.get("langSlug", "")).strip() != "python3":
                continue
            code = str(item.get("code", ""))
            match = re.search(r"def\s+([A-Za-z_]\w*)\s*\(", code)
            if match:
                return match.group(1)
    return ""


def _build_method_signature(args: ast.arguments) -> str:
    parts = ["self", *_argument_signature_parts(args)]
    return ", ".join(part for part in parts if part)


def _build_call_arguments(args: ast.arguments) -> str:
    parts = _argument_call_parts(args)
    return ", ".join(part for part in parts)


def _argument_signature_parts(args: ast.arguments) -> list[str]:
    parts: list[str] = []
    posonlyargs = list(getattr(args, "posonlyargs", []))
    for item in posonlyargs:
        parts.append(item.arg)
    if posonlyargs:
        parts.append("/")
    for item in args.args:
        parts.append(item.arg)
    if args.vararg is not None:
        parts.append(f"*{args.vararg.arg}")
    elif args.kwonlyargs:
        parts.append("*")
    for item in args.kwonlyargs:
        parts.append(item.arg)
    if args.kwarg is not None:
        parts.append(f"**{args.kwarg.arg}")
    return parts


def _argument_call_parts(args: ast.arguments) -> list[str]:
    parts: list[str] = []
    for item in getattr(args, "posonlyargs", []):
        parts.append(item.arg)
    for item in args.args:
        parts.append(item.arg)
    if args.vararg is not None:
        parts.append(f"*{args.vararg.arg}")
    for item in args.kwonlyargs:
        parts.append(f"{item.arg}={item.arg}")
    if args.kwarg is not None:
        parts.append(f"**{args.kwarg.arg}")
    return parts


def _drop_self_argument(args: ast.arguments) -> ast.arguments:
    return ast.arguments(
        posonlyargs=list(getattr(args, "posonlyargs", [])),
        args=list(args.args[1:]),
        vararg=args.vararg,
        kwonlyargs=list(args.kwonlyargs),
        kw_defaults=list(args.kw_defaults),
        kwarg=args.kwarg,
        defaults=list(args.defaults),
    )


def _request_json(
    url: str,
    method: str,
    payload: dict[str, Any] | None,
    cookie: str,
    csrf_token: str,
    timeout_seconds: float,
    referer: str,
) -> dict[str, Any]:
    data: bytes | None = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "Origin": LEETCODE_CN_BASE,
        "Referer": referer,
        "User-Agent": "leetcode-multi-agent/0.1",
        "X-CSRFToken": csrf_token,
        "x-csrftoken": csrf_token,
        "X-Requested-With": "XMLHttpRequest",
        "Cookie": cookie,
    }
    req = Request(url=url, data=data, headers=headers, method=method)

    try:
        with urlopen(req, timeout=timeout_seconds) as resp:
            text = resp.read().decode("utf-8")
    except HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        raise RuntimeError(f"LeetCode 请求失败: HTTP {exc.code} {body}") from exc

    try:
        value = json.loads(text)
    except Exception as exc:
        raise RuntimeError(f"LeetCode 返回非 JSON 响应: {text[:300]}") from exc

    if isinstance(value, dict) and value.get("errors"):
        raise RuntimeError(f"LeetCode 返回错误: {value.get('errors')}")
    if not isinstance(value, dict):
        raise RuntimeError(f"LeetCode 返回格式异常: {value}")
    return value
