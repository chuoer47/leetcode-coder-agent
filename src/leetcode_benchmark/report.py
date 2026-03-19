from __future__ import annotations

from pathlib import Path
from typing import Iterable

from .metrics import build_summary
from .model import AgentMetrics, ExperimentRunRecord, LLMMetrics, LocalEvalMetrics, OnlineSubmissionMetrics
from .utils import read_json, utc_now_iso, write_json


def load_record_file(path: Path) -> ExperimentRunRecord:
    raw = read_json(path)
    if not isinstance(raw, dict):
        raise ValueError(f"实验记录格式错误: {path}")
    llm = raw.get("llm_metrics") if isinstance(raw.get("llm_metrics"), dict) else {}
    local_eval = raw.get("local_eval") if isinstance(raw.get("local_eval"), dict) else {}
    online = raw.get("online_submission") if isinstance(raw.get("online_submission"), dict) else {}
    agent_raw = raw.get("agent_metrics") if isinstance(raw.get("agent_metrics"), dict) else None
    return ExperimentRunRecord(
        schema_version=str(raw.get("schema_version", "v1") or "v1"),
        experiment_id=str(raw.get("experiment_id", "") or ""),
        mode=str(raw.get("mode", "") or ""),
        run_id=str(raw.get("run_id", "") or ""),
        problem_path=str(raw.get("problem_path", "") or ""),
        slug=str(raw.get("slug", "") or ""),
        title=str(raw.get("title", "") or ""),
        source_url=str(raw.get("source_url", "") or ""),
        difficulty=str(raw.get("difficulty", "") or ""),
        topic_tags=[str(item) for item in raw.get("topic_tags", []) if str(item).strip()],
        backend=str(raw.get("backend", "") or ""),
        model=str(raw.get("model", "") or ""),
        output_dir=str(raw.get("output_dir", "") or ""),
        started_at=str(raw.get("started_at", "") or ""),
        finished_at=str(raw.get("finished_at", "") or ""),
        wall_clock_ms=float(raw.get("wall_clock_ms", 0.0) or 0.0),
        llm_metrics=LLMMetrics(
            calls=int(llm.get("calls", 0) or 0),
            errors=int(llm.get("errors", 0) or 0),
            fallback_count=int(llm.get("fallback_count", 0) or 0),
            total_duration_ms=float(llm.get("total_duration_ms", 0.0) or 0.0),
            prompt_tokens=int(llm["prompt_tokens"]) if llm.get("prompt_tokens") is not None else None,
            completion_tokens=int(llm["completion_tokens"]) if llm.get("completion_tokens") is not None else None,
            total_tokens=int(llm["total_tokens"]) if llm.get("total_tokens") is not None else None,
        ),
        local_eval=LocalEvalMetrics(
            total_tests=int(local_eval.get("total_tests", 0) or 0),
            passed_tests=int(local_eval.get("passed_tests", 0) or 0),
            failed_tests=int(local_eval.get("failed_tests", 0) or 0),
            pass_ratio=float(local_eval.get("pass_ratio", 0.0) or 0.0),
            elapsed_ms=float(local_eval.get("elapsed_ms", 0.0) or 0.0),
            all_passed=bool(local_eval.get("all_passed", False)),
            runtime_error_type=str(local_eval.get("runtime_error_type", "") or ""),
            runtime_error=str(local_eval.get("runtime_error", "") or ""),
            failed_samples=list(local_eval.get("failed_samples", [])),
        ),
        online_submission=OnlineSubmissionMetrics(
            attempted=bool(online.get("attempted", False)),
            prepared=bool(online.get("prepared", False)),
            waited_seconds=float(online.get("waited_seconds", 0.0) or 0.0),
            submission_id=str(online.get("submission_id", "") or ""),
            poll_count=int(online.get("poll_count", 0) or 0),
            finished=bool(online.get("finished", False)),
            state=str(online.get("state", "") or ""),
            status_msg=str(online.get("status_msg", "") or ""),
            compare_result=str(online.get("compare_result", "") or ""),
            accepted=bool(online.get("accepted", False)),
            status_runtime=str(online.get("status_runtime", "") or ""),
            status_memory=str(online.get("status_memory", "") or ""),
            prepare_error_type=str(online.get("prepare_error_type", "") or ""),
            prepare_error_message=str(online.get("prepare_error_message", "") or ""),
            submit_error_type=str(online.get("submit_error_type", "") or ""),
            submit_error_message=str(online.get("submit_error_message", "") or ""),
            poll_error_type=str(online.get("poll_error_type", "") or ""),
            poll_error_message=str(online.get("poll_error_message", "") or ""),
            raw_prepare=dict(online.get("raw_prepare", {})),
            raw_submit=dict(online.get("raw_submit", {})),
            raw_status_history=list(online.get("raw_status_history", [])),
        ),
        agent_metrics=(
            AgentMetrics(
                steps_taken=int(agent_raw.get("steps_taken", 0) or 0),
                tool_calls=int(agent_raw.get("tool_calls", 0) or 0),
                tool_errors=int(agent_raw.get("tool_errors", 0) or 0),
                stopped_reason=str(agent_raw.get("stopped_reason", "") or ""),
                base_repairs_used=int(agent_raw.get("base_repairs_used", 0) or 0),
                duel_repairs_used=int(agent_raw.get("duel_repairs_used", 0) or 0),
                duel_cases_count=int(agent_raw.get("duel_cases_count", 0) or 0),
                duel_mismatch_total=int(agent_raw.get("duel_mismatch_total", 0) or 0),
                state_history_count=int(agent_raw.get("state_history_count", 0) or 0),
                memory_hits=int(agent_raw.get("memory_hits", 0) or 0),
                template_read_calls=int(agent_raw.get("template_read_calls", 0) or 0),
                template_search_calls=int(agent_raw.get("template_search_calls", 0) or 0),
                state_done_count=int(agent_raw.get("state_done_count", 0) or 0),
                tool_call_successes=int(agent_raw.get("tool_call_successes", 0) or 0),
                tool_call_failures=int(agent_raw.get("tool_call_failures", 0) or 0),
            )
            if agent_raw is not None
            else None
        ),
        baseline_notes=dict(raw.get("baseline_notes", {})),
        artifacts=dict(raw.get("artifacts", {})),
        error_type=str(raw.get("error_type", "") or ""),
        error_message=str(raw.get("error_message", "") or ""),
    )


