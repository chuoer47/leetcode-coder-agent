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
    sandbox_policy_from_settings,
)
from execution.workspace_tools import WorkspaceToolService
from execution.workspace_tools.layout import RunWorkspace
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


def workspace_write_solution(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    content = _required_text(arguments, "content")
    return service.write_workspace_file(filename="solution.py", content=content, arguments=arguments)


def workspace_write_oracle(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    content = _required_text(arguments, "content")
    return service.write_workspace_file(filename="oracle.py", content=content, arguments=arguments)


def workspace_write_gen_cases(arguments: dict[str, Any], context: ToolRuntimeContext) -> dict[str, Any]:
    service = _resolve_workspace_tool_service(arguments, context)
    content = _required_text(arguments, "content")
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
