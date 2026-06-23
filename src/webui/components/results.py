"""结果展示组件。"""
from __future__ import annotations

from typing import Any

import streamlit as st


def run_summary_card(summary: dict[str, Any]) -> None:
    """运行结果摘要卡片。"""
    slug = summary.get("slug", "unknown")
    title = summary.get("title", "")
    passed = summary.get("final_passed", False)
    pass_count = summary.get("final_pass_count", 0)
    total = summary.get("total_tests", 0)
    stopped = summary.get("stopped_reason", "")

    # 状态指示
    if passed:
        st.success(f"✅ **{slug}** — 全部通过 ({pass_count}/{total})")
    else:
        st.error(f"❌ **{slug}** — 未通过 ({pass_count}/{total})")

    if title:
        st.caption(f"题目: {title}")

    # 详细指标
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("通过", f"{pass_count}/{total}")
    col2.metric("步数", summary.get("steps_taken", "-"))
    col3.metric("工具调用", summary.get("tool_calls", "-"))
    col4.metric("停止原因", stopped)

    # 在线提交
    if summary.get("online_attempted"):
        online_status = "✅ AC" if summary.get("online_accepted") else summary.get("online_status_msg", "FAIL")
        st.info(f"在线提交: {online_status} (ID: {summary.get('online_submission_id', '-')})")


def scorecard_table(scorecard: dict[str, Any]) -> None:
    """评分卡展示。"""
    if not scorecard:
        return
    st.markdown("**评分卡**")
    cols = st.columns(5)
    cols[0].metric("总分", f"{scorecard.get('total', 0):.1f}")
    cols[1].metric("正确性", f"{scorecard.get('correctness', 0):.1f}")
    cols[2].metric("效率", f"{scorecard.get('efficiency', 0):.1f}")
    cols[3].metric("健壮性", f"{scorecard.get('robustness', 0):.1f}")
    cols[4].metric("可读性", f"{scorecard.get('readability', 0):.1f}")

    tags = scorecard.get("mistake_tags", [])
    if tags:
        st.caption("标签: " + " · ".join(tags))


def code_viewer(code: str, language: str = "python") -> None:
    """代码展示区。"""
    st.code(code, language=language, line_numbers=True)


def json_viewer(data: Any, *, expanded: bool = False) -> None:
    """JSON 结果展示（折叠式）。"""
    with st.expander("📋 详细 JSON", expanded=expanded):
        st.json(data)


def error_display(error_type: str, message: str) -> None:
    """错误展示。"""
    st.error(f"**{error_type}**: {message}")


def benchmark_comparison_table(records: list[dict[str, Any]]) -> None:
    """Baseline vs Agent 对比表格。"""
    if not records:
        st.info("暂无对比数据")
        return

    rows = []
    for r in records:
        rows.append({
            "模式": r.get("mode", ""),
            "Slug": r.get("slug", ""),
            "通过": f"{r.get('local_eval', {}).get('passed_tests', 0)}/{r.get('local_eval', {}).get('total_tests', 0)}",
            "耗时(s)": f"{r.get('wall_clock_ms', 0) / 1000:.1f}",
            "LLM调用": r.get("llm_metrics", {}).get("calls", 0),
            "在线": "✅" if r.get("online_submission", {}).get("accepted") else "❌",
        })
    st.dataframe(rows, use_container_width=True)
