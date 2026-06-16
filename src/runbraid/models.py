from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class StepDefinition:
    name: str
    prompt: str


@dataclass(frozen=True)
class CheckDefinition:
    name: str
    command: str


@dataclass(frozen=True)
class RetryRules:
    on_check_failure: bool = True


@dataclass(frozen=True)
class ExitConditions:
    success: str = "all_checks_pass"
    failure: str = "max_iterations"


@dataclass(frozen=True)
class SafetyLimits:
    max_prompt_chars: int = 12000
    max_check_seconds: int = 300
    confirm_checks: bool = False
    confirm_provider: bool = False
    allowed_provider_commands: list[str] = field(default_factory=list)
    denied_provider_commands: list[str] = field(default_factory=list)
    allowed_check_commands: list[str] = field(default_factory=list)
    denied_check_commands: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ProviderConfig:
    command: list[str] = field(default_factory=list)
    timeout_seconds: int = 300


@dataclass(frozen=True)
class OutputConfig:
    report_path: Path = Path(".runbraid/report.md")
    json_report_path: Path | None = None


@dataclass(frozen=True)
class LoopDefinition:
    name: str
    description: str
    goal: str
    provider: str
    provider_config: ProviderConfig = field(default_factory=ProviderConfig)
    inputs: dict[str, Any] = field(default_factory=dict)
    steps: list[StepDefinition] = field(default_factory=list)
    checks: list[CheckDefinition] = field(default_factory=list)
    retry: RetryRules = field(default_factory=RetryRules)
    exit: ExitConditions = field(default_factory=ExitConditions)
    max_iterations: int = 1
    safety: SafetyLimits = field(default_factory=SafetyLimits)
    output: OutputConfig = field(default_factory=OutputConfig)


@dataclass(frozen=True)
class CheckResult:
    name: str
    command: str
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    duration_seconds: float = 0.0
    skipped: bool = False
    policy_allowed: bool = True
    policy_reason: str = "allowed by default"
    policy_warning: str = ""

    @property
    def passed(self) -> bool:
        return self.exit_code == 0
