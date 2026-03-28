from __future__ import annotations

import random
import time
from dataclasses import replace
from pathlib import Path
from typing import Callable

from tool_executor import ToolExecutionService

from .model import OnlineSubmissionMetrics
from .utils import write_json


class SubmissionScheduler:
    def __init__(
        self,
        delay_seconds: float,
        jitter_seconds: float,
        *,
        rng: random.Random | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.delay_seconds = max(0.0, float(delay_seconds))
        self.jitter_seconds = max(0.0, float(jitter_seconds))
        self.rng = rng or random.Random()
        self.sleep_fn = sleep_fn
        self._last_submitted_at: float | None = None

    def wait_before_submit(self) -> float:
        if self._last_submitted_at is None:
            return 0.0
        required_gap = self.delay_seconds + self.rng.uniform(0.0, self.jitter_seconds)
        elapsed = time.monotonic() - self._last_submitted_at
        remaining = max(0.0, required_gap - elapsed)
        if remaining > 0:
            self.sleep_fn(remaining)
        return remaining

    def mark_submitted(self) -> None:
        self._last_submitted_at = time.monotonic()


def prepare_submit_and_poll(
    *,
    tool_service: ToolExecutionService,
    output_dir: Path,
    url_or_slug: str | None,
    timeout_seconds: float,
    poll_interval_seconds: float,
    max_polls: int,
    scheduler: SubmissionScheduler | None = None,
    artifact_path: Path | None = None,
) -> OnlineSubmissionMetrics:
    metrics = OnlineSubmissionMetrics()
    prepared: dict[str, object] = {}
    submitted: dict[str, object] = {}
    status_history: list[dict[str, object]] = []

    try:
        prepared = tool_service.prepare_submission(
            output_dir=output_dir,
            url_or_slug=url_or_slug,
            timeout_seconds=timeout_seconds,
        )
        metrics = replace(metrics, prepared=True, raw_prepare=prepared)
    except Exception as exc:
        metrics = replace(
            metrics,
            prepared=False,
            prepare_error_type=type(exc).__name__,
            prepare_error_message=str(exc),
        )
        _write_artifact(artifact_path, metrics)
        return metrics

    waited_seconds = scheduler.wait_before_submit() if scheduler is not None else 0.0

    try:
        submitted = tool_service.submit_solution(
            slug=str(prepared["slug"]),
            question_id=str(prepared["question_id"]),
            typed_code=str(prepared["typed_code"]),
            confirm=True,
            lang=str(prepared.get("lang", "python3") or "python3"),
            timeout_seconds=timeout_seconds,
        )
        if scheduler is not None:
            scheduler.mark_submitted()
        metrics = replace(
            metrics,
            attempted=True,
            waited_seconds=waited_seconds,
            submission_id=str(submitted.get("submission_id", "") or ""),
            raw_submit=submitted,
        )
    except Exception as exc:
        metrics = replace(
            metrics,
            attempted=False,
            waited_seconds=waited_seconds,
            submit_error_type=type(exc).__name__,
            submit_error_message=str(exc),
            raw_submit=submitted,
        )
        _write_artifact(artifact_path, metrics)
        return metrics

    poll_interval = max(0.2, float(poll_interval_seconds))
    limit = max(1, int(max_polls))
    final_status: dict[str, object] = {}
    poll_error_type = ""
    poll_error_message = ""
    for index in range(1, limit + 1):
        try:
            status = tool_service.check_submission_status(
                slug=str(prepared["slug"]),
                submission_id=str(submitted["submission_id"]),
                timeout_seconds=timeout_seconds,
            )
        except Exception as exc:
            poll_error_type = type(exc).__name__
            poll_error_message = str(exc)
            break
        status_history.append(status)
        final_status = status
        if bool(status.get("finished", False)):
            break
        if index < limit:
            time.sleep(poll_interval)

    accepted = _is_accepted(final_status)
    metrics = replace(
        metrics,
        poll_count=len(status_history),
        finished=bool(final_status.get("finished", False)),
        state=str(final_status.get("state", "") or ""),
        status_msg=str(final_status.get("status_msg", "") or ""),
        compare_result=str(final_status.get("compare_result", "") or ""),
        accepted=accepted,
        status_runtime=str(final_status.get("status_runtime", "") or ""),
        status_memory=str(final_status.get("status_memory", "") or ""),
        poll_error_type=poll_error_type,
        poll_error_message=poll_error_message,
        raw_status_history=status_history,
    )
    _write_artifact(artifact_path, metrics)
    return metrics


def _is_accepted(status: dict[str, object]) -> bool:
    status_msg = str(status.get("status_msg", "") or "").strip().lower()
    compare_result = str(status.get("compare_result", "") or "").strip()
    return status_msg in {"accepted", "accepted!", "通过"} or compare_result == "100.00%"


def _write_artifact(path: Path | None, metrics: OnlineSubmissionMetrics) -> None:
    if path is None:
        return
    write_json(path, metrics.to_dict())
