"""🏠 Dashboard — 健康检查与概览。"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st


def main() -> None:
    st.title("🏠 Dashboard")
    st.caption("LeetCode Agent Lab 运行概览")

    # 健康检查
    st.subheader("系统状态")
    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("**Multi-Agent**")
            try:
                from multi_agent.config import load_settings
                settings = load_settings()
                st.success(f"✅ 已配置 — 模型: {settings.model}")
            except Exception as e:
                st.error(f"❌ 配置错误: {e}")

    with col2:
        with st.container(border=True):
            st.markdown("**React-Agent**")
            try:
                from react_agent import load_settings
                settings = load_settings()
                st.success(f"✅ 已配置 — 模型: {settings.model}")
            except Exception as e:
                st.error(f"❌ 配置错误: {e}")

    # 最近运行
    st.subheader("最近运行")
    try:
        from multi_agent.config import load_settings
        from multi_agent.io.storage import SQLiteStorage
        settings = load_settings()
        storage = SQLiteStorage(settings.db_path)
        runs = storage.list_runs(limit=5)

        if runs:
            rows = []
            for r in runs:
                rows.append({
                    "运行 ID": r.get("run_id", "")[:20] + "...",
                    "题目": r.get("slug", ""),
                    "通过": f"{r.get('final_pass_count', 0)}/{r.get('total_tests', 0)}",
                    "模型": r.get("model", ""),
                })
            st.dataframe(rows, use_container_width=True)
        else:
            st.info("暂无运行记录")
    except Exception as e:
        st.warning(f"无法加载运行记录: {e}")

    # 快速入口
    st.subheader("快速入口")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.page_link("pages/2_▶️_Run.py", label="▶️ 运行题目", icon="▶️")
    with col2:
        st.page_link("pages/3_🌐_LeetCode.py", label="🌐 LeetCode", icon="🌐")
    with col3:
        st.page_link("pages/4_📊_Benchmark.py", label="📊 Benchmark", icon="📊")


if __name__ == "__main__":
    main()
