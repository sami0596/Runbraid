from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from runbraid.models import CheckResult, LoopDefinition
from runbraid.state import CheckRun, RunState, StepRecord, utc_now

CHECKPOINT_FORMAT = 1


class CheckpointError(ValueError):
    pass


def default_checkpoint_path(cwd: str | Path, run_id: str) -> Path:
    return Path(cwd) / ".runbraid" / "checkpoints" / f"{run_id}.json"


def save_checkpoint(
    loop: LoopDefinition,
    state: RunState,
    loop_file: str | Path,
    cwd: str | Path,
    path: str | Path,
) -> Path:
    checkpoint_path = Path(path)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    state.checkpoint_path = checkpoint_path
    state.touch()
    checkpoint_path.write_text(
        json.dumps(_checkpoint_data(loop, state, loop_file, cwd), indent=2) + "\n",
        encoding="utf-8",
    )
    return checkpoint_path


def load_checkpoint(path: str | Path) -> dict[str, Any]:
    checkpoint_path = Path(path)
    try:
        data = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise CheckpointError(f"Could not read checkpoint: {checkpoint_path}") from exc
    except json.JSONDecodeError as exc:
        raise CheckpointError(f"Invalid checkpoint JSON: {checkpoint_path}") from exc
    if not isinstance(data, dict):
        raise CheckpointError("Checkpoint must contain a JSON object")
    return data


def validate_checkpoint(loop: LoopDefinition, data: dict[str, Any]) -> None:
    if data.get("loop_name") != loop.name:
        raise CheckpointError("Checkpoint loop_name does not match loop")
    if data.get("provider") != loop.provider:
        raise CheckpointError("Checkpoint provider does not match provider")


def state_from_checkpoint(data: dict[str, Any], checkpoint_path: str | Path) -> RunState:
    status = _string(data, "status", "running")
    updated_at = _datetime(data.get("updated_at")) or utc_now()
    state = RunState(
        loop_name=_string(data, "loop_name"),
        run_id=_string(data, "run_id"),
        iteration=_integer(data, "current_iteration"),
        status=status,
        reason=_string(data, "failure_reason", ""),
        started_at=_datetime(data.get("started_at")) or utc_now(),
        updated_at=updated_at,
        finished_at=updated_at if status != "running" else None,
    )
    state.step_records = [_step_record(item) for item in data.get("completed_steps", [])]
    state.check_runs = [_check_run(item) for item in data.get("check_results", [])]
    if state.check_runs:
        state.last_check_results = state.check_runs[-1].results
        from runbraid.checks import format_failures

        state.failures = format_failures(state.last_check_results)
    state.checkpoint_path = Path(checkpoint_path)
    state.resumed = True
    state.resumed_from = Path(checkpoint_path)
    return state


def _checkpoint_data(
    loop: LoopDefinition,
    state: RunState,
    loop_file: str | Path,
    cwd: str | Path,
) -> dict[str, Any]:
    return {
        "checkpoint_format": CHECKPOINT_FORMAT,
        "run_id": state.run_id,
        "loop_name": loop.name,
        "loop_file_path": str(Path(loop_file)),
        "cwd": str(Path(cwd)),
        "provider": loop.provider,
        "current_iteration": state.iteration,
        "completed_steps": [_step_to_dict(record) for record in state.step_records],
        "check_results": [_check_run_to_dict(check_run) for check_run in state.check_runs],
        "status": state.status,
        "started_at": state.started_at.isoformat(),
        "updated_at": state.updated_at.isoformat(),
        "failure_reason": state.reason,
    }


def _step_to_dict(record: StepRecord) -> dict[str, Any]:
    return {
        "iteration": record.iteration,
        "step_name": record.step_name,
        "provider_status": record.provider_status,
        "provider_message": record.provider_message,
        "provider_metadata": record.provider_metadata,
    }


def _check_run_to_dict(check_run: CheckRun) -> dict[str, Any]:
    return {
        "iteration": check_run.iteration,
        "results": [_check_result_to_dict(result) for result in check_run.results],
    }


def _check_result_to_dict(result: CheckResult) -> dict[str, Any]:
    return {
        "name": result.name,
        "command": result.command,
        "exit_code": result.exit_code,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "duration_seconds": result.duration_seconds,
        "skipped": result.skipped,
        "policy_allowed": result.policy_allowed,
        "policy_reason": result.policy_reason,
        "policy_warning": result.policy_warning,
    }


def _step_record(item: dict[str, Any]) -> StepRecord:
    return StepRecord(
        iteration=int(item["iteration"]),
        step_name=str(item["step_name"]),
        provider_status=str(item.get("provider_status", "")),
        provider_message=str(item.get("provider_message", "")),
        provider_metadata=dict(item.get("provider_metadata", {})),
    )


def _check_run(item: dict[str, Any]) -> CheckRun:
    return CheckRun(
        iteration=int(item["iteration"]),
        results=[_check_result(result) for result in item.get("results", [])],
    )


def _check_result(item: dict[str, Any]) -> CheckResult:
    return CheckResult(
        name=str(item["name"]),
        command=str(item["command"]),
        exit_code=int(item["exit_code"]),
        stdout=str(item.get("stdout", "")),
        stderr=str(item.get("stderr", "")),
        duration_seconds=float(item.get("duration_seconds", 0.0)),
        skipped=bool(item.get("skipped", False)),
        policy_allowed=bool(item.get("policy_allowed", True)),
        policy_reason=str(item.get("policy_reason", "allowed by default")),
        policy_warning=str(item.get("policy_warning", "")),
    )


def _string(data: dict[str, Any], key: str, default: str | None = None) -> str:
    value = data.get(key, default)
    if not isinstance(value, str):
        raise CheckpointError(f"Checkpoint field '{key}' must be a string")
    return value


def _integer(data: dict[str, Any], key: str) -> int:
    value = data.get(key)
    if not isinstance(value, int):
        raise CheckpointError(f"Checkpoint field '{key}' must be an integer")
    return value


def _datetime(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
