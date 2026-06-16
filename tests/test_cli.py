from pathlib import Path
import json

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
    assert "manual" in data["fields"]["provider"]["allowed"]


def test_version_value_is_v021() -> None:
    assert __version__ == "0.2.1"


def test_pyproject_version_matches_package_version() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))

    assert pyproject["project"]["version"] == __version__
    assert pyproject["project"]["name"] == "runbraid"
    assert pyproject["project"]["scripts"]["runbraid"] == "runbraid.cli:main"
