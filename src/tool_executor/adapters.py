from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from activity_log import create_component_event_logger, setup_application_logger
from execution import (
    AgentRuntimeSettings,
    SandboxExecutionService,
    ShellToolService,
    TemplateToolService,
    sandbox_policy_from_settings,
)
from leetcode_core.submit import (
    check_leetcode_cn_submission,
    extract_csrf_from_cookie,
    prepare_submission_from_output,
    submit_leetcode_cn_solution,
)
from leetcode_core.sync import fetch_normalize_and_cache
from leetcode_multi_agent.config import load_settings
from leetcode_multi_agent.model import Problem, TestCase
from leetcode_multi_agent.storage import SQLiteStorage

from .model import ToolRuntimeContext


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


def _default_template_library_root() -> Path:
    return Path(__file__).resolve().parents[2] / "templates"


def _resolve_template_tool_service(arguments: dict[str, Any], context: ToolRuntimeContext) -> TemplateToolService:
    settings = _resolve_settings(context)
    sandbox_name = str(arguments.get("__sandbox__", "")).strip().lower()
    if sandbox_name in {"process", "nsjail"} and getattr(settings, "sandbox_backend", "auto") != sandbox_name:
        settings = replace(settings, sandbox_backend=sandbox_name)
    policy = sandbox_policy_from_settings(settings)
    timeout_seconds = float(arguments.get("timeout_seconds", 5.0))
    if timeout_seconds <= 0:
        timeout_seconds = 5.0

    template_root_raw = context.metadata.get("template_library_root")
    template_root = Path(str(template_root_raw)).expanduser() if template_root_raw else _default_template_library_root()
    return TemplateToolService(
        sandbox_policy=policy,
        template_root=template_root,
        default_timeout_seconds=timeout_seconds,
    )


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


def template_list_directory(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_template_tool_service(arguments, context)
    return service.list_directory(arguments)


def template_read_file(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_template_tool_service(arguments, context)
    return service.read_file(arguments)


def template_search_text(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_template_tool_service(arguments, context)
    return service.search_text(arguments)


def dump_json(arguments: dict[str, Any], _context: ToolRuntimeContext) -> str:
    value = arguments.get("value")
    return json.dumps(value, ensure_ascii=False)
