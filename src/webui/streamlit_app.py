"""LeetCode Agent Lab — Streamlit Web Studio.

启动方式:
    streamlit run src/webui/streamlit_app.py --server.port 17890
"""
from __future__ import annotations

import sys
from pathlib import Path

# 将 src/ 加入 sys.path，使 webui / multi_agent / react_agent 等包可被导入
_src_dir = str(Path(__file__).resolve().parent.parent)
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

import streamlit as st


def main() -> None:
    st.set_page_config(
        page_title="LeetCode Agent Lab",
        page_icon="🧬",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.sidebar.title("🧬 LeetCode Agent Lab")
    st.sidebar.caption("LLM-powered LeetCode problem solver")
    st.sidebar.divider()

    st.sidebar.markdown(
        """
        **导航**
        - 🏠 Dashboard — 健康检查与概览
        - ▶️ Run — 运行题目解题
        - 🌐 LeetCode — 拉题与提交
        - 📊 Benchmark — 基准测试对比
        - 📈 Records — 运行记录与趋势
        - ⚙️ Config — 配置查看
        """
    )
    st.sidebar.divider()
    st.sidebar.caption("选择左侧页面开始")


if __name__ == "__main__":
    main()
