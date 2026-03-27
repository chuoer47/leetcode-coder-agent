from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from activity_log import create_component_event_logger, setup_application_logger
from execution import (
    AgentRuntimeSettings,
    SandboxExecutionService,
    ShellToolService,
    search_serpapi,
    sandbox_policy_from_settings,
)
from execution.workspace_tools import WorkspaceToolService
from execution.workspace_tools.layout import RunWorkspace
from leetcode_core.submit import (
    build_confirm_token,
    build_leetcode_submission_code,
    check_leetcode_cn_submission,
    extract_csrf_from_cookie,
    prepare_submission_from_output,
    submit_leetcode_cn_solution,
)
from leetcode_core.sync import extract_leetcode_slug, fetch_leetcode_cn_question, fetch_normalize_and_cache
from leetcode_multi_agent.config import load_settings
from leetcode_multi_agent.model import Problem, TestCase
from leetcode_multi_agent.storage import SQLiteStorage

from .model import ToolRuntimeContext
from .template_scout import TemplateScoutRunner


def _resolve_settings(context: ToolRuntimeContext):
    if context.settings is not None:
        return context.settings
    return load_settings()


def _resolve_storage(arguments: dict[str, Any], context: ToolRuntimeContext) -> SQLiteStorage:
    settings = _resolve_settings(context)
    db_override = arguments.get("db_path")
    db_path = Path(str(db_override)).expanduser() if db_override else Path(settings.db_path)
    return SQLiteStorage(db_path)


def _resolve_execution_service(arguments: dict[str, Any], context: ToolRuntimeContext) -> SandboxExecutionService:
    settings = _resolve_settings(context)
    sandbox_name = str(arguments.get("__sandbox__", "")).strip().lower()
    if sandbox_name in {"process", "nsjail"} and getattr(settings, "sandbox_backend", "auto") != sandbox_name:
        settings = replace(settings, sandbox_backend=sandbox_name)
    policy = sandbox_policy_from_settings(settings)
    service = SandboxExecutionService(
        sandbox_policy=policy,
        agent_settings=AgentRuntimeSettings.from_settings(settings),
    )
    event_logger = context.metadata.get("execution_event_logger")
    if event_logger is not None and hasattr(service, "set_event_logger"):
        service.set_event_logger(event_logger)
    return service


def _resolve_shell_tool_service(arguments: dict[str, Any], context: ToolRuntimeContext) -> ShellToolService:
    settings = _resolve_settings(context)
    sandbox_name = str(arguments.get("__sandbox__", "")).strip().lower()
    if sandbox_name in {"process", "nsjail"} and getattr(settings, "sandbox_backend", "auto") != sandbox_name:
        settings = replace(settings, sandbox_backend=sandbox_name)
    policy = sandbox_policy_from_settings(settings)
    workspace_raw = str(arguments.get("workspace_root", "")).strip()
    workspace_root = Path(workspace_raw).expanduser() if workspace_raw else Path.cwd()
    timeout_seconds = float(arguments.get("timeout_seconds", 5.0))
    if timeout_seconds <= 0:
        timeout_seconds = 5.0
    return ShellToolService(
        sandbox_policy=policy,
        workspace_root=workspace_root,
        default_timeout_seconds=timeout_seconds,
    )


def _resolve_workspace_tool_service(
    arguments: dict[str, Any],
    context: ToolRuntimeContext,
) -> WorkspaceToolService:
    run_root_raw = context.metadata.get("run_root")
    if run_root_raw is None:
        run_root_raw = context.metadata.get("output_dir")
    if not str(run_root_raw or "").strip():
        raise ValueError("workspace 工具缺少 run_root 上下文（context.metadata.run_root）")

    run_root = Path(str(run_root_raw)).expanduser().resolve()
    _ = RunWorkspace.from_run_root(run_root)

    execution_service = _resolve_execution_service(arguments, context)
    return WorkspaceToolService(run_root=run_root, execution_service=execution_service)


