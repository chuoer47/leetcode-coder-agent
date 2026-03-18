from __future__ import annotations

import argparse
import time
from pathlib import Path

from tool_executor import ToolExecutionService

from .config import Settings, load_settings
from .orchestrator import MultiAgentOrchestrator


def _apply_overrides(
    settings: Settings,
    profiles: str | None,
    rag_top_k: int | None,
    llm_parallel: bool | None,
    max_test_rounds: int | None,
    disable_score_agent: bool,
    debug: bool,
) -> Settings:
    if profiles:
        parsed = [item.strip().lower() for item in profiles.split(",") if item.strip()]
        if parsed:
            settings.solver_profiles = parsed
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="leetcode-multi-agent 命令行")
    parser.add_argument("--env-file", type=Path, default=None, help="leetcode_multi_agent 专用环境文件，默认 .env.leetcode_multi_agent")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="运行单题")
    run_parser.add_argument("--problem", required=True, type=Path)
    run_parser.add_argument("--backend", choices=["openai"], default=None)
    run_parser.add_argument("--model", default=None)
    run_parser.add_argument("--profiles", default=None, help="覆盖默认 solver profiles，例如 baseline,optimized,conservative")
    run_parser.add_argument("--rag-top-k", type=int, default=None)
    run_parser.add_argument("--llm-parallel", action="store_true", help="启用并行 LLM 调用（默认关闭）")
    run_parser.add_argument("--max-test-rounds", type=int, default=None, help="覆盖扩展测试轮数")
    run_parser.add_argument("--disable-score-agent", action="store_true", help="关闭评分 Agent，仅使用规则评分")
    run_parser.add_argument("--debug", action="store_true", help="开启 DEBUG 级日志")

    run_all_parser = sub.add_parser("run-all", help="批量运行题目目录")
    run_all_parser.add_argument("--problems-dir", type=Path, default=Path("examples/problems"))
    run_all_parser.add_argument("--backend", choices=["openai"], default=None)
    run_all_parser.add_argument("--model", default=None)
    run_all_parser.add_argument("--profiles", default=None, help="覆盖默认 solver profiles")
    run_all_parser.add_argument("--rag-top-k", type=int, default=None)
    run_all_parser.add_argument("--llm-parallel", action="store_true", help="启用并行 LLM 调用（默认关闭）")
    run_all_parser.add_argument("--max-test-rounds", type=int, default=None, help="覆盖扩展测试轮数")
    run_all_parser.add_argument("--disable-score-agent", action="store_true", help="关闭评分 Agent，仅使用规则评分")
    run_all_parser.add_argument("--debug", action="store_true", help="开启 DEBUG 级日志")

    list_parser = sub.add_parser("list-runs", help="查看最近运行记录")
    list_parser.add_argument("--limit", type=int, default=20)

    trend_parser = sub.add_parser("score-trend", help="查看复盘评分趋势")
    trend_parser.add_argument("--limit", type=int, default=30)

    fetch_parser = sub.add_parser("fetch-leetcode", help="从 leetcode.cn 拉题并归一化缓存")
    fetch_parser.add_argument("--url", required=True, help="题目 URL 或 slug（例如 string-to-integer-atoi）")
    fetch_parser.add_argument("--refresh", action="store_true", help="忽略缓存并重新拉取")
    fetch_parser.add_argument("--timeout", type=float, default=30.0, help="拉题网络超时（秒）")
    fetch_parser.add_argument("--cache-dir", type=Path, default=None, help="缓存目录，默认 data/leetcode")
    fetch_parser.add_argument("--output", type=Path, default=None, help="归一化题目输出路径（可选）")

    run_lc_parser = sub.add_parser("run-leetcode", help="拉取 leetcode.cn 题目后直接运行")
    run_lc_parser.add_argument("--url", required=True, help="题目 URL 或 slug（例如 two-sum）")
    run_lc_parser.add_argument("--refresh", action="store_true", help="忽略缓存并重新拉取")
    run_lc_parser.add_argument("--timeout", type=float, default=30.0, help="拉题网络超时（秒）")
    run_lc_parser.add_argument("--cache-dir", type=Path, default=None, help="缓存目录，默认 data/leetcode")
    run_lc_parser.add_argument("--output", type=Path, default=None, help="归一化题目输出路径（可选）")
    run_lc_parser.add_argument("--backend", choices=["openai"], default=None)
    run_lc_parser.add_argument("--model", default=None)
    run_lc_parser.add_argument("--profiles", default=None, help="覆盖默认 solver profiles")
    run_lc_parser.add_argument("--rag-top-k", type=int, default=None)
    run_lc_parser.add_argument("--llm-parallel", action="store_true", help="启用并行 LLM 调用（默认关闭）")
    run_lc_parser.add_argument("--max-test-rounds", type=int, default=None, help="覆盖扩展测试轮数")
    run_lc_parser.add_argument("--disable-score-agent", action="store_true", help="关闭评分 Agent，仅使用规则评分")
    run_lc_parser.add_argument("--debug", action="store_true", help="开启 DEBUG 级日志")

    submit_auto_parser = sub.add_parser("submit-leetcode-auto", help="自动提交本地输出目录到 leetcode.cn")
    submit_auto_parser.add_argument("--output-dir", required=True, type=Path)
    submit_auto_parser.add_argument("--url", default=None, help="题目 URL 或 slug（可选，用于覆盖 slug）")
    submit_auto_parser.add_argument("--lang", default="python3")
    submit_auto_parser.add_argument("--timeout", type=float, default=None)
    submit_auto_parser.add_argument("--wait", action="store_true", help="提交后轮询状态直到完成或超限")
    submit_auto_parser.add_argument("--poll-interval", type=float, default=2.0, help="轮询间隔秒数")
    submit_auto_parser.add_argument("--max-polls", type=int, default=30, help="最大轮询次数")

    return parser


