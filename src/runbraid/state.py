from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from runbraid.checks import all_checks_passed, format_failures
from runbraid.models import CheckResult
from runbraid.providers.base import ProviderResult


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class StepRecord:
    iteration: int
    step_name: str
    provider_status: str
    provider_message: str
    provider_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class CheckRun:
    iteration: int
    results: list[CheckResult]


@dataclass
class RunState:
    loop_name: str
    run_id: str = field(default_factory=lambda: uuid4().hex)
    iteration: int = 0
    status: str = "running"
    reason: str = ""
    started_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    finished_at: datetime | None = None
    step_records: list[StepRecord] = field(default_factory=list)
    check_runs: list[CheckRun] = field(default_factory=list)
    last_check_results: list[CheckResult] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    report_path: Path | None = None
    json_report_path: Path | None = None
    checkpoint_path: Path | None = None
    resumed: bool = False
    resumed_from: Path | None = None

    def start_iteration(self) -> None:
        self.iteration += 1
        self.touch()

    def record_provider_result(self, step_name: str, result: ProviderResult) -> None:
        self.step_records.append(
            StepRecord(
                iteration=self.iteration,
                step_name=step_name,
                provider_status=result.status,
                provider_message=result.message,
                provider_metadata=dict(result.metadata),
            )
        )
        self.touch()

    def record_check_results(self, results: list[CheckResult]) -> None:
        self.last_check_results = results
        self.check_runs.append(CheckRun(iteration=self.iteration, results=results))
        self.failures = format_failures(results)
        self.touch()

    def checks_passed(self) -> bool:
        return all_checks_passed(self.last_check_results)

    def finish(self, status: str, reason: str) -> None:
        self.status = status
        self.reason = reason
        self.finished_at = utc_now()
        self.touch()

    def touch(self) -> None:
        self.updated_at = utc_now()

    @property
    def duration_seconds(self) -> float:
        ended_at = self.finished_at or utc_now()
        return max(0.0, (ended_at - self.started_at).total_seconds())
