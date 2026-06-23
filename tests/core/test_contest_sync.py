from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.contest_sync import (
    build_recent_regular_contest_manifest,
    fetch_contest_info_and_cache,
    fetch_recent_regular_contests,
    find_latest_regular_contest_number,
)
from core.model import ContestCacheResult, ContestInfo, ContestQuestionRef
from core import contest_sync as contest_sync_module


def _question(slug: str, *, title: str | None = None) -> ContestQuestionRef:
    return ContestQuestionRef(
        id=1,
        question_id=f"qid-{slug}",
        credit=3,
        title=title or slug,
        english_title=title or slug,
        title_slug=slug,
        category_slug="algorithms",
        difficulty=1,
    )


def _contest(slug: str, start_time: int, questions: list[ContestQuestionRef]) -> ContestInfo:
    return ContestInfo(
        id=start_time,
        title=slug,
        title_slug=slug,
        description="",
        duration=5400,
        start_time=start_time,
        is_virtual=False,
        question_refs=questions,
    )


def test_fetch_contest_info_and_cache_reads_cache(tmp_path: Path) -> None:
    cache_dir = tmp_path / "leetcode"
    raw_path = cache_dir / "contests" / "raw" / "weekly-contest-100.json"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    contest = _contest("weekly-contest-100", 1000, [_question("alpha")])
    raw_path.write_text(
        json.dumps({"contest_info": contest.to_dict()}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    result = fetch_contest_info_and_cache("weekly-contest-100", cache_dir=cache_dir)

    assert result.cache_hit is True
    assert result.raw_path == raw_path
    assert result.contest.title_slug == "weekly-contest-100"
    assert [item.title_slug for item in result.contest.question_refs] == ["alpha"]


def test_find_latest_regular_contest_number(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_fetch(contest_slug: str, timeout_seconds: float = 30.0, event_logger=None) -> ContestInfo:
        index = int(contest_slug.rsplit("-", 1)[1])
        if index < 8 or index > 37:
            raise RuntimeError("竞赛不存在")
        return _contest(contest_slug, index, [_question(f"p-{index}")])

    monkeypatch.setattr(contest_sync_module, "fetch_leetcode_cn_contest", fake_fetch)

    assert find_latest_regular_contest_number("weekly-contest") == 37


def test_fetch_recent_regular_contests_merges_by_start_time(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def fake_latest(prefix: str, timeout_seconds: float = 30.0, event_logger=None) -> int:
        return 104 if prefix == "weekly-contest" else 52

    def fake_cached(contest_slug: str, cache_dir: Path, refresh: bool = False, timeout_seconds: float = 30.0, event_logger=None) -> ContestCacheResult:
        prefix, contest_number_raw = contest_slug.rsplit("-", 1)
        contest_number = int(contest_number_raw)
        if prefix == "weekly-contest":
            start_time = 10_000 + contest_number * 10
        else:
            start_time = 10_005 + contest_number * 20
        contest = _contest(contest_slug, start_time, [_question(f"{contest_slug}-problem")])
        return ContestCacheResult(contest=contest, raw_path=cache_dir / f"{contest_slug}.json", cache_hit=False)

    monkeypatch.setattr(contest_sync_module, "find_latest_regular_contest_number", fake_latest)
    monkeypatch.setattr(contest_sync_module, "fetch_contest_info_and_cache", fake_cached)

    results = fetch_recent_regular_contests(
        cache_dir=tmp_path / "leetcode",
        limit=4,
        refresh=False,
    )

    assert [item.contest.title_slug for item in results] == [
        "biweekly-contest-52",
        "weekly-contest-104",
        "weekly-contest-103",
        "biweekly-contest-51",
    ]


def test_fetch_recent_regular_contests_skips_empty_question_contests(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def fake_latest(prefix: str, timeout_seconds: float = 30.0, event_logger=None) -> int:
        return 4 if prefix == "weekly-contest" else 2

    def fake_cached(
        contest_slug: str,
        cache_dir: Path,
        refresh: bool = False,
        timeout_seconds: float = 30.0,
        event_logger=None,
    ) -> ContestCacheResult:
        prefix, contest_number_raw = contest_slug.rsplit("-", 1)
        contest_number = int(contest_number_raw)
        questions = [] if contest_slug in {"weekly-contest-4", "biweekly-contest-2"} else [_question(f"{contest_slug}-problem")]
        start_time = 10_000 + (contest_number * (10 if prefix == "weekly-contest" else 20))
        if prefix == "biweekly-contest":
            start_time += 5
        contest = _contest(contest_slug, start_time, questions)
        return ContestCacheResult(contest=contest, raw_path=cache_dir / f"{contest_slug}.json", cache_hit=False)

    monkeypatch.setattr(contest_sync_module, "find_latest_regular_contest_number", fake_latest)
    monkeypatch.setattr(contest_sync_module, "fetch_contest_info_and_cache", fake_cached)

    results = fetch_recent_regular_contests(
        cache_dir=tmp_path / "leetcode",
        limit=3,
        refresh=False,
    )

    assert [item.contest.title_slug for item in results] == [
        "weekly-contest-3",
        "biweekly-contest-1",
        "weekly-contest-2",
    ]


def test_build_recent_regular_contest_manifest_deduplicates_problem_fetches(tmp_path: Path) -> None:
    contests = [
        ContestCacheResult(
            contest=_contest("weekly-contest-101", 1010, [_question("alpha"), _question("shared")]),
            raw_path=tmp_path / "weekly-contest-101.json",
            cache_hit=False,
        ),
        ContestCacheResult(
            contest=_contest("biweekly-contest-51", 1020, [_question("shared"), _question("beta")]),
            raw_path=tmp_path / "biweekly-contest-51.json",
            cache_hit=True,
        ),
    ]
    calls: list[str] = []

    def fake_problem_fetcher(slug: str, **kwargs) -> dict[str, object]:
        calls.append(slug)
        return {
            "slug": slug,
            "title": slug.upper(),
            "tests_count": 2,
            "raw_path": str(tmp_path / "raw" / f"{slug}.raw.json"),
            "normalized_path": str(tmp_path / "normalized" / f"{slug}.json"),
            "cache_hit": False,
        }

    manifest = build_recent_regular_contest_manifest(
        contests,
        cache_dir=tmp_path / "leetcode",
        problem_fetcher=fake_problem_fetcher,
    )

    assert manifest["contest_count"] == 2
    assert manifest["unique_problem_count"] == 3
    assert manifest["errors"] == []
    assert calls == ["alpha", "shared", "beta"]
    assert len(manifest["problems"]) == 3
    assert manifest["contests"][1]["problems"][0]["normalized_path"].endswith("shared.json")