def run_one(
    problem: Path,
    backend: str | None,
    model: str | None,
    profiles: str | None,
    rag_top_k: int | None,
    llm_parallel: bool,
    max_test_rounds: int | None,
    disable_score_agent: bool,
    debug: bool,
    env_file: Path | None = None,
) -> int:
    settings = load_settings(backend_override=backend, model_override=model, env_file=env_file)
    settings = _apply_overrides(
        settings,
        profiles=profiles,
        rag_top_k=rag_top_k,
        llm_parallel=llm_parallel if llm_parallel else None,
        max_test_rounds=max_test_rounds,
        disable_score_agent=disable_score_agent,
        debug=debug,
    )
    orchestrator = MultiAgentOrchestrator(settings)
    summary = orchestrator.run_problem(problem)
    print(
        f"[RUN] slug={summary.slug} backend={summary.backend}/{summary.model} "
        f"pass={summary.final_pass_count}/{summary.total_tests} "
        f"winner={summary.winner_solver_id} vote={summary.winner_vote_total} "
        f"output={summary.output_dir}"
    )
    return 0 if summary.final_passed else 1


def run_all(
    problems_dir: Path,
    backend: str | None,
    model: str | None,
    profiles: str | None,
    rag_top_k: int | None,
    llm_parallel: bool,
    max_test_rounds: int | None,
    disable_score_agent: bool,
    debug: bool,
    env_file: Path | None = None,
) -> int:
    settings = load_settings(backend_override=backend, model_override=model, env_file=env_file)
    settings = _apply_overrides(
        settings,
        profiles=profiles,
        rag_top_k=rag_top_k,
        llm_parallel=llm_parallel if llm_parallel else None,
        max_test_rounds=max_test_rounds,
        disable_score_agent=disable_score_agent,
        debug=debug,
    )
    orchestrator = MultiAgentOrchestrator(settings)

    problem_files = sorted(problems_dir.glob("*.json"))
    if not problem_files:
        print(f"未在目录中找到题目 JSON: {problems_dir}")
        return 1

    failed = 0
    for problem_file in problem_files:
        summary = orchestrator.run_problem(problem_file)
        print(
            f"[RUN] slug={summary.slug} backend={summary.backend}/{summary.model} "
            f"pass={summary.final_pass_count}/{summary.total_tests} "
            f"winner={summary.winner_solver_id} vote={summary.winner_vote_total}"
        )
        if not summary.final_passed:
            failed += 1

    print(f"[DONE] total={len(problem_files)} failed={failed}")
    return 0 if failed == 0 else 1


