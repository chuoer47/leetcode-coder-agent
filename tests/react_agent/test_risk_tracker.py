from __future__ import annotations

import pytest

from react_agent.loop.risk_tracker import RiskTracker


def test_risk_tracker_initial_state() -> None:
    rt = RiskTracker()
    assert rt.protocol_errors == 0
    assert rt.tool_not_allowed == 0
    assert rt.tool_normalize_errors == 0
    assert rt.submission_attempts == 0
    assert rt.sandbox_degrade_events == 0


def test_risk_tracker_inc() -> None:
    rt = RiskTracker()
    rt.inc("protocol_errors")
    rt.inc("protocol_errors")
    rt.inc("submission_attempts", delta=3)
    assert rt.protocol_errors == 2
    assert rt.submission_attempts == 3


def test_risk_tracker_inc_unknown_key_raises() -> None:
    rt = RiskTracker()
    with pytest.raises(KeyError, match="未知的 risk metric"):
        rt.inc("nonexistent_metric")


def test_risk_tracker_to_dict() -> None:
    rt = RiskTracker()
    rt.inc("tool_not_allowed")
    d = rt.to_dict()
    assert d["tool_not_allowed"] == 1
    assert d["protocol_errors"] == 0
    assert set(d.keys()) == {
        "protocol_errors", "tool_not_allowed", "tool_normalize_errors",
        "submission_attempts", "sandbox_degrade_events",
    }
