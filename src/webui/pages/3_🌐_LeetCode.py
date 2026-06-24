"""🌐 LeetCode — 拉题与提交。"""
from __future__ import annotations

import traceback
from pathlib import Path

import streamlit as st

from webui.components.forms import leetcode_fetch_form, leetcode_submit_form, runtime_selector
from webui.components.results import code_viewer, json_viewer


def main() -> None:
    st.title("🌐 LeetCode")
    st.caption("拉取题目、运行解题、提交到 leetcode.cn")

    tab_fetch, tab_submit = st.tabs(["📥 拉题", "🚀 提交"])

    with tab_fetch:
        _fetch_section()

    with tab_submit:
        _submit_section()


def _fetch_section() -> None:
    runtime = runtime_selector(key="fetch_runtime")
    config = leetcode_fetch_form(key_prefix="fetch_")

    if st.button("📥 拉取题目", type="primary", key="btn_fetch"):
        url = config["url_or_slug"]
        if not url:
            st.error("请输入 URL 或 Slug")
            return

        with st.spinner("拉取中..."):
            try:
                _do_fetch(url, config, runtime)
            except Exception as e:
                st.error(f"拉取失败: {e}")
                st.exception(traceback.format_exc())


def _do_fetch(url, config, runtime) -> None:
    from tool_executor import ToolExecutionService

    if runtime == "multi-agent":
        from multi_agent.config import load_settings
        settings = load_settings()
    else:
        from react_agent import load_settings
        settings = load_settings()

    service = ToolExecutionService.from_config(settings=settings)
    result = service.fetch_leetcode_problem(
        url_or_slug=url,
        timeout_seconds=config["timeout_seconds"],
        refresh=config["refresh"],
    )

    st.success(f"✅ 拉取成功: {result.get('slug', 'unknown')}")

    with st.expander("题目信息", expanded=True):
        col1, col2 = st.columns(2)
        col1.write(f"**Slug**: {result.get('slug', '')}")
        col2.write(f"**函数名**: {result.get('function_name', '')}")

        constraints = result.get("constraints", [])
        if constraints:
            st.write("**约束**:")
            for c in constraints:
                st.write(f"- {c}")

    json_viewer(result)


def _submit_section() -> None:
    runtime = runtime_selector(key="submit_runtime")
    config = leetcode_submit_form(key_prefix="submit_")

    col1, col2 = st.columns(2)
    with col1:
        btn_prepare = st.button("📋 预览提交", key="btn_prepare")
    with col2:
        btn_auto = st.button("🚀 自动提交", type="primary", key="btn_auto_submit")

    if btn_prepare:
        output_dir = config["output_dir"]
        if not output_dir:
            st.error("请输入 Output 目录")
            return
        with st.spinner("准备提交..."):
            try:
                _do_prepare(output_dir, config, runtime)
            except Exception as e:
                st.error(f"准备失败: {e}")

    if btn_auto:
        output_dir = config["output_dir"]
        if not output_dir:
            st.error("请输入 Output 目录")
            return
        with st.spinner("提交中..."):
            try:
                _do_auto_submit(output_dir, config, runtime)
            except Exception as e:
                st.error(f"提交失败: {e}")
                st.exception(traceback.format_exc())


def _do_prepare(output_dir, config, runtime) -> None:
    from tool_executor import ToolExecutionService

    if runtime == "multi-agent":
        from multi_agent.config import load_settings
        settings = load_settings()
    else:
        from react_agent import load_settings
        settings = load_settings()

    service = ToolExecutionService.from_config(settings=settings)
    result = service.prepare_submission(
        output_dir=Path(output_dir),
        url_or_slug=config["url_or_slug"] or None,
        lang=config["lang"],
    )

    st.success("✅ 准备完成")
    if "typed_code" in result:
        code_viewer(result["typed_code"])
    json_viewer(result)


def _do_auto_submit(output_dir, config, runtime) -> None:
    from tool_executor import ToolExecutionService

    if runtime == "multi-agent":
        from multi_agent.config import load_settings
        settings = load_settings()
    else:
        from react_agent import load_settings
        settings = load_settings()

    service = ToolExecutionService.from_config(settings=settings)
    result = service.workspace_leetcode_submit(
        url_or_slug=config["url_or_slug"] or None,
        lang=config["lang"],
        poll_interval_seconds=config["poll_interval_seconds"],
        max_polls=config["max_polls"],
    )

    accepted = result.get("accepted", False)
    status_msg = result.get("status_msg", "")

    if accepted:
        st.success(f"✅ Accepted! (ID: {result.get('submission_id', '-')})")
    elif status_msg:
        st.warning(f"状态: {status_msg}")
    else:
        st.info("提交已发送，请查看结果")

    json_viewer(result)


if __name__ == "__main__":
    main()
