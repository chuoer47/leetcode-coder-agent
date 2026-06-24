"""📈 Records — 运行记录与趋势。"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st


def main() -> None:
    st.title("📈 Records")
    st.caption("查看运行历史与分数趋势")

    tab_runs, tab_trend = st.tabs(["📋 运行记录", "📊 分数趋势"])

    with tab_runs:
        _runs_section()

    with tab_trend:
        _trend_section()


def _runs_section() -> None:
    limit = st.number_input("显示条数", min_value=1, max_value=100, value=20, key="runs_limit")

    if st.button("🔄 刷新", key="btn_refresh_runs"):
        st.rerun()

    try:
        from multi_agent.config import load_settings
        from multi_agent.io.storage import SQLiteStorage

        settings = load_settings()
        storage = SQLiteStorage(settings.db_path)
        runs = storage.list_recent_runs(limit=limit)

        if not runs:
            st.info("暂无运行记录")
            return

        rows = []
        for r in runs:
            rows.append({
                "运行 ID": r.get("run_id", ""),
                "题目": r.get("slug", ""),
                "标题": r.get("title", ""),
                "通过": f"{r.get('final_pass_count', 0)}/{r.get('total_tests', 0)}",
                "模型": r.get("model", ""),
                "Backend": r.get("backend", ""),
            })

        st.dataframe(rows, use_container_width=True, hide_index=True)

        # 展开详情
        selected = st.selectbox("查看运行详情", [r.get("run_id", "") for r in runs], key="run_detail")
        if selected:
            run = next((r for r in runs if r.get("run_id") == selected), None)
            if run:
                with st.expander("运行详情", expanded=True):
                    st.json(run)

    except Exception as e:
        st.warning(f"无法加载运行记录: {e}")


def _trend_section() -> None:
    limit = st.number_input("趋势窗口", min_value=5, max_value=200, value=30, key="trend_limit")

    try:
        from multi_agent.config import load_settings
        from multi_agent.io.storage import SQLiteStorage

        settings = load_settings()
        storage = SQLiteStorage(settings.db_path)
        trend = storage.list_score_trend(limit=limit)

        if not trend:
            st.info("暂无分数数据")
            return

        # 展示趋势表
        rows = []
        for t in trend:
            rows.append({
                "运行 ID": t.get("run_id", "")[:15] + "...",
                "题目": t.get("slug", ""),
                "胜者": t.get("winner_solver_id", ""),
                "总分": t.get("score_total", 0),
                "票数": t.get("vote_total", 0),
                "通过": f"{t.get('pass_count', 0)}/{t.get('total_tests', 0)}",
            })

        st.dataframe(rows, use_container_width=True, hide_index=True)

        # 分数趋势图
        scores = [float(t.get("score_total", 0)) for t in trend if t.get("score_total")]
        if scores:
            st.subheader("分数趋势")
            st.line_chart(scores)

    except Exception as e:
        st.warning(f"无法加载趋势数据: {e}")


if __name__ == "__main__":
    main()
