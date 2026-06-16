from __future__ import annotations

import subprocess
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from runbraid.policy import CommandPolicyResult, evaluate_command_policy
from runbraid.providers.base import AgentProvider, ProviderRequest, ProviderResult


class CommandProvider(AgentProvider):
    def __init__(
        self,
        command: list[str],
        timeout_seconds: int = 300,
        cwd: str | Path | None = None,
        confirm: bool = False,
        confirm_func: Callable[[list[str]], bool] | None = None,
        allowed_commands: list[str] | None = None,
        denied_commands: list[str] | None = None,
    ) -> None:
        self.command = command
        self.timeout_seconds = timeout_seconds
        self.cwd = Path(cwd) if cwd else None
        self.confirm = confirm
        self.confirm_func = confirm_func
        self.allowed_commands = allowed_commands or []
        self.denied_commands = denied_commands or []

    def next_action(self, request: ProviderRequest) -> ProviderResult:
        policy = evaluate_command_policy(
            self.command,
            allowed=self.allowed_commands,
            denied=self.denied_commands,
        )
        if not policy.allowed:
            return ProviderResult(
                status="failed",
                message="provider command blocked by policy",
                metadata=self._metadata(
                    exit_code=126,
                    stderr=f"provider command blocked by policy: {policy.reason}",
                    policy=policy,
                ),
            )

        if self.confirm and not self._confirm():
            return ProviderResult(
                status="failed",
                message="provider command skipped by user",
                metadata=self._metadata(
                    exit_code=130,
                    stderr="provider command skipped by user",
                    policy=policy,
                ),
            )

        started_at = _utc_now()
        started = time.monotonic()
        try:
            completed = subprocess.run(
                self.command,
                input=request.prompt,
                cwd=self.cwd,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            ended_at = _utc_now()
            return ProviderResult(
                status="failed",
                message=f"command timed out after {self.timeout_seconds}s",
                metadata=self._metadata(
                    exit_code=124,
                    stdout=_decode_timeout_output(exc.stdout),
                    stderr=_decode_timeout_output(exc.stderr) or "provider command timed out",
                    started_at=started_at,
                    ended_at=ended_at,
                    duration_seconds=time.monotonic() - started,
                    timed_out=True,
                    policy=policy,
                ),
            )

        ended_at = _utc_now()
        status = "succeeded" if completed.returncode == 0 else "failed"
        return ProviderResult(
            status=status,
            message=f"command exited {completed.returncode}",
            metadata=self._metadata(
                exit_code=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
                started_at=started_at,
                ended_at=ended_at,
                duration_seconds=time.monotonic() - started,
                timed_out=False,
                policy=policy,
            ),
        )

    def _confirm(self) -> bool:
        if self.confirm_func:
            return self.confirm_func(self.command)
        answer = input(f"Run provider command '{' '.join(self.command)}'? [y/N] ")
        return answer.strip().lower() in {"y", "yes"}

    def _metadata(
        self,
        exit_code: int,
        stdout: str = "",
        stderr: str = "",
        started_at: datetime | None = None,
        ended_at: datetime | None = None,
        duration_seconds: float = 0.0,
        timed_out: bool = False,
        policy: CommandPolicyResult | None = None,
    ) -> dict[str, object]:
        policy = policy or evaluate_command_policy(
            self.command,
            allowed=self.allowed_commands,
            denied=self.denied_commands,
        )
        return {
            "provider": "command",
            "command": list(self.command),
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
            "started_at": started_at.isoformat() if started_at else None,
            "ended_at": ended_at.isoformat() if ended_at else None,
            "duration_seconds": duration_seconds,
            "timed_out": timed_out,
            "policy_allowed": policy.allowed,
            "policy_executable": policy.executable,
            "policy_reason": policy.reason,
            "policy_warning": policy.warning,
        }


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _decode_timeout_output(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return value