def _resolve_problem_function_name(arguments: dict[str, Any], context: ToolRuntimeContext) -> str:
    function_name = str(arguments.get("function_name", "")).strip()
    if function_name:
        return function_name
    function_name = str(context.metadata.get("problem_function_name", "")).strip()
    if function_name:
        return function_name
    raise ValueError("缺少 function_name（可由 context.metadata.problem_function_name 注入）")


def _resolve_problem_tests(arguments: dict[str, Any], context: ToolRuntimeContext) -> list[TestCase]:
    tests_raw = arguments.get("tests")
    if tests_raw is None:
        tests_raw = context.metadata.get("problem_tests")
    if not isinstance(tests_raw, list):
        raise ValueError("缺少 tests（可由 context.metadata.problem_tests 注入）")

    tests: list[TestCase] = []
    for item in tests_raw:
        if isinstance(item, TestCase):
            tests.append(item)
        elif isinstance(item, dict):
            tests.append(TestCase.from_dict(item))
        else:
            raise ValueError("tests 列表元素必须为 dict 或 TestCase")
    if not tests:
        raise ValueError("tests 不能为空")
    return tests


def _resolve_base_inputs(arguments: dict[str, Any], context: ToolRuntimeContext) -> list[dict[str, Any]]:
    raw_source = arguments.get("base_inputs")
    if raw_source is None:
        raw_source = arguments.get("base_tests")
    if raw_source is None:
        raw_source = arguments.get("cases")
    if raw_source is None:
        raw_source = context.metadata.get("problem_tests")
    if raw_source is None:
        raw_source = context.metadata.get("problem_base_tests")
    base_inputs = _normalize_duel_inputs(raw_source if raw_source is not None else [])
    if not base_inputs:
        raise ValueError("至少需要一个 base_inputs/base_tests/cases/problem_tests")
    return base_inputs


def _core_event_logger(context: ToolRuntimeContext):
    settings = _resolve_settings(context)
    app_logger = setup_application_logger(settings, logger_namespace="tool_executor")
    return create_component_event_logger(
        settings=settings,
        app_logger=app_logger,
        component="tool_executor",
    )


def _required_str(arguments: dict[str, Any], key: str) -> str:
    value = str(arguments.get(key, "")).strip()
    if not value:
        raise ValueError(f"{key} 不能为空")
    return value


def _required_text(arguments: dict[str, Any], key: str) -> str:
    raw = arguments.get(key)
    text = "" if raw is None else str(raw)
    if not text.strip():
        raise ValueError(f"{key} 不能为空")
    return text


