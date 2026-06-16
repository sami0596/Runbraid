from pathlib import Path
import json
import sys

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
    import tomli as tomllib

from runbraid import __version__
from runbraid.cli import main


def write_loop(path: Path) -> None:
    path.write_text(
        """
name: dry-run-loop
description: Validate without executing.
goal: Show the planned loop.
provider: manual
inputs:
  task: Document the current behavior.
steps:
  - name: plan
    prompt: Plan the change.
checks:
  - name: tests
    command: python -m pytest -q
max_iterations: 2
output:
  report_path: reports/run.md
  json_report_path: reports/run.json
""".strip(),
        encoding="utf-8",
    )


def test_dry_run_prints_plan_without_reports(tmp_path: Path, capsys) -> None:
    loop_file = tmp_path / "loop.yaml"
    write_loop(loop_file)

    exit_code = main(["run", str(loop_file), "--dry-run", "--cwd", str(tmp_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Dry run: dry-run-loop" in captured.out
    assert "Steps:" in captured.out
    assert "Checks:" in captured.out
    assert str(tmp_path / "reports" / "run.md") in captured.out
    assert str(tmp_path / "reports" / "run.json") in captured.out
    assert not (tmp_path / "reports" / "run.md").exists()
    assert not (tmp_path / "reports" / "run.json").exists()
    assert not (tmp_path / ".runbraid" / "checkpoints").exists()


def test_cli_no_checkpoint_disables_checkpoint_writing(tmp_path: Path, capsys) -> None:
    script = tmp_path / "agent.py"
    script.write_text("print('agent ok')\n", encoding="utf-8")
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: no-checkpoint-loop
goal: Run without checkpoint files.
provider: command
provider_config:
  command:
    - {sys.executable}
    - {script}
safety:
  allowed_provider_commands:
    - {Path(sys.executable).name}
steps:
  - name: agent
    prompt: Run once.
max_iterations: 1
""".strip(),
        encoding="utf-8",
    )

    exit_code = main(["run", str(loop_file), "--cwd", str(tmp_path), "--no-checkpoint"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Checkpoint:" not in captured.out
    assert not (tmp_path / ".runbraid" / "checkpoints").exists()


def test_dry_run_does_not_execute_command_provider(tmp_path: Path, capsys) -> None:
    marker = tmp_path / "ran.txt"
    script = tmp_path / "agent.py"
    script.write_text(
        f"from pathlib import Path\nPath(r'{marker}').write_text('ran')\n",
        encoding="utf-8",
    )
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: dry-command
goal: Preview a command provider.
provider: command
provider_config:
  command:
    - {sys.executable}
    - {script}
safety:
  allowed_provider_commands:
    - {Path(sys.executable).name}
  denied_provider_commands:
    - git
  allowed_check_commands:
    - python
  denied_check_commands:
    - git
steps:
  - name: agent
    prompt: Do not execute.
max_iterations: 1
""".strip(),
        encoding="utf-8",
    )

    exit_code = main(["run", str(loop_file), "--dry-run", "--cwd", str(tmp_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Provider: command" in captured.out
    assert "Provider command policy: allowed by policy" in captured.out
    assert not marker.exists()


def test_dry_run_warns_when_command_policy_is_missing(tmp_path: Path, capsys) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: dry-command-warning
goal: Preview a command provider.
provider: command
provider_config:
  command:
    - {sys.executable}
    - -c
    - "print('not run')"
steps:
  - name: agent
    prompt: Do not execute.
checks:
  - name: tests
    command: {sys.executable} -c "raise SystemExit(0)"
max_iterations: 1
""".strip(),
        encoding="utf-8",
    )

    exit_code = main(["run", str(loop_file), "--dry-run", "--cwd", str(tmp_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Provider command policy warning: no allow/deny policy configured" in captured.out
    assert "Check policy warning: no allow/deny policy configured" in captured.out


def test_cli_prints_helpful_validation_error(tmp_path: Path, capsys) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        """
name: bad
goal: Bad provider.
provider: nope
steps:
  - name: plan
    prompt: Plan.
max_iterations: 1
""".strip(),
        encoding="utf-8",
    )

    exit_code = main(["run", str(loop_file), "--dry-run"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Loop validation failed" in captured.err
    assert "Unsupported provider 'nope'" in captured.err


def test_schema_command_prints_machine_readable_schema(capsys) -> None:
    exit_code = main(["schema"])

    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert exit_code == 0
    assert data["name"] == "Runbraid loop schema"
    assert data["version"] == __version__
    assert data["fields"]["name"]["required"] is True
    assert data["fields"]["output"]["properties"]["json_report_path"]["required"] is False
    assert data["fields"]["provider"]["allowed"] == ["command", "manual"]
    assert data["fields"]["provider_config"]["properties"]["command"]["required"] is True
    assert data["fields"]["safety"]["properties"]["confirm_provider"]["default"] is False
    assert "allowed_provider_commands" in data["fields"]["safety"]["properties"]
    assert "denied_check_commands" in data["fields"]["safety"]["properties"]


def test_version_value_is_v041() -> None:
    assert __version__ == "0.4.1"


def test_pyproject_version_matches_package_version() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))

    assert pyproject["project"]["version"] == __version__
    assert pyproject["project"]["name"] == "runbraid"
    assert pyproject["project"]["scripts"]["runbraid"] == "runbraid.cli:main"
