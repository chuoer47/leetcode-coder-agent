"""📊 Benchmark — 基准测试对比。"""
from __future__ import annotations

import traceback
from pathlib import Path

import streamlit as st

from webui.components.forms import runtime_selector
from webui.components.results import benchmark_comparison_table, json_viewer


def main() -> None:
    st.title("📊 Benchmark")
    st.caption("Baseline vs Agent 基准测试对比")

    col1, col2 = st.columns(2)
    with col1:
        problem_path = st.text_input("题目路径", value="data/test/two-sum.json", key="bench_problem")
    with col2:
        experiment_id = st.text_input("实验 ID（可选）", key="bench_exp_id", help="留空自动生成")

    backend = st.selectbox("Backend", ["openai"], index=0, key="bench_backend")
    model = st.text_input("模型", value="qwen3-coder-next:latest", key="bench_model")

    col1, col2 = st.columns(2)
    with col1:
        btn_baseline = st.button("📏 运行 Baseline", use_container_width=True, key="btn_baseline")
    with col2:
        btn_benchmark = st.button("⚔️ 运行对比测试", type="primary", use_container_width=True, key="btn_benchmark")

    if btn_baseline:
        _run_baseline(problem_path, experiment_id, backend, model)

    if btn_benchmark:
        _run_benchmark(problem_path, experiment_id, backend, model)


def _run_baseline(problem_path, experiment_id, backend, model) -> None:
    from benchmark.config import load_settings as load_benchmark_settings
    from benchmark.suite import BenchmarkSuiteRunner

    with st.status("运行 Baseline...", expanded=True) as status:
        try:
            st.write("📦 加载配置...")
            settings = load_benchmark_settings(backend_override=backend, model_override=model)
            runner = BenchmarkSuiteRunner(settings=settings)

            st.write("⚡ 执行中...")
            record = runner.run_probe(Path(problem_path), mode="baseline", experiment_id=experiment_id or None)

            status.update(label="✅ Baseline 完成", state="complete")
            _display_record(record)
        except Exception as e:
            status.update(label="❌ 失败", state="error")
            st.error(f"Baseline 失败: {e}")
            st.exception(traceback.format_exc())


def _run_benchmark(problem_path, experiment_id, backend, model) -> None:
    from benchmark.config import load_settings as load_benchmark_settings
    from benchmark.suite import BenchmarkSuiteRunner

    with st.status("运行对比测试...", expanded=True) as status:
        try:
            st.write("📦 加载配置...")
            settings = load_benchmark_settings(backend_override=backend, model_override=model)
            runner = BenchmarkSuiteRunner(settings=settings)

            st.write("📏 运行 Baseline...")
            baseline = runner.run_probe(Path(problem_path), mode="baseline")

            st.write("🤖 运行 Agent...")
            agent = runner.run_probe(Path(problem_path), mode="agent")

            status.update(label="✅ 对比完成", state="complete")

            st.subheader("对比结果")
            benchmark_comparison_table([
                _record_to_dict(baseline),
                _record_to_dict(agent),
            ])

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Baseline**")
                _display_record(baseline)
            with col2:
                st.markdown("**Agent**")
                _display_record(agent)

        except Exception as e:
            status.update(label="❌ 失败", state="error")
            st.error(f"对比测试失败: {e}")
            st.exception(traceback.format_exc())


def _display_record(record) -> None:
    """展示 ExperimentRunRecord。"""
    local = record.local_eval
    st.metric("通过", f"{local.passed_tests}/{local.total_tests}")
    st.caption(f"模式: {record.mode} | 耗时: {record.wall_clock_ms / 1000:.1f}s")

    if record.online_submission and record.online_submission.submission_id:
        status = "✅ AC" if record.online_submission.accepted else record.online_submission.status_msg or "FAIL"
        st.caption(f"在线: {status}")


def _record_to_dict(record) -> dict:
    return {
        "mode": record.mode,
        "slug": record.slug,
        "local_eval": {
            "passed_tests": record.local_eval.passed_tests,
            "total_tests": record.local_eval.total_tests,
        },
        "wall_clock_ms": record.wall_clock_ms,
        "llm_metrics": {
            "calls": record.llm_metrics.calls,
        },
        "online_submission": {
            "accepted": record.online_submission.accepted if record.online_submission else False,
        },
    }


if __name__ == "__main__":
    main()
