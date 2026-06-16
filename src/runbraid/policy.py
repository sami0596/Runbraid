from __future__ import annotations

import shlex
from dataclasses import dataclass


@dataclass(frozen=True)
class CommandPolicyResult:
    allowed: bool
    executable: str
    reason: str
    warning: str = ""


def evaluate_command_policy(
    command: list[str] | str,
    allowed: list[str],
    denied: list[str],
) -> CommandPolicyResult:
    executable = extract_executable(command)
    normalized_allowed = {normalize_executable(item) for item in allowed}
    normalized_denied = {normalize_executable(item) for item in denied}

    if executable in normalized_denied:
        return CommandPolicyResult(
            allowed=False,
            executable=executable,
            reason=f"command '{executable}' is denied by policy",
        )
    if normalized_allowed and executable not in normalized_allowed:
        return CommandPolicyResult(
            allowed=False,
            executable=executable,
            reason=f"command '{executable}' is not in allowed policy",
        )
    if not normalized_allowed and not normalized_denied:
        return CommandPolicyResult(
            allowed=True,
            executable=executable,
            reason="allowed by default",
            warning="no allow/deny policy configured",
        )
    return CommandPolicyResult(
        allowed=True,
        executable=executable,
        reason="allowed by policy",
    )


def extract_executable(command: list[str] | str) -> str:
    if isinstance(command, list):
        first = command[0] if command else ""
    else:
        parts = shlex.split(command, posix=False)
        first = parts[0] if parts else ""
    return normalize_executable(first)


def normalize_executable(value: str) -> str:
    cleaned = value.strip().strip('"').strip("'").replace("\\", "/")
    name = cleaned.rsplit("/", 1)[-1].lower()
    for suffix in (".exe", ".cmd", ".bat"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name
