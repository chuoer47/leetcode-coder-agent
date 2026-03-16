from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from activity_log import create_component_event_logger, setup_application_logger
from leetcode_core.submit import (
    build_confirm_token,
    check_leetcode_cn_submission,
    extract_csrf_from_cookie,
    prepare_submission_from_output,
    submit_leetcode_cn_solution,
)
from leetcode_core.sync import fetch_normalize_and_cache
from leetcode_multi_agent.config import Settings, load_settings
from leetcode_multi_agent.orchestrator import MultiAgentOrchestrator, ProblemRunSummary


def _to_optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def _to_optional_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"无法解析布尔值: {value}")


def _to_optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _parse_profiles(value: str | list[str] | None) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, list):
        items = [str(item).strip().lower() for item in value if str(item).strip()]
    else:
        items = [item.strip().lower() for item in str(value).split(",") if item.strip()]
    return items or None


def _apply_overrides(
    settings: Settings,
    profiles: str | list[str] | None,
    rag_top_k: int | None,
    llm_parallel: bool | None,
    max_test_rounds: int | None,
    disable_score_agent: bool,
    debug: bool,
) -> Settings:
    parsed_profiles = _parse_profiles(profiles)
    if parsed_profiles:
        settings.solver_profiles = parsed_profiles
    if rag_top_k is not None and rag_top_k > 0:
        settings.rag_top_k = rag_top_k
    if llm_parallel is not None:
        settings.serial_llm_calls = not llm_parallel
    if max_test_rounds is not None and max_test_rounds >= 0:
        settings.max_test_rounds = max_test_rounds
    if disable_score_agent:
        settings.enable_score_agent = False
    if debug:
        settings.log_level = "DEBUG"
    return settings


def _summary_to_dict(summary: ProblemRunSummary) -> dict[str, Any]:
    return asdict(summary)


def _core_event_logger(settings: Settings):
    app_logger = setup_application_logger(settings, logger_namespace="leetcode_ma_webui")
    return create_component_event_logger(
        settings=settings,
        app_logger=app_logger,
        component="leetcode_core",
    )


def run_problem(payload: dict[str, Any]) -> dict[str, Any]:
    problem_path_raw = str(payload.get("problem_path", "")).strip()
    if not problem_path_raw:
        raise ValueError("problem_path 不能为空")
    problem_path = Path(problem_path_raw)
    if not problem_path.exists():
        raise FileNotFoundError(f"题目文件不存在: {problem_path}")
    if not problem_path.is_file():
        raise ValueError(f"problem_path 不是文件: {problem_path}")

    settings = load_settings(
        backend_override=payload.get("backend") or None,
        model_override=payload.get("model") or None,
    )
    settings = _apply_overrides(
        settings,
        profiles=payload.get("profiles"),
        rag_top_k=_to_optional_int(payload.get("rag_top_k")),
        llm_parallel=_to_optional_bool(payload.get("llm_parallel")),
        max_test_rounds=_to_optional_int(payload.get("max_test_rounds")),
        disable_score_agent=bool(_to_optional_bool(payload.get("disable_score_agent"))),
        debug=bool(_to_optional_bool(payload.get("debug"))),
    )
    orchestrator = MultiAgentOrchestrator(settings)
    summary = orchestrator.run_problem(problem_path)
    return _summary_to_dict(summary)


def run_all(payload: dict[str, Any]) -> dict[str, Any]:
    problems_dir = Path(str(payload.get("problems_dir", "examples/problems")).strip())
    if not problems_dir.exists() or not problems_dir.is_dir():
        raise FileNotFoundError(f"题目目录不存在: {problems_dir}")

    settings = load_settings(
        backend_override=payload.get("backend") or None,
        model_override=payload.get("model") or None,
    )
    settings = _apply_overrides(
        settings,
        profiles=payload.get("profiles"),
        rag_top_k=_to_optional_int(payload.get("rag_top_k")),
        llm_parallel=_to_optional_bool(payload.get("llm_parallel")),
        max_test_rounds=_to_optional_int(payload.get("max_test_rounds")),
        disable_score_agent=bool(_to_optional_bool(payload.get("disable_score_agent"))),
        debug=bool(_to_optional_bool(payload.get("debug"))),
    )

    orchestrator = MultiAgentOrchestrator(settings)
    problem_files = sorted(problems_dir.glob("*.json"))
    if not problem_files:
        raise ValueError(f"目录下未找到题目 JSON: {problems_dir}")

    items: list[dict[str, Any]] = []
    failed = 0
    for problem_file in problem_files:
        summary = orchestrator.run_problem(problem_file)
        row = _summary_to_dict(summary)
        items.append(row)
        if not summary.final_passed:
            failed += 1

    return {
        "total": len(problem_files),
        "failed": failed,
        "passed": len(problem_files) - failed,
        "items": items,
    }


def list_runs(limit: int = 20) -> list[dict[str, Any]]:
    settings = load_settings()
    orchestrator = MultiAgentOrchestrator(settings)
    return orchestrator.storage.list_recent_runs(limit=max(1, int(limit)))