def _first_nonempty_argument(arguments: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        raw = arguments.get(key)
        text = "" if raw is None else str(raw)
        if text.strip():
            return text
    return ""


def _resolve_workspace_write_content(arguments: dict[str, Any], aliases: tuple[str, ...]) -> str:
    text = _first_nonempty_argument(arguments, aliases)
    if text.strip():
        return text
    accepted = ", ".join(aliases)
    raise ValueError(f"content 不能为空，可兼容字段: {accepted}")


def _resolve_problem_slug(arguments: dict[str, Any], context: ToolRuntimeContext) -> str:
    raw = (
        str(arguments.get("url_or_slug", "")).strip()
        or str(arguments.get("slug", "")).strip()
        or str(context.metadata.get("problem_slug", "")).strip()
    )
    if not raw:
        raise ValueError("缺少 slug/url_or_slug（可由 context.metadata.problem_slug 注入）")
    return extract_leetcode_slug(raw)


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
    return ""


def _is_submission_accepted(status_payload: dict[str, Any]) -> bool:
    status_msg = str(status_payload.get("status_msg", "")).strip().lower()
    compare_result = str(status_payload.get("compare_result", "")).strip()
    if status_msg in {"accepted", "accepted!", "通过"}:
        return True
    return compare_result == "100.00%"


def _preview_submission_code(code: str, *, max_lines: int = 120, max_chars: int = 6000) -> str:
    lines = str(code).splitlines()[: max(1, int(max_lines))]
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[:max_chars] + "\n... (已截断)"
    return text


def _extract_submission_diagnostics(status_payload: dict[str, Any]) -> dict[str, Any]:
    raw = status_payload.get("raw_response")
    if not isinstance(raw, dict):
        return {}
    return {
        "last_testcase": str(raw.get("last_testcase", ""))[:1000],
        "expected_output": str(raw.get("expected_output", ""))[:1000],
        "code_output": str(raw.get("code_output", ""))[:1000],
        "std_output": str(raw.get("std_output", ""))[:1000],
        "total_correct": int(raw.get("total_correct", 0) or 0),
        "total_testcases": int(raw.get("total_testcases", 0) or 0),
    }


def load_problem(arguments: dict[str, Any], _context: ToolRuntimeContext) -> dict[str, Any]:
    problem_path = Path(_required_str(arguments, "problem_path"))
    if not problem_path.exists() or not problem_path.is_file():
        raise FileNotFoundError(f"题目文件不存在: {problem_path}")
    problem = Problem.from_file(problem_path)
    return problem.to_prompt_payload()


def run_solution_tests(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    code = _required_str(arguments, "code")
    function_name = _required_str(arguments, "function_name")
    tests_raw = arguments.get("tests", [])
    if not isinstance(tests_raw, list):
        raise ValueError("tests 必须为 list")

    tests: list[TestCase] = []
    for item in tests_raw:
        if isinstance(item, TestCase):
            tests.append(item)
        elif isinstance(item, dict):
            tests.append(TestCase.from_dict(item))
        else:
            raise ValueError("tests 列表元素必须为 dict 或 TestCase")

    timeout_seconds = float(arguments.get("timeout_seconds", 0) or 0) or None
    service = _resolve_execution_service(arguments, context)
    result = service.run_solution(
        code=code,
        function_name=function_name,
        tests=tests,
        timeout_seconds=timeout_seconds,
    )
    return result.to_dict()


def run_test_generator(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    script_path = Path(_required_str(arguments, "script_path"))
    if not script_path.exists() or not script_path.is_file():
        raise FileNotFoundError(f"测试脚本不存在: {script_path}")

    timeout_seconds = float(arguments.get("timeout_seconds", 0) or 0) or None
    service = _resolve_execution_service(arguments, context)
    result = service.run_test_generator(script_path=script_path, timeout_seconds=timeout_seconds)

    payload = {
        "tests": result.tests,
        "error": None,
    }
    if result.error is not None:
        payload["error"] = {
            "error_type": result.error.error_type,
            "message": result.error.message,
        }
    return payload


def _normalize_duel_inputs(raw_cases: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_cases, list):
        raise ValueError("cases/base_tests/base_inputs 必须为 list")

    normalized: list[dict[str, Any]] = []
    for item in raw_cases:
        if not isinstance(item, dict):
            continue
        if "input" in item and isinstance(item["input"], dict):
            normalized.append(dict(item["input"]))
        else:
            normalized.append(dict(item))
    return normalized


def generate_duel_cases(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    raw_source = arguments.get("base_inputs")
    if raw_source is None:
        raw_source = arguments.get("base_tests")
    if raw_source is None:
        raw_source = arguments.get("cases", [])

    base_inputs = _normalize_duel_inputs(raw_source)
    if not base_inputs:
        raise ValueError("至少需要一个 base_inputs/base_tests/cases")

    extra_inputs = _normalize_duel_inputs(arguments.get("extra_inputs", []))
    max_cases = max(1, int(arguments.get("max_cases", 200)))
    mutations_per_case = max(0, int(arguments.get("mutations_per_case", 2)))
    seed_value = arguments.get("seed")
    seed = int(seed_value) if seed_value is not None else None
    include_original = bool(arguments.get("include_original", True))
    deduplicate = bool(arguments.get("deduplicate", True))

    service = _resolve_execution_service(arguments, context)
    result = service.generate_duel_cases(
        base_inputs=base_inputs,
        max_cases=max_cases,
        mutations_per_case=mutations_per_case,
        seed=seed,
        include_original=include_original,
        deduplicate=deduplicate,
        extra_inputs=extra_inputs,
    )
    return result.to_dict()


def generate_duel_dataset(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    raw_source = arguments.get("base_inputs")
    if raw_source is None:
        raw_source = arguments.get("base_tests")
    if raw_source is None:
        raw_source = arguments.get("cases", [])

    base_inputs = _normalize_duel_inputs(raw_source)
    if not base_inputs:
        raise ValueError("至少需要一个 base_inputs/base_tests/cases")

    extra_inputs = _normalize_duel_inputs(arguments.get("extra_inputs", []))
    max_cases = max(1, int(arguments.get("max_cases", 200)))
    mutations_per_case = max(0, int(arguments.get("mutations_per_case", 2)))
    max_small_cases = max(0, int(arguments.get("max_small_cases", min(48, max_cases))))
    max_extreme_cases = max(0, int(arguments.get("max_extreme_cases", 12)))
    seed_value = arguments.get("seed")
    seed = int(seed_value) if seed_value is not None else None
    include_original = bool(arguments.get("include_original", True))
    deduplicate = bool(arguments.get("deduplicate", True))
    output_raw = arguments.get("output_path")
    output_path = Path(str(output_raw)).expanduser() if output_raw else None

    service = _resolve_execution_service(arguments, context)
    result = service.generate_duel_dataset(
        base_inputs=base_inputs,
        max_cases=max_cases,
        mutations_per_case=mutations_per_case,
        max_small_cases=max_small_cases,
        max_extreme_cases=max_extreme_cases,
        seed=seed,
        include_original=include_original,
        deduplicate=deduplicate,
        extra_inputs=extra_inputs,
        output_path=output_path,
    )
    return result.to_dict()


def run_duel(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    candidate_code = _required_str(arguments, "candidate_code")
    oracle_code = _required_str(arguments, "oracle_code")
    function_name = _required_str(arguments, "function_name")
    oracle_function_name = str(arguments.get("oracle_function_name", "")).strip() or None

    raw_cases = arguments.get("cases", [])
    case_inputs = _normalize_duel_inputs(raw_cases)
    if not case_inputs:
        raise ValueError("cases 不能为空")

    timeout_seconds = float(arguments.get("timeout_seconds", 0) or 0) or None
    top_k = max(1, int(arguments.get("top_k", 5)))

    service = _resolve_execution_service(arguments, context)
    result = service.run_duel(
        candidate_code=candidate_code,
        oracle_code=oracle_code,
        function_name=function_name,
        cases=case_inputs,
        oracle_function_name=oracle_function_name,
        timeout_seconds=timeout_seconds,
        top_k=top_k,
    )
    return result.to_dict()


def retrieve_memories(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    query_text = _required_str(arguments, "query_text")
    top_k = max(1, int(arguments.get("top_k", 3)))
    storage = _resolve_storage(arguments, context)
    items = storage.retrieve_memories(query_text=query_text, top_k=top_k)
    return {
        "items": [item.to_prompt_payload() for item in items],
        "count": len(items),
    }


def list_runs(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    limit = max(1, int(arguments.get("limit", 20)))
    storage = _resolve_storage(arguments, context)
    rows = storage.list_recent_runs(limit=limit)
    return {
        "items": rows,
        "count": len(rows),
    }


def score_trend(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    limit = max(1, int(arguments.get("limit", 30)))
    storage = _resolve_storage(arguments, context)
    rows = storage.list_score_trend(limit=limit)
    return {
        "items": rows,
        "count": len(rows),
    }


def serp_search(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    settings = _resolve_settings(context)
    query = _required_str(arguments, "query")

    max_results = max(1, int(getattr(settings, "serpapi_max_results", 5) or 5))
    requested_top_k = int(arguments.get("top_k", max_results))
    top_k = max(1, min(requested_top_k, max_results))

    timeout_default = float(getattr(settings, "serpapi_timeout_seconds", 20.0) or 20.0)
    timeout_seconds = float(arguments.get("timeout_seconds", timeout_default))
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds 必须 > 0")

    api_key = str(getattr(settings, "serpapi_api_key", "") or "").strip()
    if not api_key:
        raise ValueError("未配置 SERPAPI_API_KEY（可使用 LMA_SERPAPI_API_KEY 或 SERPAPI_API_KEY）")

    cache_dir = Path(settings.data_dir) / "serpapi_cache"
    cache_ttl_seconds = max(0, int(getattr(settings, "serpapi_cache_ttl_seconds", 1800) or 1800))
    enable_cache = bool(getattr(settings, "serpapi_enable_cache", True))
    event_logger = _core_event_logger(context).bind(tool_name="serp_search")

    return search_serpapi(
        query=query,
        api_key=api_key,
        top_k=top_k,
        timeout_seconds=timeout_seconds,
        base_url=str(getattr(settings, "serpapi_base_url", "https://serpapi.com/search.json") or "").strip()
        or "https://serpapi.com/search.json",
        engine=str(getattr(settings, "serpapi_engine", "google") or "").strip() or "google",
        gl=str(getattr(settings, "serpapi_gl", "cn") or "").strip(),
        hl=str(getattr(settings, "serpapi_hl", "zh-cn") or "").strip(),
        cache_dir=cache_dir,
        cache_ttl_seconds=cache_ttl_seconds,
        enable_cache=enable_cache,
        event_logger=event_logger,
    )


def fetch_leetcode_problem(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    settings = _resolve_settings(context)
    url_or_slug = (
        str(arguments.get("url_or_slug", "")).strip()
        or str(arguments.get("url", "")).strip()
        or str(arguments.get("slug", "")).strip()
    )
    if not url_or_slug:
        raise ValueError("url_or_slug 不能为空")

    timeout_seconds = float(arguments.get("timeout_seconds", 30.0))
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds 必须 > 0")

    refresh = bool(arguments.get("refresh", False))
    cache_dir_raw = arguments.get("cache_dir")
    cache_dir = Path(str(cache_dir_raw)).expanduser() if cache_dir_raw else (Path(settings.data_dir) / "leetcode")

    output_raw = arguments.get("output_path")
    output_path = Path(str(output_raw)).expanduser() if output_raw else None

    result = fetch_normalize_and_cache(
        url_or_slug=url_or_slug,
        cache_dir=cache_dir,
        refresh=refresh,
        output_path=output_path,
        timeout_seconds=timeout_seconds,
        event_logger=_core_event_logger(context),
    )
    return {
        "slug": result.slug,
        "title": result.title,
        "tests_count": result.tests_count,
        "cache_hit": result.cache_hit,
        "raw_path": str(result.raw_path),
        "normalized_path": str(result.normalized_path),
    }


def prepare_submission(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    settings = _resolve_settings(context)
    output_dir = Path(_required_str(arguments, "output_dir"))
    lang = str(arguments.get("lang", "python3")).strip() or "python3"

    timeout_seconds = float(arguments.get("timeout_seconds", settings.leetcode_submit_timeout_seconds))
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds 必须 > 0")

    prepared = prepare_submission_from_output(
        output_dir=output_dir,
        url_or_slug=str(arguments.get("url_or_slug", "")).strip() or None,
        lang=lang,
        timeout_seconds=timeout_seconds,
        event_logger=_core_event_logger(context),
    )
    return prepared.to_dict()


def submit_solution(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    settings = _resolve_settings(context)
    slug = _required_str(arguments, "slug")
    question_id = _required_str(arguments, "question_id")
    typed_code = _required_str(arguments, "typed_code")
    lang = str(arguments.get("lang", "python3")).strip() or "python3"

    cookie = str(arguments.get("cookie", settings.leetcode_cookie)).strip()
    if not cookie:
        raise ValueError("未提供 leetcode cookie")

    csrf_token = str(arguments.get("csrf_token", settings.leetcode_csrf_token)).strip() or extract_csrf_from_cookie(cookie)
    if not csrf_token:
        raise ValueError("未提供 csrf_token，且无法从 cookie 中提取")

    timeout_seconds = float(arguments.get("timeout_seconds", settings.leetcode_submit_timeout_seconds))
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds 必须 > 0")

    return submit_leetcode_cn_solution(
        slug=slug,
        question_id=question_id,
        typed_code=typed_code,
        lang=lang,
        cookie=cookie,
        csrf_token=csrf_token,
        timeout_seconds=timeout_seconds,
        event_logger=_core_event_logger(context),
    )


def check_submission_status(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    settings = _resolve_settings(context)
    slug = _required_str(arguments, "slug")
    submission_id = _required_str(arguments, "submission_id")

    cookie = str(arguments.get("cookie", settings.leetcode_cookie)).strip()
    if not cookie:
        raise ValueError("未提供 leetcode cookie")

    csrf_token = str(arguments.get("csrf_token", settings.leetcode_csrf_token)).strip() or extract_csrf_from_cookie(cookie)
    if not csrf_token:
        raise ValueError("未提供 csrf_token，且无法从 cookie 中提取")

    timeout_seconds = float(arguments.get("timeout_seconds", settings.leetcode_submit_timeout_seconds))
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds 必须 > 0")

    return check_leetcode_cn_submission(
        slug=slug,
        submission_id=submission_id,
        cookie=cookie,
        csrf_token=csrf_token,
        timeout_seconds=timeout_seconds,
        event_logger=_core_event_logger(context),
    )


def shell_list_directory(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_shell_tool_service(arguments, context)
    return service.list_directory(arguments)


def shell_read_file(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_shell_tool_service(arguments, context)
    return service.read_file(arguments)


def shell_search_text(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_shell_tool_service(arguments, context)
    return service.search_text(arguments)


def shell_write_file(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_shell_tool_service(arguments, context)
    # 可写工具默认仍由 tool_executor 的审批与只读策略控制，这里仅执行写入。
    return service.write_file(arguments, allow_mutation=True)


def shell_environment_info(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_shell_tool_service(arguments, context)
    return service.environment_info(arguments)


def workspace_write_solution(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    content = _resolve_workspace_write_content(
        arguments,
        ("content", "code", "final_code", "candidate_code", "source", "text"),
    )
    return service.write_workspace_file(filename="solution.py", content=content, arguments=arguments)


def workspace_write_oracle(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    content = _resolve_workspace_write_content(arguments, ("content", "oracle_code", "code", "source", "text"))
    return service.write_workspace_file(filename="oracle.py", content=content, arguments=arguments)


def workspace_write_gen_cases(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    content = _resolve_workspace_write_content(arguments, ("content", "gen_cases_code", "code", "source", "text"))
    return service.write_workspace_file(filename="gen_cases.py", content=content, arguments=arguments)


def workspace_read_solution(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    start_line = int(arguments.get("start_line", 1))
    end_line = int(arguments.get("end_line", 0))
    max_chars = int(arguments.get("max_chars", 20_000))
    return service.read_workspace_file(
        filename="solution.py",
        start_line=start_line,
        end_line=end_line,
        max_chars=max_chars,
        arguments=arguments,
    )


def workspace_read_oracle(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    start_line = int(arguments.get("start_line", 1))
    end_line = int(arguments.get("end_line", 0))
    max_chars = int(arguments.get("max_chars", 20_000))
    return service.read_workspace_file(
        filename="oracle.py",
        start_line=start_line,
        end_line=end_line,
        max_chars=max_chars,
        arguments=arguments,
    )


def workspace_read_gen_cases(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    start_line = int(arguments.get("start_line", 1))
    end_line = int(arguments.get("end_line", 0))
    max_chars = int(arguments.get("max_chars", 20_000))
    return service.read_workspace_file(
        filename="gen_cases.py",
        start_line=start_line,
        end_line=end_line,
        max_chars=max_chars,
        arguments=arguments,
    )


def workspace_apply_unified_diff(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    patch_text = _required_text(arguments, "patch_text")
    timeout_seconds = float(arguments.get("timeout_seconds", 8.0))
    execution_service = _resolve_execution_service(arguments, context)
    return service.apply_unified_diff(
        patch_text=patch_text,
        policy=execution_service.sandbox_policy,
        timeout_seconds=timeout_seconds,
        arguments=arguments,
    )


def workspace_generate_duel_dataset(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    base_inputs = _resolve_base_inputs(arguments, context)
    extra_inputs = _normalize_duel_inputs(arguments.get("extra_inputs", []))
    max_cases = max(1, int(arguments.get("max_cases", 200)))
    mutations_per_case = max(0, int(arguments.get("mutations_per_case", 2)))
    max_small_cases = max(0, int(arguments.get("max_small_cases", min(48, max_cases))))
    max_extreme_cases = max(0, int(arguments.get("max_extreme_cases", 12)))
    seed_value = arguments.get("seed")
    seed = int(seed_value) if seed_value is not None else None
    include_original = bool(arguments.get("include_original", True))
    deduplicate = bool(arguments.get("deduplicate", True))
    return service.generate_duel_dataset(
        base_inputs=base_inputs,
        extra_inputs=extra_inputs,
        max_cases=max_cases,
        mutations_per_case=mutations_per_case,
        max_small_cases=max_small_cases,
        max_extreme_cases=max_extreme_cases,
        seed=seed,
        include_original=include_original,
        deduplicate=deduplicate,
        arguments=arguments,
    )


def workspace_run_solution_tests(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    function_name = _resolve_problem_function_name(arguments, context)
    tests = _resolve_problem_tests(arguments, context)
    timeout_seconds = float(arguments.get("timeout_seconds", 0) or 0) or None
    result = service.run_solution_tests(
        function_name=function_name,
        tests=tests,
        timeout_seconds=timeout_seconds,
        arguments=arguments,
    )
    return result.to_dict()


def workspace_leetcode_run(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    """在当前 run 的 workspace/solution.py 上执行题目样例（本地）。"""
    service = _resolve_workspace_tool_service(arguments, context)
    function_name = _resolve_problem_function_name(arguments, context)
    tests = _resolve_problem_tests(arguments, context)
    timeout_seconds = float(arguments.get("timeout_seconds", 0) or 0) or None
    result = service.run_solution_tests(
        function_name=function_name,
        tests=tests,
        timeout_seconds=timeout_seconds,
        arguments=arguments,
    )
    payload = result.to_dict()
    payload["mode"] = "leetcode_local_run"
    payload["slug"] = str(context.metadata.get("problem_slug", "")).strip()
    payload["function_name"] = function_name
    return payload


def workspace_leetcode_submit(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    """提交当前 workspace/solution.py 到 LeetCode，并可轮询结果。"""
    settings = _resolve_settings(context)
    run_root_raw = context.metadata.get("run_root") or context.metadata.get("output_dir")
    if not str(run_root_raw or "").strip():
        raise ValueError("workspace_leetcode_submit 缺少 run_root 上下文（context.metadata.run_root）")
    run_root = Path(str(run_root_raw)).expanduser().resolve()
    workspace = RunWorkspace.from_run_root(run_root)
    workspace.ensure_layout()
    solution_path = workspace.resolve_workspace_file("solution.py")
    if not solution_path.exists() or not solution_path.is_file():
        raise FileNotFoundError(f"缺少 solution.py: {solution_path}")

    solution_code = solution_path.read_text(encoding="utf-8")
    slug = _resolve_problem_slug(arguments, context)
    local_function_name = _resolve_problem_function_name(arguments, context)
    lang = str(arguments.get("lang", "python3")).strip() or "python3"
    timeout_seconds = float(arguments.get("timeout_seconds", settings.leetcode_submit_timeout_seconds))
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds 必须 > 0")

    wait = bool(arguments.get("wait", True))
    poll_interval_seconds = max(0.2, float(arguments.get("poll_interval_seconds", 2.0)))
    max_polls = max(1, int(arguments.get("max_polls", 30)))

    cookie = str(arguments.get("cookie", settings.leetcode_cookie)).strip()
    if not cookie:
        raise ValueError("未提供 leetcode cookie")
    csrf_token = str(arguments.get("csrf_token", settings.leetcode_csrf_token)).strip() or extract_csrf_from_cookie(cookie)
    if not csrf_token:
        raise ValueError("未提供 csrf_token，且无法从 cookie 中提取")

    event_logger = _core_event_logger(context)
    question = fetch_leetcode_cn_question(
        slug=slug,
        timeout_seconds=timeout_seconds,
        event_logger=event_logger,
    )
    question_id = str(question.get("questionId") or "").strip()
    if not question_id:
        raise RuntimeError(f"无法获取 question_id: {slug}")
    canonical_function_name = _extract_submission_function_name(question) or local_function_name
    typed_code = build_leetcode_submission_code(
        solution_code,
        function_name=canonical_function_name,
        source_function_names=[local_function_name],
    )
    typed_code_preview = _preview_submission_code(typed_code)
    confirm_token = build_confirm_token(
        slug=slug,
        question_id=question_id,
        typed_code=typed_code,
    )

    submitted = submit_leetcode_cn_solution(
        slug=slug,
        question_id=question_id,
        typed_code=typed_code,
        lang=lang,
        cookie=cookie,
        csrf_token=csrf_token,
        timeout_seconds=timeout_seconds,
        event_logger=event_logger,
    )

    status_history: list[dict[str, Any]] = []
    poll_error_type = ""
    poll_error_message = ""
    final_status: dict[str, Any] = {}
    if wait:
        for idx in range(1, max_polls + 1):
            try:
                status = check_leetcode_cn_submission(
                    slug=slug,
                    submission_id=str(submitted["submission_id"]),
                    cookie=cookie,
                    csrf_token=csrf_token,
                    timeout_seconds=timeout_seconds,
                    event_logger=event_logger,
                )
            except Exception as exc:
                poll_error_type = type(exc).__name__
                poll_error_message = str(exc)
                break
            status_history.append(status)
            final_status = status
            if bool(status.get("finished", False)):
                break
            if idx < max_polls:
                time.sleep(poll_interval_seconds)

    accepted = _is_submission_accepted(final_status) if final_status else False
    diagnostics = _extract_submission_diagnostics(final_status)
    payload = {
        "schema_version": "v1",
        "slug": slug,
        "question_id": question_id,
        "function_name": canonical_function_name,
        "lang": lang,
        "confirm_token": confirm_token,
        "typed_code_preview": typed_code_preview,
        "submission_id": str(submitted.get("submission_id", "") or ""),
        "wait": wait,
        "poll_interval_seconds": poll_interval_seconds,
        "max_polls": max_polls,
        "poll_count": len(status_history),
        "finished": bool(final_status.get("finished", False)),
        "accepted": bool(accepted),
        "state": str(final_status.get("state", "") or ""),
        "status_msg": str(final_status.get("status_msg", "") or ""),
        "status_runtime": str(final_status.get("status_runtime", "") or ""),
        "status_memory": str(final_status.get("status_memory", "") or ""),
        "compare_result": str(final_status.get("compare_result", "") or ""),
        "poll_error_type": poll_error_type,
        "poll_error_message": poll_error_message,
        "diagnostics": diagnostics,
        "raw_submit": submitted,
        "raw_status_history": status_history,
    }

    artifact_path = run_root / "online_submission_agent.json"
    artifact_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    payload["artifact_path"] = str(artifact_path)
    return payload


def workspace_run_duel(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    function_name = _resolve_problem_function_name(arguments, context)
    timeout_seconds = float(arguments.get("timeout_seconds", 0) or 0) or None
    top_k = max(1, int(arguments.get("top_k", 5)))
    result = service.run_duel(
        function_name=function_name,
        timeout_seconds=timeout_seconds,
        top_k=top_k,
        arguments=arguments,
    )
    return result.to_dict()


def template_retrieve(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    query = str(arguments.get("query", "")).strip()
    if not query:
        return {
            "templates": [],
            "message": "",
        }

    settings = _resolve_settings(context)
    event_logger = _core_event_logger(context).bind(tool_name="template_retrieve")
    try:
        runner = TemplateScoutRunner(
            settings=settings,
            event_logger=event_logger,
        )
        return runner.run(query=query, context=context)
    except Exception as exc:
        event_logger.event(
            "template_retrieve.error",
            level="ERROR",
            error_type=type(exc).__name__,
            error_msg=str(exc),
        )
        return {
            "templates": [],
            "message": "",
        }


def dump_json(arguments: dict[str, Any], _context: ToolRuntimeContext) -> str:
    value = arguments.get("value")
    return json.dumps(value, ensure_ascii=False)
