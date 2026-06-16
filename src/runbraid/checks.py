from __future__ import annotations

import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from runbraid.models import CheckDefinition, CheckResult


def run_checks(
    checks: list[CheckDefinition],
    cwd: str | Path | None = None,
    timeout_seconds: int | None = None,
    confirm: bool = False,
    confirm_func: Callable[[CheckDefinition], bool] | None = None,
) -> list[CheckResult]:
    results = []
    for check in checks:
        if confirm and not _confirm_check(check, confirm_func):
            results.append(_skipped_result(check))
            continue
        results.append(_run_check(check, cwd, timeout_seconds))
    return results


def all_checks_passed(results: list[CheckResult]) -> bool:
    return all(result.passed for result in results)


def format_failures(results: list[CheckResult]) -> list[str]:
    failures = []
    for result in results:
        if result.passed:
            continue
        detail = result.stderr.strip() or result.stdout.strip() or "no output"
        failures.append(f"{result.name} failed with exit {result.exit_code}: {detail}")
    return failures


def _run_check(
    check: CheckDefinition,
    cwd: str | Path | None,
    timeout_seconds: int | None,
) -> CheckResult:
    started = time.monotonic()
    try:
        completed = subprocess.run(
            check.command,
            cwd=Path(cwd) if cwd else None,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return CheckResult(
            name=check.name,
            command=check.command,
            exit_code=124,
            stdout=_decode_timeout_output(exc.stdout),
            stderr=_decode_timeout_output(exc.stderr) or "check timed out",
            duration_seconds=time.monotonic() - started,
        )

    return CheckResult(
        name=check.name,
        command=check.command,
        exit_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
        duration_seconds=time.monotonic() - started,
    )


def _confirm_check(
    check: CheckDefinition,
    confirm_func: Callable[[CheckDefinition], bool] | None,
) -> bool:
    if confirm_func is not None:
        return confirm_func(check)
    answer = input(f"Run check '{check.name}' ({check.command})? [y/N] ")
    return answer.strip().lower() in {"y", "yes"}


def _skipped_result(check: CheckDefinition) -> CheckResult:
    return CheckResult(
        name=check.name,
        command=check.command,
        exit_code=130,
        stderr="check skipped by user",
        skipped=True,
    )


def _decode_timeout_output(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return value