def score_trend(limit: int = 30) -> list[dict[str, Any]]:
    settings = load_settings()
    orchestrator = MultiAgentOrchestrator(settings)
    return orchestrator.storage.list_score_trend(limit=max(1, int(limit)))


def fetch_leetcode(payload: dict[str, Any]) -> dict[str, Any]:
    url = str(payload.get("url", "")).strip()
    if not url:
        raise ValueError("url 不能为空")

    settings = load_settings()
    cache_dir_value = payload.get("cache_dir")
    cache_dir = Path(str(cache_dir_value).strip()) if cache_dir_value else (settings.data_dir / "leetcode")

    output_value = payload.get("output")
    output = Path(str(output_value).strip()) if output_value else None

    timeout = float(payload.get("timeout", 30.0))
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    core_logger = _core_event_logger(settings)
    result = fetch_normalize_and_cache(
        url_or_slug=url,
        cache_dir=cache_dir,
        refresh=bool(payload.get("refresh", False)),
        output_path=output,
        timeout_seconds=timeout,
        event_logger=core_logger,
    )

    return {
        "slug": result.slug,
        "title": result.title,
        "tests_count": result.tests_count,
        "cache_hit": result.cache_hit,
        "raw_path": str(result.raw_path),
        "normalized_path": str(result.normalized_path),
    }


def prepare_submit(payload: dict[str, Any]) -> dict[str, Any]:
    output_dir_raw = str(payload.get("output_dir", "")).strip()
    if not output_dir_raw:
        raise ValueError("output_dir 不能为空")

    settings = load_settings()
    timeout = _to_optional_float(payload.get("timeout")) or settings.leetcode_submit_timeout_seconds
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    core_logger = _core_event_logger(settings)

    prepared = prepare_submission_from_output(
        output_dir=Path(output_dir_raw),
        url_or_slug=str(payload.get("url_or_slug", "")).strip() or None,
        lang=str(payload.get("lang", "python3")).strip() or "python3",
        timeout_seconds=timeout,
        event_logger=core_logger,
    )
    return prepared.to_dict()


def submit_leetcode(payload: dict[str, Any]) -> dict[str, Any]:
    confirm = bool(_to_optional_bool(payload.get("confirm")))
    if not confirm:
        raise ValueError("本接口为半自动提交流程，必须设置 confirm=true")

    slug = str(payload.get("slug", "")).strip()
    question_id = str(payload.get("question_id", "")).strip()
    typed_code = str(payload.get("typed_code", "")).strip()
    confirm_token = str(payload.get("confirm_token", "")).strip()
    lang = str(payload.get("lang", "python3")).strip() or "python3"

    if not slug:
        raise ValueError("slug 不能为空")
    if not question_id:
        raise ValueError("question_id 不能为空")
    if not typed_code:
        raise ValueError("typed_code 不能为空")
    if not confirm_token:
        raise ValueError("confirm_token 不能为空，请先调用 prepare-submit")

    expected_token = build_confirm_token(slug=slug, question_id=question_id, typed_code=typed_code)
    if confirm_token != expected_token:
        raise ValueError("confirm_token 校验失败，请重新 prepare-submit 后确认")

    settings = load_settings()
    cookie = settings.leetcode_cookie
    if not cookie:
        raise ValueError("未配置 LMA_LEETCODE_COOKIE，无法提交")

    csrf = settings.leetcode_csrf_token or extract_csrf_from_cookie(cookie)
    if not csrf:
        raise ValueError("未配置 LMA_LEETCODE_CSRF_TOKEN，且无法从 Cookie 自动提取 csrftoken")

    timeout = _to_optional_float(payload.get("timeout")) or settings.leetcode_submit_timeout_seconds
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    core_logger = _core_event_logger(settings)

    return submit_leetcode_cn_solution(
        slug=slug,
        question_id=question_id,
        typed_code=typed_code,
        lang=lang,
        cookie=cookie,
        csrf_token=csrf,
        timeout_seconds=timeout,
        event_logger=core_logger,
    )


def submission_status(payload: dict[str, Any]) -> dict[str, Any]:
    slug = str(payload.get("slug", "")).strip()
    submission_id = str(payload.get("submission_id", "")).strip()
    if not slug:
        raise ValueError("slug 不能为空")
    if not submission_id:
        raise ValueError("submission_id 不能为空")

    settings = load_settings()
    cookie = settings.leetcode_cookie
    if not cookie:
        raise ValueError("未配置 LMA_LEETCODE_COOKIE，无法查询提交状态")
    csrf = settings.leetcode_csrf_token or extract_csrf_from_cookie(cookie)
    if not csrf:
        raise ValueError("未配置 LMA_LEETCODE_CSRF_TOKEN，且无法从 Cookie 自动提取 csrftoken")

    timeout = _to_optional_float(payload.get("timeout")) or settings.leetcode_submit_timeout_seconds
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    core_logger = _core_event_logger(settings)

    return check_leetcode_cn_submission(
        slug=slug,
        submission_id=submission_id,
        cookie=cookie,
        csrf_token=csrf,
        timeout_seconds=timeout,
        event_logger=core_logger,
    )