def list_runs(limit: int, env_file: Path | None = None) -> int:
    settings = load_settings(env_file=env_file)
    tool_service = ToolExecutionService.from_config(settings=settings)
    rows = tool_service.list_runs(limit=limit)
    if not rows:
        print("暂无运行记录。")
        return 0

    for row in rows:
        print(
            f"{row['created_at']} run_id={row['run_id']} slug={row['slug']} "
            f"backend={row['backend']}/{row['model']} "
            f"pass={row['final_pass_count']}/{row['total_tests']}"
        )
    return 0


def score_trend(limit: int, env_file: Path | None = None) -> int:
    settings = load_settings(env_file=env_file)
    tool_service = ToolExecutionService.from_config(settings=settings)
    rows = tool_service.score_trend(limit=limit)
    if not rows:
        print("暂无评分趋势数据。")
        return 0

    for row in rows:
        print(
            f"{row['created_at']} run_id={row['run_id']} slug={row['slug']} "
            f"solver={row['solver_id']} score={row['score_total']} "
            f"vote={row['vote_total']} pass={row['pass']}"
        )
    return 0


def fetch_leetcode(
    url: str,
    refresh: bool,
    timeout: float,
    cache_dir: Path | None,
    output: Path | None,
    env_file: Path | None = None,
) -> int:
    settings = load_settings(env_file=env_file)
    tool_service = ToolExecutionService.from_config(settings=settings)
    root = cache_dir or (settings.data_dir / "leetcode")
    result = tool_service.fetch_leetcode_problem(
        url_or_slug=url,
        cache_dir=root,
        refresh=refresh,
        output_path=output,
        timeout_seconds=timeout,
    )
    print(
        f"[FETCH] slug={result['slug']} title={result['title']} tests={result['tests_count']} "
        f"cache={'hit' if result['cache_hit'] else 'miss'} "
        f"raw={result['raw_path']} normalized={result['normalized_path']}"
    )
    return 0


def run_leetcode(
    url: str,
    refresh: bool,
    timeout: float,
    cache_dir: Path | None,
    output: Path | None,
    backend: str | None,
    model: str | None,
    profiles: str | None,
    rag_top_k: int | None,
    llm_parallel: bool,
    max_test_rounds: int | None,
    disable_score_agent: bool,
    debug: bool,
    env_file: Path | None = None,
) -> int:
    settings = load_settings(backend_override=backend, model_override=model, env_file=env_file)
    settings = _apply_overrides(
        settings,
        profiles=profiles,
        rag_top_k=rag_top_k,
        llm_parallel=llm_parallel if llm_parallel else None,
        max_test_rounds=max_test_rounds,
        disable_score_agent=disable_score_agent,
        debug=debug,
    )

    tool_service = ToolExecutionService.from_config(settings=settings)
    root = cache_dir or (settings.data_dir / "leetcode")
    fetched = tool_service.fetch_leetcode_problem(
        url_or_slug=url,
        cache_dir=root,
        refresh=refresh,
        output_path=output,
        timeout_seconds=timeout,
    )
    problem_path = Path(str(fetched["normalized_path"]))
    orchestrator = MultiAgentOrchestrator(settings)
    summary = orchestrator.run_problem(problem_path)
    print(
        f"[FETCH+RUN] slug={summary.slug} cache={'hit' if fetched['cache_hit'] else 'miss'} "
        f"problem={problem_path} pass={summary.final_pass_count}/{summary.total_tests} "
        f"winner={summary.winner_solver_id} output={summary.output_dir}"
    )
    return 0 if summary.final_passed else 1


