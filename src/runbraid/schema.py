from __future__ import annotations

from typing import Any

from runbraid import __version__
from runbraid.loader import SUPPORTED_PROVIDERS


def loop_schema() -> dict[str, Any]:
    return {
        "name": "Runbraid loop schema",
        "version": __version__,
        "format": "yaml",
        "description": "Machine-readable description of supported Runbraid loop fields.",
        "fields": {
            "name": _field("string", True, "Human-readable loop name."),
            "description": _field("string", False, "Short explanation of the loop.", ""),
            "goal": _field("string", True, "Outcome the loop is trying to reach."),
            "provider": {
                **_field("string", True, "Provider name."),
                "allowed": sorted(SUPPORTED_PROVIDERS),
            },
            "provider_config": {
                **_field("mapping", False, "Provider-specific settings.", {}),
                "properties": {
                    "command": {
                        **_field(
                            "list",
                            True,
                            "Command argv list for the command provider.",
                        ),
                        "items": "string",
                    },
                    "timeout_seconds": _field(
                        "integer",
                        False,
                        "Provider command timeout in seconds.",
                        300,
                    ),
                },
            },
            "inputs": _field(
                "mapping",
                False,
                "Free-form values rendered into step prompts.",
                {},
            ),
            "steps": {
                **_field("list", True, "Ordered provider prompt steps."),
                "items": {
                    "name": _field("string", True, "Step name."),
                    "prompt": _field("string", True, "Prompt text for this step."),
                },
                "min_items": 1,
            },
            "checks": {
                **_field("list", False, "Shell checks run after each iteration.", []),
                "items": {
                    "name": _field("string", True, "Check name."),
                    "command": _field("string", True, "Shell command to run."),
                },
            },
            "retry": {
                **_field("mapping", False, "Retry behavior.", {"on_check_failure": True}),
                "properties": {
                    "on_check_failure": _field(
                        "boolean",
                        False,
                        "Retry until max_iterations when checks fail.",
                        True,
                    )
                },
            },
            "exit": {
                **_field(
                    "mapping",
                    False,
                    "Exit labels used by the runner.",
                    {"success": "all_checks_pass", "failure": "max_iterations"},
                ),
                "properties": {
                    "success": _field(
                        "string",
                        False,
                        "Success condition label.",
                        "all_checks_pass",
                    ),
                    "failure": _field(
                        "string",
                        False,
                        "Failure condition label.",
                        "max_iterations",
                    ),
                },
            },
            "max_iterations": _field(
                "integer",
                True,
                "Positive maximum iteration count.",
            ),
            "safety": {
                **_field("mapping", False, "Safety limits.", {}),
                "properties": {
                    "max_prompt_chars": _field(
                        "integer",
                        False,
                        "Maximum rendered prompt size.",
                        12000,
                    ),
                    "max_check_seconds": _field(
                        "integer",
                        False,
                        "Per-check timeout in seconds.",
                        300,
                    ),
                    "confirm_checks": _field(
                        "boolean",
                        False,
                        "Ask before running each shell check.",
                        False,
                    ),
                    "confirm_provider": _field(
                        "boolean",
                        False,
                        "Ask before running the provider command.",
                        False,
                    ),
                    "allowed_provider_commands": _field(
                        "list",
                        False,
                        "Allowed provider command executables.",
                        [],
                    ),
                    "denied_provider_commands": _field(
                        "list",
                        False,
                        "Denied provider command executables.",
                        [],
                    ),
                    "allowed_check_commands": _field(
                        "list",
                        False,
                        "Allowed check command executables.",
                        [],
                    ),
                    "denied_check_commands": _field(
                        "list",
                        False,
                        "Denied check command executables.",
                        [],
                    ),
                },
            },
            "output": {
                **_field("mapping", False, "Report output paths.", {}),
                "properties": {
                    "report_path": _field(
                        "string",
                        False,
                        "Markdown report path.",
                        ".runbraid/report.md",
                    ),
                    "json_report_path": _field(
                        "string",
                        False,
                        "Optional JSON report path.",
                        None,
                    ),
                },
            },
        },
    }


def _field(
    field_type: str,
    required: bool,
    description: str,
    default: Any = None,
) -> dict[str, Any]:
    field: dict[str, Any] = {
        "type": field_type,
        "required": required,
        "description": description,
    }
    if not required or default is not None:
        field["default"] = default
    return field