def load_records(paths: Iterable[Path]) -> list[ExperimentRunRecord]:
    records: list[ExperimentRunRecord] = []
    for path in paths:
        if not path.exists() or not path.is_file():
            continue
        records.append(load_record_file(path))
    return records


def write_experiment_report(
    *,
    experiment_id: str,
    baseline_records: list[ExperimentRunRecord],
    agent_records: list[ExperimentRunRecord],
    output_path: Path,
) -> None:
    baseline_summary = build_summary(experiment_id, "baseline", baseline_records)
    agent_summary = build_summary(experiment_id, "agent", agent_records)

    baseline_by_slug = {item.slug: item for item in baseline_records}
    agent_by_slug = {item.slug: item for item in agent_records}
    shared_slugs = sorted(set(baseline_by_slug) & set(agent_by_slug))

    agent_only_accept: list[str] = []
    baseline_only_accept: list[str] = []
    both_accept = 0
    neither_accept = 0
    for slug in shared_slugs:
        baseline = baseline_by_slug[slug]
        agent = agent_by_slug[slug]
        if baseline.online_submission.accepted and agent.online_submission.accepted:
            both_accept += 1
        elif agent.online_submission.accepted and not baseline.online_submission.accepted:
            agent_only_accept.append(slug)
        elif baseline.online_submission.accepted and not agent.online_submission.accepted:
            baseline_only_accept.append(slug)
        else:
            neither_accept += 1

    lines: list[str] = []
    lines.append(f"# mini_codex4lc 实验报告（{experiment_id}）")
    lines.append("")
    lines.append(f"生成时间：{utc_now_iso()}")
    lines.append("")
    lines.append("## 1. Baseline 汇总")
    lines.append("")
    lines.extend(_summary_lines(baseline_summary))
    lines.append("")
    lines.append("## 2. Agent 汇总")
    lines.append("")
    lines.extend(_summary_lines(agent_summary))
    lines.append("")
    lines.append("## 3. 配对对比")
    lines.append("")
    lines.append(f"- 共同题目数：{len(shared_slugs)}")
    lines.append(f"- 双方都 AC：{both_accept}")
    lines.append(f"- 仅 Agent AC：{len(agent_only_accept)}")
    lines.append(f"- 仅 Baseline AC：{len(baseline_only_accept)}")
    lines.append(f"- 双方都未 AC：{neither_accept}")
    if agent_only_accept:
        lines.append(f"- Agent 独占 AC：{', '.join(agent_only_accept)}")
    if baseline_only_accept:
        lines.append(f"- Baseline 独占 AC：{', '.join(baseline_only_accept)}")
    lines.append("")
    lines.append("## 4. 逐题对比")
    lines.append("")
    lines.append("| slug | 难度 | baseline 本地 | baseline 在线 | agent 本地 | agent 在线 | baseline 耗时ms | agent 耗时ms | baseline tokens | agent tokens |")
    lines.append("|---|---|---:|---|---:|---|---:|---:|---:|---:|")
    for slug in shared_slugs:
        baseline = baseline_by_slug[slug]
        agent = agent_by_slug[slug]
        lines.append(
            "| {slug} | {difficulty} | {b_local}/{b_total} | {b_online} | {a_local}/{a_total} | {a_online} | {b_ms:.2f} | {a_ms:.2f} | {b_tokens} | {a_tokens} |".format(
                slug=slug,
                difficulty=baseline.difficulty or agent.difficulty or "-",
                b_local=baseline.local_eval.passed_tests,
                b_total=baseline.local_eval.total_tests,
                b_online="AC" if baseline.online_submission.accepted else (baseline.online_submission.status_msg or "FAIL"),
                a_local=agent.local_eval.passed_tests,
                a_total=agent.local_eval.total_tests,
                a_online="AC" if agent.online_submission.accepted else (agent.online_submission.status_msg or "FAIL"),
                b_ms=baseline.wall_clock_ms,
                a_ms=agent.wall_clock_ms,
                b_tokens=baseline.llm_metrics.total_tokens if baseline.llm_metrics.total_tokens is not None else "-",
                a_tokens=agent.llm_metrics.total_tokens if agent.llm_metrics.total_tokens is not None else "-",
            )
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_json(output_path.with_suffix(".baseline.summary.json"), baseline_summary.to_dict())
    write_json(output_path.with_suffix(".agent.summary.json"), agent_summary.to_dict())


def _summary_lines(summary) -> list[str]:
    lines = [
        f"- 运行数：{summary.total_runs}",
        f"- AC 数：{summary.accepted_count}",
        f"- AC 率：{summary.accepted_rate:.2%}",
        f"- 已完成评测数：{summary.finished_submission_count}",
        f"- 已尝试提交数：{summary.attempted_submission_count}",
        f"- 平均求解耗时：{summary.avg_wall_clock_ms:.2f} ms",
        f"- 平均 LLM 耗时：{summary.avg_llm_duration_ms:.2f} ms",
        f"- 平均本地通过率：{summary.avg_local_pass_ratio:.2%}",
    ]
    if summary.avg_total_tokens is not None:
        lines.append(f"- 平均总 tokens：{summary.avg_total_tokens:.2f}")
    lines.append(f"- 失败分布：{summary.failure_type_distribution}")
    if summary.extra:
        lines.append(f"- 额外指标：{summary.extra}")
    return lines