def submit_leetcode_auto(
    output_dir: Path,
    url: str | None,
    lang: str,
    timeout: float | None,
    wait: bool,
    poll_interval: float,
    max_polls: int,
    env_file: Path | None = None,
) -> int:
    settings = load_settings(env_file=env_file)
    tool_service = ToolExecutionService.from_config(settings=settings)
    submit_timeout = float(timeout) if timeout is not None else float(settings.leetcode_submit_timeout_seconds)
    if submit_timeout <= 0:
        raise ValueError("timeout 必须大于 0")

    prepared = tool_service.prepare_submission(
        output_dir=output_dir,
        url_or_slug=(url or "").strip() or None,
        lang=lang,
        timeout_seconds=submit_timeout,
    )
    submitted = tool_service.submit_solution(
        slug=str(prepared["slug"]),
        question_id=str(prepared["question_id"]),
        typed_code=str(prepared["typed_code"]),
        confirm=True,
        lang=str(prepared.get("lang", lang) or lang),
        timeout_seconds=submit_timeout,
    )
    print(
        f"[SUBMIT] slug={prepared['slug']} question_id={prepared['question_id']} "
        f"submission_id={submitted['submission_id']}"
    )

    if not wait:
        return 0

    interval = max(0.2, float(poll_interval))
    limit = max(1, int(max_polls))
    final_status: dict[str, object] | None = None
    for index in range(1, limit + 1):
        status = tool_service.check_submission_status(
            slug=str(prepared["slug"]),
            submission_id=str(submitted["submission_id"]),
            timeout_seconds=submit_timeout,
        )
        final_status = status
        state = str(status.get("state", ""))
        msg = str(status.get("status_msg", ""))
        print(f"[STATUS] poll={index}/{limit} state={state} msg={msg}")
        if bool(status.get("finished", False)):
            break
        if index < limit:
            time.sleep(interval)

    if final_status is None:
        return 2

    if not bool(final_status.get("finished", False)):
        print("[STATUS] 未在轮询次数内完成评测。")
        return 2

    status_msg = str(final_status.get("status_msg", "")).strip().lower()
    compare_result = str(final_status.get("compare_result", "")).strip()
    is_accepted = status_msg in {"accepted", "通过", "accepted!"} or compare_result == "100.00%"
    return 0 if is_accepted else 1


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        raise SystemExit(
            run_one(
                env_file=args.env_file,
                problem=args.problem,
                backend=args.backend,
                model=args.model,
                profiles=args.profiles,
                rag_top_k=args.rag_top_k,
                llm_parallel=args.llm_parallel,
                max_test_rounds=args.max_test_rounds,
                disable_score_agent=args.disable_score_agent,
                debug=args.debug,
            )
        )
    if args.command == "run-all":
        raise SystemExit(
            run_all(
                env_file=args.env_file,
                problems_dir=args.problems_dir,
                backend=args.backend,
                model=args.model,
                profiles=args.profiles,
                rag_top_k=args.rag_top_k,
                llm_parallel=args.llm_parallel,
                max_test_rounds=args.max_test_rounds,
                disable_score_agent=args.disable_score_agent,
                debug=args.debug,
            )
        )
    if args.command == "list-runs":
        raise SystemExit(list_runs(limit=args.limit, env_file=args.env_file))
    if args.command == "score-trend":
        raise SystemExit(score_trend(limit=args.limit, env_file=args.env_file))
    if args.command == "fetch-leetcode":
        raise SystemExit(
            fetch_leetcode(
                env_file=args.env_file,
                url=args.url,
                refresh=args.refresh,
                timeout=args.timeout,
                cache_dir=args.cache_dir,
                output=args.output,
            )
        )
    if args.command == "run-leetcode":
        raise SystemExit(
            run_leetcode(
                env_file=args.env_file,
                url=args.url,
                refresh=args.refresh,
                timeout=args.timeout,
                cache_dir=args.cache_dir,
                output=args.output,
                backend=args.backend,
                model=args.model,
                profiles=args.profiles,
                rag_top_k=args.rag_top_k,
                llm_parallel=args.llm_parallel,
                max_test_rounds=args.max_test_rounds,
                disable_score_agent=args.disable_score_agent,
                debug=args.debug,
            )
        )
    if args.command == "submit-leetcode-auto":
        raise SystemExit(
            submit_leetcode_auto(
                env_file=args.env_file,
                output_dir=args.output_dir,
                url=args.url,
                lang=args.lang,
                timeout=args.timeout,
                wait=args.wait,
                poll_interval=args.poll_interval,
                max_polls=args.max_polls,
            )
        )

    parser.print_help()
    raise SystemExit(1)


if __name__ == "__main__":
    main()
