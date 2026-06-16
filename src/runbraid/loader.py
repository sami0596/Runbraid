from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from runbraid.models import (
    CheckDefinition,
    ExitConditions,
    LoopDefinition,
    OutputConfig,
    ProviderConfig,
    RetryRules,
    SafetyLimits,
    StepDefinition,
)


class LoopValidationError(ValueError):
    """Raised when a loop file cannot be used."""


SUPPORTED_PROVIDERS = {"command", "manual"}


def load_loop(path: str | Path) -> LoopDefinition:
    loop_path = Path(path)
    try:
        raw = yaml.safe_load(loop_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise LoopValidationError(f"Could not read loop file: {loop_path}") from exc
    except yaml.YAMLError as exc:
        raise LoopValidationError(f"Invalid YAML in loop file: {loop_path}") from exc

    data = _require_mapping(raw, "loop file")
    _require_fields(data, ["name", "goal", "provider", "steps", "max_iterations"])

    return LoopDefinition(
        name=_require_string(data["name"], "name"),
        description=_optional_string(data.get("description"), "description"),
        goal=_require_string(data["goal"], "goal"),
        provider=_parse_provider(data["provider"]),
        provider_config=_parse_provider_config(data.get("provider_config", {}), data["provider"]),
        inputs=_optional_mapping(data.get("inputs"), "inputs"),
        steps=_parse_steps(data["steps"]),
        checks=_parse_checks(data.get("checks", [])),
        retry=_parse_retry(data.get("retry", {})),
        exit=_parse_exit(data.get("exit", {})),
        max_iterations=_require_positive_int(data["max_iterations"], "max_iterations"),
        safety=_parse_safety(data.get("safety", {})),
        output=_parse_output(data.get("output", {})),
    )


def _require_mapping(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise LoopValidationError(f"{field} must be a mapping")
    return value


def _optional_mapping(value: Any, field: str) -> dict[str, Any]:
    if value is None:
        return {}
    return dict(_require_mapping(value, field))


def _require_fields(data: dict[str, Any], fields: list[str]) -> None:
    missing = [field for field in fields if field not in data]
    if missing:
        raise LoopValidationError(f"Missing required field(s): {', '.join(missing)}")


def _require_fields_in(data: dict[str, Any], fields: list[str], context: str) -> None:
    missing = [f"{context}.{field}" for field in fields if field not in data]
    if missing:
        raise LoopValidationError(f"Missing required field(s): {', '.join(missing)}")


def _require_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LoopValidationError(f"{field} must be a non-empty string")
    return value


def _optional_string(value: Any, field: str) -> str:
    if value is None:
        return ""
    return _require_string(value, field)


def _require_positive_int(value: Any, field: str) -> int:
    if not isinstance(value, int) or value < 1:
        raise LoopValidationError(f"{field} must be a positive integer")
    return value


def _require_bool(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise LoopValidationError(f"{field} must be a boolean")
    return value


def _optional_string_list(value: Any, field: str) -> list[str]:
    if value is None:
        return []
    if (
        not isinstance(value, list)
        or any(not isinstance(item, str) or not item.strip() for item in value)
    ):
        raise LoopValidationError(f"{field} must be a list of non-empty strings")
    return list(value)


def _parse_provider(value: Any) -> str:
    provider = _require_string(value, "provider")
    if provider not in SUPPORTED_PROVIDERS:
        supported = ", ".join(sorted(SUPPORTED_PROVIDERS))
        raise LoopValidationError(
            f"Unsupported provider '{provider}'. Supported providers: {supported}"
        )
    return provider


def _parse_steps(value: Any) -> list[StepDefinition]:
    items = _require_list(value, "steps")
    if not items:
        raise LoopValidationError("steps must contain at least one step")
    steps = []
    for index, item in enumerate(items, start=1):
        mapping = _require_mapping(item, f"steps[{index}]")
        _require_fields_in(mapping, ["name", "prompt"], f"steps[{index}]")
        steps.append(
            StepDefinition(
                name=_require_string(mapping["name"], f"steps[{index}].name"),
                prompt=_require_string(mapping["prompt"], f"steps[{index}].prompt"),
            )
        )
    return steps


def _parse_checks(value: Any) -> list[CheckDefinition]:
    items = _require_list(value, "checks")
    checks = []
    for index, item in enumerate(items, start=1):
        mapping = _require_mapping(item, f"checks[{index}]")
        _require_fields_in(mapping, ["name", "command"], f"checks[{index}]")
        checks.append(
            CheckDefinition(
                name=_require_string(mapping["name"], f"checks[{index}].name"),
                command=_require_string(mapping["command"], f"checks[{index}].command"),
            )
        )
    return checks


def _require_list(value: Any, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise LoopValidationError(f"{field} must be a list")
    return value


def _parse_provider_config(value: Any, provider_value: Any) -> ProviderConfig:
    provider = _require_string(provider_value, "provider")
    data = _optional_mapping(value, "provider_config")
    if provider != "command":
        return ProviderConfig()

    if "command" not in data:
        raise LoopValidationError("provider_config.command is required for provider 'command'")
    command = data["command"]
    if (
        not isinstance(command, list)
        or not command
        or any(not isinstance(part, str) or not part for part in command)
    ):
        raise LoopValidationError(
            "provider_config.command must be a non-empty list of strings"
        )
    return ProviderConfig(
        command=list(command),
        timeout_seconds=_require_positive_int(
            data.get("timeout_seconds", 300), "provider_config.timeout_seconds"
        ),
    )


def _parse_retry(value: Any) -> RetryRules:
    data = _optional_mapping(value, "retry")
    raw = data.get("on_check_failure", True)
    return RetryRules(on_check_failure=_require_bool(raw, "retry.on_check_failure"))


def _parse_exit(value: Any) -> ExitConditions:
    data = _optional_mapping(value, "exit")
    return ExitConditions(
        success=_optional_string(data.get("success", "all_checks_pass"), "exit.success"),
        failure=_optional_string(data.get("failure", "max_iterations"), "exit.failure"),
    )


def _parse_safety(value: Any) -> SafetyLimits:
    data = _optional_mapping(value, "safety")
    return SafetyLimits(
        max_prompt_chars=_require_positive_int(
            data.get("max_prompt_chars", 12000), "safety.max_prompt_chars"
        ),
        max_check_seconds=_require_positive_int(
            data.get("max_check_seconds", 300), "safety.max_check_seconds"
        ),
        confirm_checks=_require_bool(
            data.get("confirm_checks", False), "safety.confirm_checks"
        ),
        confirm_provider=_require_bool(
            data.get("confirm_provider", False), "safety.confirm_provider"
        ),
        allowed_provider_commands=_optional_string_list(
            data.get("allowed_provider_commands"), "safety.allowed_provider_commands"
        ),
        denied_provider_commands=_optional_string_list(
            data.get("denied_provider_commands"), "safety.denied_provider_commands"
        ),
        allowed_check_commands=_optional_string_list(
            data.get("allowed_check_commands"), "safety.allowed_check_commands"
        ),
        denied_check_commands=_optional_string_list(
            data.get("denied_check_commands"), "safety.denied_check_commands"
        ),
    )


def _parse_output(value: Any) -> OutputConfig:
    data = _optional_mapping(value, "output")
    report_path = data.get("report_path", ".runbraid/report.md")
    if not isinstance(report_path, str) or not report_path.strip():
        raise LoopValidationError("output.report_path must be a non-empty string")
    json_report_path = data.get("json_report_path")
    if json_report_path is not None and (
        not isinstance(json_report_path, str) or not json_report_path.strip()
    ):
        raise LoopValidationError("output.json_report_path must be a non-empty string")
    return OutputConfig(
        report_path=Path(report_path),
        json_report_path=Path(json_report_path) if json_report_path else None,
    )
