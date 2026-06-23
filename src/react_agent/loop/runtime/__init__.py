"""运行时工具：参数归一化、输出压缩、状态管理、文件 I/O。"""
from .compact import (  # noqa: F401
    compact_duel_result,
    compact_online_submission,
    compact_run_result,
    preview,
    summarize_tool_output,
)
from .io import (  # noqa: F401
    inject_gateway_runtime_context,
    placeholder_code,
    read_workspace_solution,
    workspace_solution_path,
    write_artifacts,
)
from .normalize import build_memory_query, normalize_tool_arguments  # noqa: F401
from .state import (  # noqa: F401
    apply_decision_state_updates,
    on_tool_success,
    prompt_working_state,
)
