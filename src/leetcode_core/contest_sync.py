from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request, urlopen

from activity_log import EventLogger, NOOP_EVENT_LOGGER

from .model import ContestCacheResult, ContestInfo


LEETCODE_CN_CONTEST_INFO_URL = "https://leetcode.cn/contest/api/info/{slug}"
_DEFAULT_USER_AGENT = "leetcode-multi-agent/0.1"
_REGULAR_CONTEST_SERIES = ("weekly-contest", "biweekly-contest")


def fetch_leetcode_cn_contest(
    contest_slug: str,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> ContestInfo:
    slug = str(contest_slug or "").strip().lower()
    if not slug:
        raise ValueError("contest_slug 不能为空")

    logger = event_logger or NOOP_EVENT_LOGGER
    logger.event(
        "leetcode_core.fetch_contest.start",
        status="start",
        component="leetcode_core",
        contest_slug=slug,
        timeout_seconds=timeout_seconds,
    )

    req = Request(
        LEETCODE_CN_CONTEST_INFO_URL.format(slug=slug),
        headers={
            "User-Agent": _DEFAULT_USER_AGENT,
            "Referer": f"https://leetcode.cn/contest/{slug}/",
            "Origin": "https://leetcode.cn",
            "Accept": "application/json",
        },
        method="GET",
    )
    with urlopen(req, timeout=timeout_seconds) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    if raw.get("error"):
        message = str(raw.get("error", "未知错误"))
        logger.event(
            "leetcode_core.fetch_contest.end",
            level="ERROR",
            status="error",
            component="leetcode_core",
            contest_slug=slug,
            error_type="ContestNotFound",
            error_msg=message,
        )
        raise RuntimeError(message)

    contest_payload = raw.get("contest")
    questions_payload = raw.get("questions")
    if not isinstance(contest_payload, dict) or not isinstance(questions_payload, list):
        logger.event(
            "leetcode_core.fetch_contest.end",
            level="ERROR",
            status="error",
            component="leetcode_core",
            contest_slug=slug,
            error_type="ContestPayloadError",
            error_msg="contest/questions 字段缺失",
        )
        raise RuntimeError("contest/questions 字段缺失")

    contest = ContestInfo.from_dict(
        {
            **contest_payload,
            "current_timestamp": raw.get("current_timestamp"),
            "unrated": raw.get("unrated", False),
            "ranking_updated": raw.get("ranking_updated", False),
            "questions": questions_payload,
        }
    )
    logger.event(
        "leetcode_core.fetch_contest.end",
        status="ok",
        component="leetcode_core",
        contest_slug=contest.title_slug,
        question_count=len(contest.question_refs),
        start_time=contest.start_time,
    )
    return contest


def fetch_contest_info_and_cache(
    contest_slug: str,
    cache_dir: Path,
    refresh: bool = False,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> ContestCacheResult:
    slug = str(contest_slug or "").strip().lower()
    if not slug:
        raise ValueError("contest_slug 不能为空")

    logger = event_logger or NOOP_EVENT_LOGGER
    raw_dir = cache_dir / "contests" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{slug}.json"

    if raw_path.exists() and not refresh:
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
        contest_data = payload.get("contest_info")
        if not isinstance(contest_data, dict):
            contest_data = payload.get("contest")
        if not isinstance(contest_data, dict):
            raise RuntimeError(f"竞赛缓存格式异常: {raw_path}")
        contest = ContestInfo.from_dict(contest_data)
        logger.event(
            "leetcode_core.fetch_contest_cache.hit",
            status="ok",
            component="leetcode_core",
            contest_slug=contest.title_slug,
            raw_path=str(raw_path),
        )
        return ContestCacheResult(contest=contest, raw_path=raw_path, cache_hit=True)

    contest = fetch_leetcode_cn_contest(
        contest_slug=slug,
        timeout_seconds=timeout_seconds,
        event_logger=logger,
    )
    fetched_at = datetime.now(timezone.utc).isoformat()
    payload = {
        "schema_version": "v1",
        "source": "leetcode_cn_contest",
        "contest_slug": contest.title_slug,
        "fetched_at": fetched_at,
        "contest_info": contest.to_dict(),
    }
    raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.event(
        "leetcode_core.fetch_contest_cache.write",
        status="ok",
        component="leetcode_core",
        contest_slug=contest.title_slug,
        raw_path=str(raw_path),
        question_count=len(contest.question_refs),
    )
    return ContestCacheResult(contest=contest, raw_path=raw_path, cache_hit=False)


def find_latest_regular_contest_number(
    series_prefix: str,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> int:
    prefix = str(series_prefix or "").strip().lower()
    if not prefix:
        raise ValueError("series_prefix 不能为空")

    logger = event_logger or NOOP_EVENT_LOGGER
    logger.event(
        "leetcode_core.find_latest_contest.start",
        status="start",
        component="leetcode_core",
        series_prefix=prefix,
    )

    def exists(index: int) -> bool:
        if index <= 0:
            return False
        try:
            fetch_leetcode_cn_contest(f"{prefix}-{index}", timeout_seconds=timeout_seconds, event_logger=logger)
        except RuntimeError as exc:
            if "不存在" in str(exc):
                return False
            raise
        return True

    seed = 1
    seed_exists = exists(seed)
    while not seed_exists:
        seed *= 2
        if seed > 8192:
            break
        seed_exists = exists(seed)

    if not seed_exists:
        raise RuntimeError(f"未找到竞赛序列: {prefix}")

    lower = seed
    upper = max(seed * 2, seed + 1)
    while exists(upper):
        lower = upper
        upper *= 2
        if upper > 8192:
            break

    if lower <= 0:
        raise RuntimeError(f"未找到竞赛序列: {prefix}")

    while lower + 1 < upper:
        middle = (lower + upper) // 2
        if exists(middle):
            lower = middle
        else:
            upper = middle

    logger.event(
        "leetcode_core.find_latest_contest.end",
        status="ok",
        component="leetcode_core",
        series_prefix=prefix,
        latest_number=lower,
    )
    return lower


def fetch_recent_regular_contests(
    cache_dir: Path,
    limit: int = 10,
    refresh: bool = False,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> list[ContestCacheResult]:
    if limit <= 0:
        raise ValueError("limit 必须大于 0")

    logger = event_logger or NOOP_EVENT_LOGGER
    latest_numbers = {
        prefix: find_latest_regular_contest_number(prefix, timeout_seconds=timeout_seconds, event_logger=logger)
        for prefix in _REGULAR_CONTEST_SERIES
    }

    candidate_results: list[ContestCacheResult] = []
    fetch_window = max(limit, 6)
    for prefix, latest_number in latest_numbers.items():
        start_number = max(1, latest_number - fetch_window + 1)
        for contest_number in range(latest_number, start_number - 1, -1):
            contest_slug = f"{prefix}-{contest_number}"
            result = fetch_contest_info_and_cache(
                contest_slug=contest_slug,
                cache_dir=cache_dir,
                refresh=refresh,
                timeout_seconds=timeout_seconds,
                event_logger=logger,
            )
            candidate_results.append(result)

    candidate_results.sort(
        key=lambda item: (item.contest.start_time, item.contest.id),
        reverse=True,
    )

    seen: set[str] = set()
    recent_results: list[ContestCacheResult] = []
    for result in candidate_results:
        slug = result.contest.title_slug
        if not result.contest.question_refs:
            continue
        if slug in seen:
            continue
        seen.add(slug)
        recent_results.append(result)
        if len(recent_results) >= limit:
            break

    logger.event(
        "leetcode_core.fetch_recent_contests.end",
        status="ok",
        component="leetcode_core",
        contest_count=len(recent_results),
        contest_slugs="|".join(item.contest.title_slug for item in recent_results),
    )
    return recent_results


def build_recent_regular_contest_manifest(
    contests: list[ContestCacheResult],
    *,
    cache_dir: Path,
    problem_fetcher: Callable[..., dict[str, Any]],
    refresh: bool = False,
    timeout_seconds: float = 30.0,
    output_path: Path | None = None,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    manifest: dict[str, Any] = {
        "schema_version": "v1",
        "source": "leetcode_cn_recent_regular_contests",
        "series": list(_REGULAR_CONTEST_SERIES),
        "fetched_at": fetched_at,
        "cache_dir": str(cache_dir),
        "contest_count": len(contests),
        "unique_problem_count": 0,
        "contests": [],
        "problems": [],
        "errors": [],
    }

    problem_index: dict[str, dict[str, Any]] = {}
    for contest_result in contests:
        contest = contest_result.contest
        contest_entry = contest.to_dict()
        contest_entry["cache_path"] = str(contest_result.raw_path)
        contest_entry["cache_hit"] = contest_result.cache_hit
        contest_entry["problems"] = []

        for question in contest.question_refs:
            problem_entry = problem_index.get(question.title_slug)
            if problem_entry is None:
                try:
                    fetched = problem_fetcher(
                        question.title_slug,
                        cache_dir=cache_dir,
                        refresh=refresh,
                        timeout_seconds=timeout_seconds,
                    )
                    problem_entry = {
                        "slug": str(fetched.get("slug", question.title_slug)),
                        "title": str(fetched.get("title", question.title)),
                        "tests_count": int(fetched.get("tests_count", 0) or 0),
                        "raw_path": str(fetched.get("raw_path", "")),
                        "normalized_path": str(fetched.get("normalized_path", "")),
                        "cache_hit": bool(fetched.get("cache_hit", False)),
                    }
                    problem_index[question.title_slug] = problem_entry
                    manifest["problems"].append(problem_entry)
                except Exception as exc:
                    error_item = {
                        "contest_slug": contest.title_slug,
                        "problem_slug": question.title_slug,
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                    }
                    manifest["errors"].append(error_item)
                    contest_entry["problems"].append(
                        {
                            **question.to_dict(),
                            "fetch_status": "error",
                            "error": error_item,
                        }
                    )
                    continue

            contest_entry["problems"].append(
                {
                    **question.to_dict(),
                    "fetch_status": "ok",
                    "normalized_path": problem_entry["normalized_path"],
                    "raw_path": problem_entry["raw_path"],
                    "tests_count": problem_entry["tests_count"],
                    "cache_hit": problem_entry["cache_hit"],
                }
            )

        manifest["contests"].append(contest_entry)

    manifest["unique_problem_count"] = len(problem_index)

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    return manifest
