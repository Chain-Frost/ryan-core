"""Run the public dashboard report API with real spawned workers."""

import multiprocessing
import os
import subprocess
import sys
import time
from pathlib import Path

from ryan_core.functions.dashboard_workflow import WorkflowItemOutcome, run_dashboard_workflow_report
from ryan_core.functions.live_dashboard import LiveWorkflowDashboard, WorkflowStatus


def _worker(item: tuple[int, Path]) -> tuple[int, int]:
    value, release = item
    if value == 3:
        # The parent releases the first input only after receiving the second outcome.
        deadline = time.monotonic() + 15
        while not release.exists():
            if time.monotonic() >= deadline:
                message = "The second worker did not finish before the deadline"
                raise TimeoutError(message)
            time.sleep(0.01)
    if value == 0:
        message = "synthetic worker failure"
        raise ValueError(message)
    return value, os.getpid()


def _status(result: tuple[int, int]) -> WorkflowStatus:
    return "FAIL" if result[0] == 1 else "OK"


def _run_spawned_pool(tmp_path: Path) -> None:
    multiprocessing.set_start_method("spawn")
    values = [3, 0, 1, 2]
    release = tmp_path / "second-outcome-received"
    reported: list[WorkflowItemOutcome[tuple[int, int]]] = []
    dashboard = LiveWorkflowDashboard(title="Spawned pool", enabled=False)
    dashboard.set_tasks([str(value) for value in values])

    def record_outcome(outcome: WorkflowItemOutcome[tuple[int, int]]) -> None:
        reported.append(outcome)
        if outcome.index == 2:
            release.touch()

    report = run_dashboard_workflow_report(
        items=[(value, release) for value in values],
        process_item=_worker,
        dashboard=dashboard,
        pool_size=2,
        status_for_result=_status,
        detail_for_result=str,
        on_outcome=record_outcome,
        poll_interval=0.01,
    )

    assert [outcome.index for outcome in report.outcomes] == [1, 2, 3, 4]
    assert [outcome.status for outcome in report.outcomes] == ["OK", "FAIL", "FAIL", "OK"]
    assert [outcome.has_result for outcome in report.outcomes] == [True, False, True, True]
    assert [value for value, _ in report.results] == [3, 1, 2]
    assert all(pid != os.getpid() for _, pid in report.results)
    assert report.failures == (report.outcomes[1], report.outcomes[2])
    worker_error = report.outcomes[1].error
    assert isinstance(worker_error, ValueError)
    assert str(worker_error) == "synthetic worker failure"
    assert report.outcomes[2].error is None
    assert tuple(sorted(reported, key=lambda outcome: outcome.index)) == report.outcomes
    reported_indexes = [outcome.index for outcome in reported]
    assert reported_indexes.index(2) < reported_indexes.index(1)
    assert not multiprocessing.active_children()


def test_run_dashboard_workflow_report_spawned_pool(tmp_path: Path) -> None:
    # A script entry point is importable under spawn even with pytest's importlib mode.
    result = subprocess.run(  # noqa: S603 - launch this repository test script under the current interpreter
        [sys.executable, str(Path(__file__).absolute()), str(tmp_path)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr


if __name__ == "__main__":
    _run_spawned_pool(Path(sys.argv[1]))
