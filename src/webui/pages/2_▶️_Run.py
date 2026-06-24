"""▶️ Run — 运行题目解题。"""
from __future__ import annotations

import traceback
from pathlib import Path

import streamlit as st

from webui.components.forms import run_config_form, runtime_selector
from webui.components.results import code_viewer, json_viewer, run_summary_card


def main() -> None:
    st.title("▶️ 运行题目")
    st.caption("选择运行时，配置参数，运行 LeetCode 题目解题")

    runtime = runtime_selector()
    config = run_config_form(runtime, key_prefix="run_")

    if st.button("🚀 开始运行", type="primary", use_container_width=True):
        problem_path = config.pop("problem_path")
        backend = config.pop("backend")
        model = config.pop("model")
        debug = config.pop("debug")

        if not problem_path:
            st.error("请输入题目路径")
            return

        with st.status("运行中...", expanded=True) as status:
            try:
                if runtime == "multi-agent":
                    _run_multi_agent(problem_path, backend, model, debug, config, status)
                else:
                    _run_react_agent(problem_path, backend, model, debug, config, status)
            except Exception as e:
                status.update(label="❌ 运行失败", state="error")
                st.error(f"运行失败: {e}")
                st.exception(traceback.format_exc())


def _run_multi_agent(problem_path, backend, model, debug, config, status) -> None:
    from multi_agent.config import load_settings
    from multi_agent.orchestrator import MultiAgentOrchestrator

    st.write("📦 加载配置...")
    settings = load_settings(backend_override=backend, model_override=model)
    if debug:
        settings.log_level = "DEBUG"

    profiles = config.get("profiles", ["baseline"])
    settings.solver_profiles = profiles
    settings.max_test_rounds = config.get("max_test_rounds", 1)
    settings.rag_top_k = config.get("rag_top_k", 3)

    st.write(f"🤖 启动 Multi-Agent (profiles={profiles})...")
    orchestrator = MultiAgentOrchestrator(settings)

    st.write("⚡ 执行中...")
    summary = orchestrator.run_problem(Path(problem_path))

    status.update(label="✅ 运行完成", state="complete")
    run_summary_card({
        "slug": summary.slug,
        "title": summary.title,
        "final_passed": summary.final_passed,
        "final_pass_count": summary.final_pass_count,
        "total_tests": summary.total_tests,
        "steps_taken": "-",
        "tool_calls": "-",
        "stopped_reason": "-",
    })

    # 读取 solution
    solution_path = Path(summary.output_dir) / "solution.py"
    if solution_path.exists():
        code_viewer(solution_path.read_text(encoding="utf-8"))

    json_viewer({
        "run_id": summary.run_id,
        "output_dir": summary.output_dir,
        "winner_solver_id": summary.winner_solver_id,
        "candidates_count": summary.candidates_count,
        "winner_vote_total": summary.winner_vote_total,
    })


def _run_react_agent(problem_path, backend, model, debug, config, status) -> None:
    from react_agent import ReactAgentRunner, SingleAgentPolicy, load_settings

    st.write("📦 加载配置...")
    settings = load_settings(backend_override=backend, model_override=model)
    if debug:
        settings.log_level = "DEBUG"
        settings.log_prompt_mode = "preview"
        settings.log_code_mode = "preview"

    policy = SingleAgentPolicy(
        max_steps=config.get("max_steps", 12),
        max_tool_errors=config.get("max_tool_errors", 3),
    )

    st.write(f"🤖 启动 React-Agent (max_steps={policy.max_steps})...")
    runner = ReactAgentRunner(settings=settings, policy=policy)

    st.write("⚡ 执行中...")
    summary = runner.run_problem(Path(problem_path))

    status.update(label="✅ 运行完成", state="complete")
    run_summary_card({
        "slug": summary.slug,
        "title": summary.title,
        "final_passed": summary.final_passed,
        "final_pass_count": summary.final_pass_count,
        "total_tests": summary.total_tests,
        "steps_taken": summary.steps_taken,
        "tool_calls": summary.tool_calls,
        "stopped_reason": summary.stopped_reason,
        "online_attempted": summary.online_attempted,
        "online_accepted": summary.online_accepted,
        "online_status_msg": summary.online_status_msg,
        "online_submission_id": summary.online_submission_id,
    })

    # 读取 solution
    solution_path = Path(summary.output_dir) / "solution.py"
    if solution_path.exists():
        code_viewer(solution_path.read_text(encoding="utf-8"))

    json_viewer({
        "run_id": summary.run_id,
        "output_dir": summary.output_dir,
        "risk_metrics": summary.risk_metrics,
    })


if __name__ == "__main__":
    main()
