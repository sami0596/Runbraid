from pathlib import Path
import re

import pytest

from runbraid.loader import LoopValidationError, load_loop


def write_loop(path: Path) -> None:
    path.write_text(
        """
name: feature-loop
description: Build a feature with checks.
goal: Add a small feature safely.
provider: manual
inputs:
  task: Add a CLI flag.
steps:
  - name: plan
    prompt: Create a concise implementation plan.
checks:
  - name: unit tests
    command: python -c "import sys; sys.exit(0)"
retry:
  on_check_failure: true
exit:
  success: all_checks_pass
  failure: max_iterations
max_iterations: 2
safety:
  max_prompt_chars: 12000
  max_check_seconds: 60
output:
  report_path: reports/feature.md
""".strip(),
        encoding="utf-8",
    )


def test_loads_loop_yaml(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    write_loop(loop_file)

    loop = load_loop(loop_file)

    assert loop.name == "feature-loop"
    assert loop.provider == "manual"
    assert loop.inputs["task"] == "Add a CLI flag."
    assert loop.steps[0].name == "plan"
    assert loop.checks[0].name == "unit tests"
    assert loop.max_iterations == 2
    assert loop.output.report_path == Path("reports/feature.md")


def test_all_example_loops_validate() -> None:
    for loop_file in Path("examples/loops").glob("*.yaml"):
        loop = load_loop(loop_file)
        assert loop.name


def test_validates_required_fields(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        """
description: Missing a name.
goal: Add a small feature safely.
provider: manual
steps:
  - name: plan
    prompt: Create a plan.
max_iterations: 1
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(LoopValidationError, match="name"):
        load_loop(loop_file)


@pytest.mark.parametrize(
    ("yaml_text", "message"),
    [
        (
            """
name: bad-provider
goal: Show provider validation.
provider: imaginary
steps:
  - name: plan
    prompt: Plan.
max_iterations: 1
""",
            "Unsupported provider 'imaginary'",
        ),
        (
            """
name: bad-iterations
goal: Show max iteration validation.
provider: manual
steps:
  - name: plan
    prompt: Plan.
max_iterations: 0
""",
            "max_iterations must be a positive integer",
        ),
        (
            """
name: empty-steps
goal: Show step validation.
provider: manual
steps: []
max_iterations: 1
""",
            "steps must contain at least one step",
        ),
        (
            """
name: missing-step-prompt
goal: Show step validation.
provider: manual
steps:
  - name: plan
max_iterations: 1
""",
            "steps[1].prompt",
        ),
        (
            """
name: missing-check-command
goal: Show check validation.
provider: manual
steps:
  - name: plan
    prompt: Plan.
checks:
  - name: tests
max_iterations: 1
""",
            "checks[1].command",
        ),
    ],
)
def test_validation_errors_are_specific(
    tmp_path: Path, yaml_text: str, message: str
) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(yaml_text.strip(), encoding="utf-8")

    with pytest.raises(LoopValidationError, match=re.escape(message)):
        load_loop(loop_file)


def test_loads_optional_json_report_path_and_confirm_checks(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        """
name: reports
goal: Write reports.
provider: manual
steps:
  - name: plan
    prompt: Plan.
max_iterations: 1
safety:
  confirm_checks: true
output:
  report_path: reports/run.md
  json_report_path: reports/run.json
""".strip(),
        encoding="utf-8",
    )

    loop = load_loop(loop_file)

    assert loop.safety.confirm_checks is True
    assert loop.output.json_report_path == Path("reports/run.json")


def test_loads_command_provider_config_and_confirmation(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        """
name: command-loop
goal: Run a local agent command.
provider: command
provider_config:
  command:
    - python
    - examples/fake_agent.py
  timeout_seconds: 12
steps:
  - name: agent
    prompt: Act on this task.
max_iterations: 1
safety:
  confirm_provider: true
  allowed_provider_commands:
    - python
  denied_provider_commands:
    - git
  allowed_check_commands:
    - pytest
  denied_check_commands:
    - powershell
""".strip(),
        encoding="utf-8",
    )

    loop = load_loop(loop_file)

    assert loop.provider == "command"
    assert loop.provider_config.command == ["python", "examples/fake_agent.py"]
    assert loop.provider_config.timeout_seconds == 12
    assert loop.safety.confirm_provider is True
    assert loop.safety.allowed_provider_commands == ["python"]
    assert loop.safety.denied_provider_commands == ["git"]
    assert loop.safety.allowed_check_commands == ["pytest"]
    assert loop.safety.denied_check_commands == ["powershell"]


@pytest.mark.parametrize(
    ("yaml_text", "message"),
    [
        (
            """
name: missing-command-config
goal: Run a command provider.
provider: command
steps:
  - name: agent
    prompt: Act.
max_iterations: 1
""",
            "provider_config.command is required for provider 'command'",
        ),
        (
            """
name: empty-command-config
goal: Run a command provider.
provider: command
provider_config:
  command: []
steps:
  - name: agent
    prompt: Act.
max_iterations: 1
""",
            "provider_config.command must be a non-empty list of strings",
        ),
        (
            """
name: bad-command-timeout
goal: Run a command provider.
provider: command
provider_config:
  command:
    - python
  timeout_seconds: 0
steps:
  - name: agent
    prompt: Act.
max_iterations: 1
""",
            "provider_config.timeout_seconds must be a positive integer",
        ),
        (
            """
name: bad-confirm-provider
goal: Run a command provider.
provider: command
provider_config:
  command:
    - python
steps:
  - name: agent
    prompt: Act.
max_iterations: 1
safety:
  confirm_provider: not-bool
""",
            "safety.confirm_provider must be a boolean",
        ),
    ],
)
def test_command_provider_config_validation(
    tmp_path: Path, yaml_text: str, message: str
) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(yaml_text.strip(), encoding="utf-8")

    with pytest.raises(LoopValidationError, match=re.escape(message)):
        load_loop(loop_file)
