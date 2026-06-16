from __future__ import annotations

import json
from pathlib import Path

from runbraid.models import CheckResult, LoopDefinition
from runbraid.state import RunState


def write_report(loop: LoopDefinition, state: RunState, path: str | Path | None = None) -> Path:
    report_path = Path(path) if path is not None else loop.output.report_path
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(_render_report(loop, state), encoding="utf-8")
    state.report_path = report_path
    return report_path


def write_json_report(
    loop: LoopDefinition,
    state: RunState,
    path: str | Path | None = None,
) -> Path:
    report_path = Path(path) if path is not None else loop.output.json_report_path
    if report_path is None:
        raise ValueError("json report path is not configured")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(_render_json_report(loop, state), indent=2) + "\n",
        encoding="utf-8",
    )
    state.json_report_path = report_path
    return report_path


def _render_json_report(loop: LoopDefinition, state: RunState) -> dict[str, object]:
    return {
        "loop_name": loop.name,
        "status": state.status,
        "started_at": state.started_at.isoformat(),
        "ended_at": state.finished_at.isoformat() if state.finished_at else None,
        "duration_seconds": state.duration_seconds,
        "iterations": state.iteration,
        "provider_actions": [
            {
                "iteration": record.iteration,
                "step_name": record.step_name,
                "status": record.provider_status,
                "message": record.provider_message,
                "metadata": record.provider_metadata,
            }
            for record in state.step_records
        ],
        "check_results": [
            {
                "iteration": check_run.iteration,
                "results": [_check_result_to_json(result) for result in check_run.results],
            }
            for check_run in state.check_runs
        ],
        "failure_reason": "" if state.status == "success" else state.reason,
    }


def _render_report(loop: LoopDefinition, state: RunState) -> str:
    lines = [
        f"# Runbraid Report: {loop.name}",
        "",
        f"- Status: {state.status}",
        f"- Reason: {state.reason or 'not finished'}",
        f"- Iterations: {state.iteration}",
        f"- Goal: {loop.goal}",
        "",
        "## Steps",
        "",
    ]

    if state.step_records:
        for record in state.step_records:
            lines.extend(
                [
                    f"- Iteration {record.iteration}, `{record.step_name}`: "
                    f"{record.provider_status} {record.provider_message}".rstrip(),
                ]
            )
    else:
        lines.append("- No provider steps were recorded.")

    lines.extend(["", "## Checks", ""])
    if state.check_runs:
        for check_run in state.check_runs:
            lines.append(f"### Iteration {check_run.iteration}")
            lines.append("")
            for result in check_run.results:
                lines.extend(_render_check_result(result))
    else:
        lines.append("- No checks were run.")

    return "\n".join(lines).rstrip() + "\n"


def _render_check_result(result: CheckResult) -> list[str]:
    status = "skipped" if result.skipped else "passed" if result.passed else "failed"
    lines = [
        f"- `{result.name}` {status} with exit code {result.exit_code}",
        f"  - Command: `{result.command}`",
    ]
    if result.stdout.strip():
        lines.extend(["  - Stdout:", _indent_block(result.stdout)])
    if result.stderr.strip():
        lines.extend(["  - Stderr:", _indent_block(result.stderr)])
    return lines


def _indent_block(text: str) -> str:
    return "\n".join(f"    {line}" for line in text.strip().splitlines())


def _check_result_to_json(result: CheckResult) -> dict[str, object]:
    return {
        "name": result.name,
        "command": result.command,
        "exit_code": result.exit_code,
        "passed": result.passed,
        "skipped": result.skipped,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "duration_seconds": result.duration_seconds,
    }
