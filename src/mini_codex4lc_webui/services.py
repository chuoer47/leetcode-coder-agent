from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from leetcode_core.submit import extract_csrf_from_cookie
from mini_codex4lc.config import load_settings
from mini_codex4lc.model import MiniCodexSettings, SingleAgentPolicy, SingleRunSummary
from mini_codex4lc.runner import MiniCodexRunner
from tool_executor import ToolExecutionService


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


def _apply_settings_overrides(
    settings: MiniCodexSettings,
    *,
    debug: bool,
) -> MiniCodexSettings:
    if debug:
        settings.log_level = "DEBUG"
        settings.log_prompt_mode = "preview"
        settings.log_code_mode = "preview"
        settings.log_preview_chars = max(8000, int(settings.log_preview_chars))
    return settings


def _apply_policy_overrides(
    policy: SingleAgentPolicy,
    *,
    max_steps: int | None,
    max_tool_errors: int | None,
    observation_window: int | None,
    observation_preview_chars: int | None,
    memory_top_k: int | None,
    disable_memory: bool,
    enable_duel: bool | None,
) -> SingleAgentPolicy:
    updated = policy
    if max_steps is not None and max_steps > 0:
        updated = replace(updated, max_steps=max_steps)
    if max_tool_errors is not None and max_tool_errors >= 0:
        updated = replace(updated, max_tool_errors=max_tool_errors)
    if observation_window is not None and observation_window > 0:
        updated = replace(updated, observation_window=observation_window)
    if observation_preview_chars is not None and observation_preview_chars >= 80:
        updated = replace(updated, observation_preview_chars=observation_preview_chars)
    if memory_top_k is not None and memory_top_k > 0:
        updated = replace(updated, memory_top_k=memory_top_k)
    if disable_memory:
        updated = replace(updated, enable_memory_retrieval=False)
    if enable_duel is not None:
        updated = replace(updated, enable_duel=enable_duel)
    return updated


def _summary_to_dict(summary: SingleRunSummary) -> dict[str, Any]:
    return summary.to_dict()


def _tool_service(settings: MiniCodexSettings) -> ToolExecutionService:
    return ToolExecutionService.from_config(settings=settings)


def _runner_from_payload(payload: dict[str, Any]) -> tuple[MiniCodexRunner, MiniCodexSettings]:
    settings = load_settings(
        backend_override=payload.get("backend") or None,
        model_override=payload.get("model") or None,
        env_file=payload.get("env_file") or None,
    )
    settings = _apply_settings_overrides(
        settings,
        debug=bool(_to_optional_bool(payload.get("debug"))),
    )
    policy = _apply_policy_overrides(
        SingleAgentPolicy.from_settings(settings),
        max_steps=_to_optional_int(payload.get("max_steps")),
        max_tool_errors=_to_optional_int(payload.get("max_tool_errors")),
        observation_window=_to_optional_int(payload.get("observation_window")),
        observation_preview_chars=_to_optional_int(payload.get("observation_preview_chars")),
        memory_top_k=_to_optional_int(payload.get("memory_top_k")),
        disable_memory=bool(_to_optional_bool(payload.get("disable_memory"))),
        enable_duel=_to_optional_bool(payload.get("enable_duel")),
    )
    return MiniCodexRunner(settings=settings, policy=policy), settings


def run_problem(payload: dict[str, Any]) -> dict[str, Any]:
    problem_path_raw = str(payload.get("problem_path", "")).strip()
    if not problem_path_raw:
        raise ValueError("problem_path 不能为空")
    problem_path = Path(problem_path_raw)
    if not problem_path.exists() or not problem_path.is_file():
        raise FileNotFoundError(f"题目文件不存在: {problem_path}")

    runner, _settings = _runner_from_payload(payload)
    summary = runner.run_problem(problem_path)
    return _summary_to_dict(summary)


def fetch_leetcode(payload: dict[str, Any]) -> dict[str, Any]:
    url = str(payload.get("url", "")).strip()
    if not url:
        raise ValueError("url 不能为空")

    settings = load_settings(env_file=payload.get("env_file") or None)
    timeout = float(payload.get("timeout", 30.0))
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    cache_dir_value = payload.get("cache_dir")
    cache_dir = Path(str(cache_dir_value).strip()) if cache_dir_value else (settings.data_dir / "leetcode")
    output_value = payload.get("output")
    output = Path(str(output_value).strip()) if output_value else None

    service = _tool_service(settings)
    return service.fetch_leetcode_problem(
        url_or_slug=url,
        cache_dir=cache_dir,
        refresh=bool(payload.get("refresh", False)),
        output_path=output,
        timeout_seconds=timeout,
    )


