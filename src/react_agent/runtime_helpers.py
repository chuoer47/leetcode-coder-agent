"""兼容性 re-export — 实现已拆分到 runtime_normalize / runtime_compact / runtime_state。"""
from __future__ import annotations

from .runtime_compact import (  # noqa: F401
    compact_duel_result,
    compact_online_submission,
    compact_run_result,
    preview,
    summarize_tool_output,
)
from .runtime_normalize import build_memory_query, normalize_tool_arguments  # noqa: F401
from .runtime_state import (  # noqa: F401
    apply_decision_state_updates,
    on_tool_success,
    prompt_working_state,
)
