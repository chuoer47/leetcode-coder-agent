from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from leetcode_core import build_recent_regular_contest_manifest, fetch_recent_regular_contests
from leetcode_multi_agent.config import load_settings
from tool_executor import ToolExecutionService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="抓取最近 regular contests 并归一化 40 道题")
    parser.add_argument("--env-file", type=Path, default=None, help="leetcode_multi_agent 环境文件")
    parser.add_argument("--limit", type=int, default=10, help="抓取最近多少场 regular contest")
    parser.add_argument("--offset", type=int, default=0, help="跳过最新多少场，再开始抓取（0 表示从最新开始）")
    parser.add_argument("--timeout", type=float, default=30.0, help="网络超时（秒）")
    parser.add_argument("--refresh", action="store_true", help="忽略 contest/problem 本地缓存并重新拉取")
    parser.add_argument("--cache-dir", type=Path, default=None, help="LeetCode 缓存目录，默认 data/leetcode_multi_agent/leetcode")
    parser.add_argument("--output", type=Path, default=None, help="聚合清单输出路径")
    parser.add_argument(
        "--sync-test-dir",
        type=Path,
        default=None,
        help="将 manifest 里的归一化题目同步覆盖到该目录（按现有 slug 一一对应）",
    )
    parser.add_argument(
        "--strict-sync",
        action="store_true",
        help="同步到 --sync-test-dir 时，要求 manifest 的题目 slug 集合与目标目录原始 slug 集合完全一致",
    )
    return parser


def _collect_json_slugs(directory: Path) -> list[str]:
    return sorted(path.stem for path in directory.glob("*.json") if path.is_file())


def _sync_manifest_to_test_dir(
    *,
    manifest: dict[str, object],
    sync_dir: Path,
    strict: bool,
) -> tuple[int, int, list[str], list[str]]:
    sync_dir.mkdir(parents=True, exist_ok=True)
    original_slugs = _collect_json_slugs(sync_dir)
    if not original_slugs:
        raise RuntimeError(f"{sync_dir} 没有可同步的原始 JSON 题目文件")

    raw_problems = manifest.get("problems", [])
    if not isinstance(raw_problems, list):
        raise RuntimeError("manifest.problems 格式非法")

    manifest_map: dict[str, Path] = {}
    for item in raw_problems:
        if not isinstance(item, dict):
            continue
        slug = str(item.get("slug", "")).strip()
        normalized_path = str(item.get("normalized_path", "")).strip()
        if not slug or not normalized_path:
            continue
        manifest_map[slug] = Path(normalized_path)

    manifest_slugs = sorted(manifest_map.keys())
    missing = sorted(slug for slug in original_slugs if slug not in manifest_map)
    extras = sorted(slug for slug in manifest_slugs if slug not in set(original_slugs))
    if strict and (missing or extras):
        raise RuntimeError(
            "严格同步失败：slug 集合不一致。"
            f" missing={missing[:8]} (count={len(missing)}),"
            f" extras={extras[:8]} (count={len(extras)})"
        )

    copied = 0
    for slug in original_slugs:
        if slug not in manifest_map:
            continue
        src = manifest_map[slug]
        if not src.exists() or not src.is_file():
            raise RuntimeError(f"归一化文件不存在: slug={slug} path={src}")
        dst = sync_dir / f"{slug}.json"
        payload = json.loads(src.read_text(encoding="utf-8"))
        dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        copied += 1
    return copied, len(original_slugs), missing, extras


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.limit <= 0:
        parser.error("--limit 必须大于 0")
    if args.offset < 0:
        parser.error("--offset 不能小于 0")
    if args.timeout <= 0:
        parser.error("--timeout 必须大于 0")

    settings = load_settings(env_file=args.env_file)
    cache_dir = args.cache_dir or (settings.data_dir / "leetcode")
    start_rank = args.offset + 1
    end_rank = args.offset + args.limit
    if args.offset == 0:
        default_output = cache_dir / "contests" / f"recent_regular_contests_top{args.limit}.json"
    else:
        default_output = cache_dir / "contests" / f"recent_regular_contests_rank{start_rank}_to_{end_rank}.json"
    output_path = args.output or default_output

    tool_service = ToolExecutionService.from_config(settings=settings)
    contests_all = fetch_recent_regular_contests(
        cache_dir=cache_dir,
        limit=args.limit + args.offset,
        refresh=args.refresh,
        timeout_seconds=args.timeout,
    )
    if len(contests_all) <= args.offset:
        raise RuntimeError(
            f"可用 contest 数量不足：total={len(contests_all)}，无法从 rank={start_rank} 开始抓取"
        )
    contests = contests_all[args.offset : args.offset + args.limit]
    if len(contests) < args.limit:
        raise RuntimeError(
            f"抓取数量不足：expected={args.limit}, actual={len(contests)}, offset={args.offset}"
        )

    manifest = build_recent_regular_contest_manifest(
        contests,
        cache_dir=cache_dir,
        refresh=args.refresh,
        timeout_seconds=args.timeout,
        output_path=output_path,
        problem_fetcher=lambda slug, **kwargs: tool_service.fetch_leetcode_problem(url_or_slug=slug, **kwargs),
    )

    synced_count = 0
    if args.sync_test_dir is not None:
        copied, total, missing_slugs, extra_slugs = _sync_manifest_to_test_dir(
            manifest=manifest,
            sync_dir=args.sync_test_dir,
            strict=bool(args.strict_sync),
        )
        synced_count = copied
        print(
            f"[SYNC] copied_from_manifest={copied}/{total}"
            f" missing={len(missing_slugs)} extras={len(extra_slugs)}"
            f" target={args.sync_test_dir}"
        )

        # 最近 10 场的题目集合可能与历史 data/test 发生轮换；
        # 为保证 data/test 与原始文件一一对应，这里对缺失 slug 做回填刷新。
        backfilled = 0
        for slug in missing_slugs:
            fetched = tool_service.fetch_leetcode_problem(
                url_or_slug=slug,
                cache_dir=cache_dir,
                refresh=args.refresh,
                timeout_seconds=args.timeout,
            )
            src = Path(str(fetched["normalized_path"]))
            if not src.exists() or not src.is_file():
                raise RuntimeError(f"回填失败，归一化文件不存在: slug={slug} path={src}")
            dst = args.sync_test_dir / f"{slug}.json"
            payload = json.loads(src.read_text(encoding="utf-8"))
            dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            backfilled += 1
        synced_count += backfilled
        if backfilled:
            print(f"[SYNC-BACKFILL] copied={backfilled} slugs={','.join(missing_slugs)}")
        if synced_count != total:
            raise RuntimeError(f"同步后数量不一致: synced={synced_count}, expected={total}")

    print(
        "[CONTESTS]"
        f" rank_range={start_rank}-{end_rank}"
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

    if synced_count:
        print(f"[SYNC-DONE] synced={synced_count}")

    return 0 if not manifest["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
