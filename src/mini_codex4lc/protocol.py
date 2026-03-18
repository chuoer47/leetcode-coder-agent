from __future__ import annotations

import ast
import json
from typing import Any

from .constants import SCHEMA_VERSION
from .errors import ProtocolParseError
from .model import ActionDecision

_SUPPORTED_SCHEMA_VERSIONS = {"v1", "v2"}
_STATE_NAMES = {"analyze", "implement", "base_test", "duel_generate", "duel_validate", "finalize"}


def _coerce_schema_version(payload: dict[str, Any]) -> str:
    version = str(payload.get("schema_version", SCHEMA_VERSION)).strip() or SCHEMA_VERSION
    if version not in _SUPPORTED_SCHEMA_VERSIONS:
        raise ProtocolParseError(
            f"Unsupported schema_version: {version!r}, expected one of {sorted(_SUPPORTED_SCHEMA_VERSIONS)!r}"
        )
    return version


def _normalize_code_text(raw: Any) -> str:
    text = str(raw or "")
    if not text.strip():
        return ""

    candidate = text.strip()

    if len(candidate) >= 2 and candidate[0] == candidate[-1] and candidate[0] in {'"', "'"}:
        try:
            parsed = json.loads(candidate) if candidate[0] == '"' else ast.literal_eval(candidate)
            if isinstance(parsed, str):
                candidate = parsed
        except Exception:
            pass

    if (
        "\n" not in candidate
        and "\r" not in candidate
        and ("\\n" in candidate or "\\r\\n" in candidate)
        and any(token in candidate for token in ("def ", "class ", "return ", "import ", "for ", "if "))
    ):
        try:
            decoded = bytes(candidate, "utf-8").decode("unicode_escape")
            if ("\n" in decoded or "\r" in decoded) and any(token in decoded for token in ("def ", "class ")):
                candidate = decoded
        except Exception:
            pass

    return candidate


def _coerce_action_type(payload: dict[str, Any]) -> str:
    raw = str(payload.get("action_type", "")).strip().lower()
    if raw in {"tool_call", "state_done", "final_answer"}:
        return raw
    if raw in _STATE_NAMES:
        return "state_done"

    tool_name = str(payload.get("tool_name", "")).strip()
    if tool_name:
        return "tool_call"

    final_code = _normalize_code_text(payload.get("final_code", ""))
    if final_code.strip():
        return "final_answer"

    if any(
        str(payload.get(key, "")).strip()
        for key in ("state_summary", "next_state", "candidate_code", "oracle_code", "approach")
    ):
        return "state_done"

    raise ProtocolParseError(f"非法 action_type: {raw!r}")


def parse_action_response(payload: dict[str, Any]) -> ActionDecision:
    if not isinstance(payload, dict):
        raise ProtocolParseError("ReAct 返回结果必须是 JSON object")
    _ = _coerce_schema_version(payload)

    action_type = _coerce_action_type(payload)

    thought = str(payload.get("thought", "")).strip()
    if not thought:
        thought = ""

    candidate_code = _normalize_code_text(payload.get("candidate_code", ""))
    oracle_code = _normalize_code_text(payload.get("oracle_code", ""))
    approach = str(payload.get("approach", "")).strip()
    time_complexity = str(payload.get("time_complexity", "")).strip()
    space_complexity = str(payload.get("space_complexity", "")).strip()

    if action_type == "tool_call":
        tool_name = str(payload.get("tool_name", "")).strip()
        if not tool_name:
            raise ProtocolParseError("tool_call 缺少 tool_name")
        tool_arguments = payload.get("tool_arguments", {})
        if not isinstance(tool_arguments, dict):
            raise ProtocolParseError("tool_call 的 tool_arguments 必须是对象")
        return ActionDecision(
            action_type="tool_call",
            thought=thought,
            tool_name=tool_name,
            tool_arguments=tool_arguments,
            state_summary="",
            next_state="",
            candidate_code=candidate_code,
            oracle_code=oracle_code,
            approach=approach,
            time_complexity=time_complexity,
            space_complexity=space_complexity,
            final_code="",
        )

    if action_type == "state_done":
        state_summary = str(payload.get("state_summary", "")).strip()
        if not state_summary:
            state_summary = "状态目标已完成。"
        next_state = str(payload.get("next_state", "")).strip().lower()
        return ActionDecision(
            action_type="state_done",
            thought=thought,
            tool_name="",
            tool_arguments={},
            state_summary=state_summary,
            next_state=next_state,
            candidate_code=candidate_code,
            oracle_code=oracle_code,
            approach=approach,
            time_complexity=time_complexity,
            space_complexity=space_complexity,
            final_code="",
        )

    final_code = _normalize_code_text(payload.get("final_code", ""))
    if not final_code.strip():
        if candidate_code.strip():
            final_code = candidate_code
        else:
            raise ProtocolParseError("final_answer 缺少 final_code")

    return ActionDecision(
        action_type="final_answer",
        thought=thought,
        tool_name="",
        tool_arguments={},
        state_summary=str(payload.get("state_summary", "")).strip(),
        next_state="",
        candidate_code=candidate_code,
        oracle_code=oracle_code,
        approach=approach,
        time_complexity=time_complexity,
        space_complexity=space_complexity,
        final_code=final_code,
    )
