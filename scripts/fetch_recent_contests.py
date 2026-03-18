from __future__ import annotations

import argparse
import sys
from pathlib import Path

from leetcode_core import build_recent_regular_contest_manifest, fetch_recent_regular_contests
from leetcode_multi_agent.config import load_settings
from tool_executor import ToolExecutionService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="抓取最近 regular contests 并归一化 40 道题")
    parser.add_argument("--env-file", type=Path, default=None, help="leetcode_multi_agent 环境文件")
    parser.add_argument("--limit", type=int, default=10, help="抓取最近多少场 regular contest")
    parser.add_argument("--timeout", type=float, default=30.0, help="网络超时（秒）")
    parser.add_argument("--refresh", action="store_true", help="忽略 contest/problem 本地缓存并重新拉取")
    parser.add_argument("--cache-dir", type=Path, default=None, help="LeetCode 缓存目录，默认 data/leetcode_multi_agent/leetcode")
    parser.add_argument("--output", type=Path, default=None, help="聚合清单输出路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.limit <= 0:
        parser.error("--limit 必须大于 0")
    if args.timeout <= 0:
        parser.error("--timeout 必须大于 0")

    settings = load_settings(env_file=args.env_file)
    cache_dir = args.cache_dir or (settings.data_dir / "leetcode")
    output_path = args.output or (cache_dir / "contests" / f"recent_regular_contests_top{args.limit}.json")

    tool_service = ToolExecutionService.from_config(settings=settings)
    contests = fetch_recent_regular_contests(
        cache_dir=cache_dir,
        limit=args.limit,
        refresh=args.refresh,
        timeout_seconds=args.timeout,
    )
    manifest = build_recent_regular_contest_manifest(
        contests,
        cache_dir=cache_dir,
        refresh=args.refresh,
        timeout_seconds=args.timeout,
        output_path=output_path,
        problem_fetcher=lambda slug, **kwargs: tool_service.fetch_leetcode_problem(url_or_slug=slug, **kwargs),
    )

    print(
        "[CONTESTS]"
        f" contests={manifest['contest_count']}"
        f" unique_problems={manifest['unique_problem_count']}"
        f" errors={len(manifest['errors'])}"
        f" output={output_path}"
    )
    for contest in manifest["contests"]:
        ok_count = sum(1 for item in contest["problems"] if item.get("fetch_status") == "ok")
        print(
            f"  - {contest['title_slug']} questions={len(contest['question_refs'])} fetched={ok_count} cache={contest['cache_hit']}"
        )

    return 0 if not manifest["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
