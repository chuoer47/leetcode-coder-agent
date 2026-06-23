"""⚙️ Config — 配置查看。"""
from __future__ import annotations

import os

import streamlit as st


def main() -> None:
    st.title("⚙️ 配置")
    st.caption("查看当前环境配置（敏感信息已脱敏）")

    tab_ma, tab_ra = st.tabs(["Multi-Agent", "React-Agent"])

    with tab_ma:
        _show_multi_agent_config()

    with tab_ra:
        _show_react_agent_config()


def _show_multi_agent_config() -> None:
    try:
        from multi_agent.config import load_settings
        settings = load_settings()

        col1, col2 = st.columns(2)
        with col1:
            st.text_input("Backend", value=settings.backend, disabled=True, key="ma_backend")
            st.text_input("Model", value=settings.model, disabled=True, key="ma_model")
            st.text_input("Base URL", value=settings.base_url, disabled=True, key="ma_base_url")
        with col2:
            st.text_input("API Key", value=_mask(settings.api_key), disabled=True, key="ma_api_key")
            st.text_input("Data Dir", value=str(settings.data_dir), disabled=True, key="ma_data_dir")
            st.text_input("DB Path", value=str(settings.db_path), disabled=True, key="ma_db_path")

        with st.expander("Solver 配置"):
            st.write(f"**Profiles**: {settings.solver_profiles}")
            st.write(f"**Max Workers**: {settings.max_solver_workers}")
            st.write(f"**Serial LLM**: {settings.serial_llm_calls}")

        with st.expander("RAG 配置"):
            st.write(f"**Enable RAG**: {settings.enable_rag}")
            st.write(f"**RAG Top K**: {settings.rag_top_k}")

        with st.expander("评分配置"):
            st.write(f"**Enable Score Agent**: {settings.enable_score_agent}")
            st.write(f"**Score Fusion Alpha**: {settings.score_fusion_alpha}")

    except Exception as e:
        st.error(f"加载配置失败: {e}")


def _show_react_agent_config() -> None:
    try:
        from react_agent import load_settings
        settings = load_settings()

        col1, col2 = st.columns(2)
        with col1:
            st.text_input("Backend", value=settings.backend, disabled=True, key="ra_backend")
            st.text_input("Model", value=settings.model, disabled=True, key="ra_model")
            st.text_input("Base URL", value=settings.base_url, disabled=True, key="ra_base_url")
        with col2:
            st.text_input("API Key", value=_mask(settings.api_key), disabled=True, key="ra_api_key")
            st.text_input("Data Dir", value=str(settings.data_dir), disabled=True, key="ra_data_dir")
            st.text_input("DB Path", value=str(settings.db_path), disabled=True, key="ra_db_path")

        with st.expander("ReAct 循环配置"):
            st.write(f"**Max Steps**: {settings.react_agent_max_steps}")
            st.write(f"**Max Tool Errors**: {settings.react_agent_max_tool_errors}")
            st.write(f"**Observation Window**: {settings.react_agent_observation_window}")

    except Exception as e:
        st.error(f"加载配置失败: {e}")


def _mask(value: str) -> str:
    """脱敏显示敏感值。"""
    if not value or len(value) <= 8:
        return "****"
    return value[:4] + "..." + value[-4:]


if __name__ == "__main__":
    main()
