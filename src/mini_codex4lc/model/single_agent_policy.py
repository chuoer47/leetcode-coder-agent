from __future__ import annotations

from dataclasses import dataclass

from ..constants import (
    DEFAULT_MAX_STEPS,
    DEFAULT_MAX_TOOL_ERRORS,
    DEFAULT_MEMORY_TOP_K,
    DEFAULT_OBSERVATION_PREVIEW_CHARS,
    DEFAULT_OBSERVATION_WINDOW,
)


@dataclass(frozen=True)
class SingleAgentPolicy:
    max_steps: int = DEFAULT_MAX_STEPS
    max_tool_errors: int = DEFAULT_MAX_TOOL_ERRORS
    observation_window: int = DEFAULT_OBSERVATION_WINDOW
    observation_preview_chars: int = DEFAULT_OBSERVATION_PREVIEW_CHARS
    enable_memory_retrieval: bool = True
    memory_top_k: int = DEFAULT_MEMORY_TOP_K
    enable_duel: bool = True
    state_max_turns: int = 3
    max_base_repair_rounds: int = 2
    max_duel_repair_rounds: int = 2
    duel_top_k: int = 5
    duel_max_cases: int = 128

    @classmethod
    def from_settings(cls, settings) -> "SingleAgentPolicy":
        def _val(*keys: str, default):
            for key in keys:
                if hasattr(settings, key):
                    return getattr(settings, key)
            return default

        return cls(
            max_steps=max(
                1,
                int(
                    _val(
                        "mini_codex4lc_max_steps",
                        "single_agent_max_steps",
                        default=DEFAULT_MAX_STEPS,
                    )
                ),
            ),
            max_tool_errors=max(
                0,
                int(
                    _val(
                        "mini_codex4lc_max_tool_errors",
                        "single_agent_max_tool_errors",
                        default=DEFAULT_MAX_TOOL_ERRORS,
                    )
                ),
            ),
            observation_window=max(
                1,
                int(
                    _val(
                        "mini_codex4lc_observation_window",
                        "single_agent_observation_window",
                        default=DEFAULT_OBSERVATION_WINDOW,
                    )
                ),
            ),
            observation_preview_chars=max(
                80,
                int(
                    _val(
                        "mini_codex4lc_observation_preview_chars",
                        "single_agent_observation_preview_chars",
                        default=DEFAULT_OBSERVATION_PREVIEW_CHARS,
                    )
                ),
            ),
            enable_memory_retrieval=bool(
                _val(
                    "mini_codex4lc_enable_memory_retrieval",
                    "enable_rag",
                    default=True,
                )
            ),
            memory_top_k=max(
                1,
                int(
                    _val(
                        "mini_codex4lc_memory_top_k",
                        "rag_top_k",
                        default=DEFAULT_MEMORY_TOP_K,
                    )
                ),
            ),
            enable_duel=bool(
                _val(
                    "mini_codex4lc_enable_duel",
                    default=True,
                )
            ),
            state_max_turns=max(
                1,
                int(
                    _val(
                        "mini_codex4lc_state_max_turns",
                        default=3,
                    )
                ),
            ),
            max_base_repair_rounds=max(
                0,
                int(
                    _val(
                        "mini_codex4lc_max_base_repair_rounds",
                        default=2,
                    )
                ),
            ),
            max_duel_repair_rounds=max(
                0,
                int(
                    _val(
                        "mini_codex4lc_max_duel_repair_rounds",
                        default=2,
                    )
                ),
            ),
            duel_top_k=max(
                1,
                int(
                    _val(
                        "mini_codex4lc_duel_top_k",
                        default=5,
                    )
                ),
            ),
            duel_max_cases=max(
                1,
                int(
                    _val(
                        "mini_codex4lc_duel_max_cases",
                        default=128,
                    )
                ),
            ),
        )
