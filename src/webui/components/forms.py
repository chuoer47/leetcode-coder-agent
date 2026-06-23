"""表单组件：运行配置、提交配置。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st


def runtime_selector(key: str = "runtime") -> str:
    """选择运行时：multi-agent / react-agent。"""
    return st.radio(
        "运行时",
        options=["react-agent", "multi-agent"],
        horizontal=True,
        key=key,
        label_visibility="collapsed",
    )


def run_config_form(runtime: str, *, key_prefix: str = "") -> dict[str, Any]:
    """运行配置表单，返回参数 dict。"""
    col1, col2 = st.columns(2)

    with col1:
        problem_path = st.text_input(
            "题目路径",
            value="data/test/two-sum.json",
            key=f"{key_prefix}problem_path",
            help="本地题目 JSON 文件路径",
        )
        backend = st.selectbox(
            "Backend",
            options=["openai"],
            index=0,
            key=f"{key_prefix}backend",
        )

    with col2:
        model = st.text_input(
            "模型",
            value="qwen3-coder-next:latest",
            key=f"{key_prefix}model",
        )
        debug = st.checkbox("Debug 模式", key=f"{key_prefix}debug")

    with st.expander("高级参数"):
        if runtime == "multi-agent":
            profiles = st.text_input(
                "Solver Profiles",
                value="baseline",
                key=f"{key_prefix}profiles",
                help="逗号分隔的 solver 配置",
            )
            max_test_rounds = st.number_input(
                "最大测试轮数", min_value=0, max_value=10, value=1,
                key=f"{key_prefix}max_test_rounds",
            )
            rag_top_k = st.number_input(
                "RAG Top K", min_value=0, max_value=20, value=3,
                key=f"{key_prefix}rag_top_k",
            )
            return {
                "problem_path": problem_path,
                "backend": backend,
                "model": model,
                "debug": debug,
                "profiles": [p.strip() for p in profiles.split(",") if p.strip()],
                "max_test_rounds": max_test_rounds,
                "rag_top_k": rag_top_k,
            }
        else:
            max_steps = st.number_input(
                "最大步数", min_value=1, max_value=50, value=12,
                key=f"{key_prefix}max_steps",
            )
            max_tool_errors = st.number_input(
                "最大工具错误", min_value=1, max_value=20, value=3,
                key=f"{key_prefix}max_tool_errors",
            )
            return {
                "problem_path": problem_path,
                "backend": backend,
                "model": model,
                "debug": debug,
                "max_steps": max_steps,
                "max_tool_errors": max_tool_errors,
            }


def leetcode_fetch_form(*, key_prefix: str = "") -> dict[str, Any]:
    """LeetCode 拉题表单。"""
    url = st.text_input(
        "LeetCode URL 或 Slug",
        placeholder="https://leetcode.cn/problems/two-sum/ 或 two-sum",
        key=f"{key_prefix}fetch_url",
    )
    col1, col2 = st.columns(2)
    with col1:
        timeout = st.number_input("超时(秒)", min_value=5, max_value=120, value=30, key=f"{key_prefix}fetch_timeout")
    with col2:
        refresh = st.checkbox("忽略缓存", key=f"{key_prefix}fetch_refresh")

    return {"url_or_slug": url, "timeout_seconds": timeout, "refresh": refresh}


def leetcode_submit_form(*, key_prefix: str = "") -> dict[str, Any]:
    """LeetCode 提交表单。"""
    output_dir = st.text_input("Output 目录", key=f"{key_prefix}submit_dir")
    col1, col2 = st.columns(2)
    with col1:
        url_or_slug = st.text_input("题目 Slug（可选）", key=f"{key_prefix}submit_slug")
    with col2:
        lang = st.selectbox("语言", ["python3"], index=0, key=f"{key_prefix}submit_lang")

    with st.expander("提交参数"):
        poll_interval = st.number_input("轮询间隔(秒)", min_value=0.5, max_value=10.0, value=2.0, step=0.5, key=f"{key_prefix}poll_interval")
        max_polls = st.number_input("最大轮询次数", min_value=1, max_value=100, value=30, key=f"{key_prefix}max_polls")

    return {
        "output_dir": output_dir,
        "url_or_slug": url_or_slug,
        "lang": lang,
        "poll_interval_seconds": poll_interval,
        "max_polls": max_polls,
    }