def run_leetcode(payload: dict[str, Any]) -> dict[str, Any]:
    url = str(payload.get("url", "")).strip()
    if not url:
        raise ValueError("url 不能为空")

    runner, settings = _runner_from_payload(payload)
    timeout = float(payload.get("timeout", 30.0))
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    cache_dir_value = payload.get("cache_dir")
    cache_dir = Path(str(cache_dir_value).strip()) if cache_dir_value else (settings.data_dir / "leetcode")
    output_value = payload.get("output")
    output = Path(str(output_value).strip()) if output_value else None

    service = _tool_service(settings)
    fetched = service.fetch_leetcode_problem(
        url_or_slug=url,
        cache_dir=cache_dir,
        refresh=bool(payload.get("refresh", False)),
        output_path=output,
        timeout_seconds=timeout,
    )
    problem_path = Path(str(fetched["normalized_path"]))
    summary = runner.run_problem(problem_path)
    return {
        "fetch": fetched,
        "summary": _summary_to_dict(summary),
    }


def prepare_submit(payload: dict[str, Any]) -> dict[str, Any]:
    output_dir_raw = str(payload.get("output_dir", "")).strip()
    if not output_dir_raw:
        raise ValueError("output_dir 不能为空")

    settings = load_settings(env_file=payload.get("env_file") or None)
    timeout = _to_optional_float(payload.get("timeout")) or settings.leetcode_submit_timeout_seconds
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")

    service = _tool_service(settings)
    return service.prepare_submission(
        output_dir=Path(output_dir_raw),
        url_or_slug=str(payload.get("url_or_slug", "")).strip() or None,
        lang=str(payload.get("lang", "python3")).strip() or "python3",
        timeout_seconds=timeout,
    )


def submit_leetcode_auto(payload: dict[str, Any]) -> dict[str, Any]:
    output_dir_raw = str(payload.get("output_dir", "")).strip()
    if not output_dir_raw:
        raise ValueError("output_dir 不能为空")

    settings = load_settings(env_file=payload.get("env_file") or None)
    timeout = _to_optional_float(payload.get("timeout")) or settings.leetcode_submit_timeout_seconds
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    lang = str(payload.get("lang", "python3")).strip() or "python3"
    url_or_slug = str(payload.get("url_or_slug", payload.get("url", ""))).strip() or None
    wait = bool(_to_optional_bool(payload.get("wait")))
    poll_interval = max(0.2, _to_optional_float(payload.get("poll_interval")) or 2.0)
    max_polls = max(1, _to_optional_int(payload.get("max_polls")) or 30)

    service = _tool_service(settings)
    prepared = service.prepare_submission(
        output_dir=Path(output_dir_raw),
        url_or_slug=url_or_slug,
        lang=lang,
        timeout_seconds=timeout,
    )
    submitted = service.submit_solution(
        slug=str(prepared["slug"]),
        question_id=str(prepared["question_id"]),
        typed_code=str(prepared["typed_code"]),
        lang=str(prepared.get("lang", lang) or lang),
        timeout_seconds=timeout,
    )

    response: dict[str, Any] = {
        "prepared": prepared,
        "submitted": submitted,
    }
    if not wait:
        return response

    final_status: dict[str, Any] | None = None
    for index in range(1, max_polls + 1):
        status = service.check_submission_status(
            slug=str(prepared["slug"]),
            submission_id=str(submitted["submission_id"]),
            timeout_seconds=timeout,
        )
        final_status = dict(status)
        final_status["poll"] = index
        if bool(status.get("finished", False)):
            break
        if index < max_polls:
            time.sleep(poll_interval)

    response["status"] = final_status
    return response


def submission_status(payload: dict[str, Any]) -> dict[str, Any]:
    slug = str(payload.get("slug", "")).strip()
    submission_id = str(payload.get("submission_id", "")).strip()
    if not slug:
        raise ValueError("slug 不能为空")
    if not submission_id:
        raise ValueError("submission_id 不能为空")

    settings = load_settings(env_file=payload.get("env_file") or None)
    cookie = settings.leetcode_cookie
    if not cookie:
        raise ValueError("未配置 MC4LC_LEETCODE_COOKIE，无法查询提交状态")
    csrf = settings.leetcode_csrf_token or extract_csrf_from_cookie(cookie)
    if not csrf:
        raise ValueError("未配置 MC4LC_LEETCODE_CSRF_TOKEN，且无法从 Cookie 自动提取 csrftoken")

    timeout = _to_optional_float(payload.get("timeout")) or settings.leetcode_submit_timeout_seconds
    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    service = _tool_service(settings)
    return service.check_submission_status(
        slug=slug,
        submission_id=submission_id,
        cookie=cookie,
        csrf_token=csrf,
        timeout_seconds=timeout,
    )
