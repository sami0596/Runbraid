from __future__ import annotations

import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from runbraid.models import CheckDefinition, CheckResult
from runbraid.policy import CommandPolicyResult, evaluate_command_policy


def run_checks(
    checks: list[CheckDefinition],
    cwd: str | Path | None = None,
    timeout_seconds: int | None = None,
    confirm: bool = False,
    confirm_func: Callable[[CheckDefinition], bool] | None = None,
    allowed_commands: list[str] | None = None,
    denied_commands: list[str] | None = None,
) -> list[CheckResult]:
    results = []
    for check in checks:
        policy = evaluate_command_policy(
            check.command,
            allowed=allowed_commands or [],
            denied=denied_commands or [],
        )
        if not policy.allowed:
            results.append(_blocked_result(check, policy))
            continue
        if confirm and not _confirm_check(check, confirm_func):
            results.append(_skipped_result(check, policy))
            continue
        results.append(_run_check(check, cwd, timeout_seconds, policy))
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
    policy: CommandPolicyResult,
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
            policy_allowed=policy.allowed,
            policy_reason=policy.reason,
            policy_warning=policy.warning,
        )

    return CheckResult(
        name=check.name,
        command=check.command,
        exit_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
        duration_seconds=time.monotonic() - started,
        policy_allowed=policy.allowed,
        policy_reason=policy.reason,
        policy_warning=policy.warning,
    )


def _confirm_check(
    check: CheckDefinition,
    confirm_func: Callable[[CheckDefinition], bool] | None,
) -> bool:
    if confirm_func is not None:
        return confirm_func(check)
    answer = input(f"Run check '{check.name}' ({check.command})? [y/N] ")
    return answer.strip().lower() in {"y", "yes"}


def _skipped_result(check: CheckDefinition, policy: CommandPolicyResult) -> CheckResult:
    return CheckResult(
        name=check.name,
        command=check.command,
        exit_code=130,
        stderr="check skipped by user",
        skipped=True,
        policy_allowed=policy.allowed,
        policy_reason=policy.reason,
        policy_warning=policy.warning,
    )


def _blocked_result(check: CheckDefinition, policy: CommandPolicyResult) -> CheckResult:
    return CheckResult(
        name=check.name,
        command=check.command,
        exit_code=126,
        stderr=f"check command blocked by policy: {policy.reason}",
        skipped=True,
        policy_allowed=False,
        policy_reason=policy.reason,
        policy_warning=policy.warning,
    )


def _decode_timeout_output(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return value
