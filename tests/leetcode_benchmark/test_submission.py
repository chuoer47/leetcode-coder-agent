from __future__ import annotations

from pathlib import Path

from leetcode_benchmark.submission import SubmissionScheduler, prepare_submit_and_poll


class _FakeToolService:
    def __init__(self):
        self.calls: list[tuple[str, dict]] = []
        self.poll_count = 0

    def prepare_submission(self, **kwargs):
        self.calls.append(("prepare_submission", kwargs))
        return {
            "slug": "two-sum",
            "question_id": "1",
            "typed_code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]\n",
            "lang": "python3",
        }

    def submit_solution(self, **kwargs):
        self.calls.append(("submit_solution", kwargs))
        return {"submission_id": "123"}

    def check_submission_status(self, **kwargs):
        self.calls.append(("check_submission_status", kwargs))
        self.poll_count += 1
        if self.poll_count == 1:
            return {"state": "PENDING", "status_msg": "", "finished": False}
        return {
            "state": "SUCCESS",
            "status_msg": "Accepted",
            "compare_result": "100.00%",
            "status_runtime": "1 ms",
            "status_memory": "10 MB",
            "finished": True,
        }


def test_submission_scheduler_respects_gap(monkeypatch) -> None:
    sleeps: list[float] = []
    scheduler = SubmissionScheduler(delay_seconds=30.0, jitter_seconds=30.0, sleep_fn=sleeps.append)

    times = iter([100.0, 120.0])
    monkeypatch.setattr("leetcode_benchmark.submission.time.monotonic", lambda: next(times))
    monkeypatch.setattr(scheduler.rng, "uniform", lambda a, b: 10.0)

    scheduler.mark_submitted()
    waited = scheduler.wait_before_submit()

    assert round(waited, 2) == 20.0
    assert sleeps == [20.0]


def test_prepare_submit_and_poll_writes_artifact(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("leetcode_benchmark.submission.time.sleep", lambda _: None)
    service = _FakeToolService()
    artifact = tmp_path / "online_submission.json"

    metrics = prepare_submit_and_poll(
        tool_service=service,
        output_dir=tmp_path,
        url_or_slug="two-sum",
        timeout_seconds=10.0,
        poll_interval_seconds=0.2,
        max_polls=3,
        scheduler=None,
        artifact_path=artifact,
    )

    assert metrics.prepared is True
    assert metrics.attempted is True
    assert metrics.finished is True
    assert metrics.accepted is True
    assert metrics.submission_id == "123"
    assert artifact.exists()
