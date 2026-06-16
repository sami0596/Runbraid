from __future__ import annotations

from pathlib import Path

from runbraid.models import CheckResult, LoopDefinition
from runbraid.state import RunState


def write_report(loop: LoopDefinition, state: RunState, path: str | Path | None = None) -> Path:
    report_path = Path(path) if path is not None else loop.output.report_path
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(_render_report(loop, state), encoding="utf-8")
    state.report_path = report_path
    return report_path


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
    status = "passed" if result.passed else "failed"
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
