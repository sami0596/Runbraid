from pathlib import Path
import json

from runbraid.models import CheckResult, LoopDefinition, OutputConfig, StepDefinition
from runbraid.providers.base import ProviderResult
from runbraid.reports import write_json_report, write_report
from runbraid.state import RunState


def test_writes_markdown_report(tmp_path: Path) -> None:
    loop = LoopDefinition(
        name="feature-loop",
        description="Build a feature.",
        goal="Add a CLI flag.",
        provider="manual",
        inputs={},
        steps=[StepDefinition(name="plan", prompt="Plan.")],
        checks=[],
        max_iterations=1,
        output=OutputConfig(report_path=Path("report.md")),
    )
    state = RunState(loop_name=loop.name)
    state.record_check_results(
        [CheckResult(name="tests", command="pytest", exit_code=0, stdout="", stderr="")]
    )
    state.finish("success", "all checks passed")

    report_path = write_report(loop, state, tmp_path / "report.md")

    text = report_path.read_text(encoding="utf-8")
    assert "# Runbraid Report: feature-loop" in text
    assert "success" in text
    assert "all checks passed" in text
    assert "tests" in text


def test_writes_json_report(tmp_path: Path) -> None:
    loop = LoopDefinition(
        name="json-loop",
        description="Build a feature.",
        goal="Add a CLI flag.",
        provider="manual",
        inputs={},
        steps=[StepDefinition(name="plan", prompt="Plan.")],
        checks=[],
        max_iterations=1,
        output=OutputConfig(report_path=Path("report.md"), json_report_path=Path("report.json")),
    )
    state = RunState(loop_name=loop.name)
    state.start_iteration()
    state.record_provider_result("plan", ProviderResult(status="continued", message="ok"))
    state.record_check_results(
        [
            CheckResult(
                name="tests",
                command="pytest",
                exit_code=1,
                stdout="",
                stderr="failed",
                duration_seconds=0.2,
            )
        ]
    )
    state.finish("max_iterations", "reached max iterations")

    report_path = write_json_report(loop, state, tmp_path / "report.json")
    data = json.loads(report_path.read_text(encoding="utf-8"))

    assert data["loop_name"] == "json-loop"
    assert data["status"] == "max_iterations"
    assert data["failure_reason"] == "reached max iterations"
    assert data["iterations"] == 1
    assert data["provider_actions"][0]["step_name"] == "plan"
    assert data["check_results"][0]["results"][0]["name"] == "tests"
    assert data["duration_seconds"] >= 0


def test_reports_include_command_provider_metadata(tmp_path: Path) -> None:
    loop = LoopDefinition(
        name="command-report",
        description="Run command provider.",
        goal="Capture provider metadata.",
        provider="command",
        inputs={},
        steps=[StepDefinition(name="agent", prompt="Run.")],
        checks=[],
        max_iterations=1,
        output=OutputConfig(report_path=Path("report.md"), json_report_path=Path("report.json")),
    )
    state = RunState(loop_name=loop.name)
    state.start_iteration()
    state.record_provider_result(
        "agent",
        ProviderResult(
            status="succeeded",
            message="command exited 0",
            metadata={
                "provider": "command",
                "command": ["agent"],
                "exit_code": 0,
                "stdout": "x" * 6000,
                "stderr": "",
                "duration_seconds": 0.1,
                "policy_allowed": True,
                "policy_reason": "allowed by policy",
                "policy_warning": "",
            },
        ),
    )
    state.finish("success", "all checks passed")

    markdown_path = write_report(loop, state, tmp_path / "report.md")
    json_path = write_json_report(loop, state, tmp_path / "report.json")
    markdown = markdown_path.read_text(encoding="utf-8")
    data = json.loads(json_path.read_text(encoding="utf-8"))

    assert "Provider command: `agent`" in markdown
    assert "Provider policy: allowed by policy" in markdown
    assert "truncated" in markdown
    assert data["provider_actions"][0]["metadata"]["stdout"].endswith("[truncated]")


def test_reports_include_check_policy_result(tmp_path: Path) -> None:
    loop = LoopDefinition(
        name="check-policy",
        description="Run check policy.",
        goal="Capture check policy metadata.",
        provider="manual",
        inputs={},
        steps=[StepDefinition(name="agent", prompt="Run.")],
        checks=[],
        max_iterations=1,
        output=OutputConfig(report_path=Path("report.md"), json_report_path=Path("report.json")),
    )
    state = RunState(loop_name=loop.name)
    state.start_iteration()
    state.record_check_results(
        [
            CheckResult(
                name="blocked",
                command="git status",
                exit_code=126,
                stderr="check command blocked by policy: command 'git' is denied by policy",
                policy_allowed=False,
                policy_reason="command 'git' is denied by policy",
            )
        ]
    )
    state.finish("failed", "check failure and retry disabled")

    markdown_path = write_report(loop, state, tmp_path / "report.md")
    json_path = write_json_report(loop, state, tmp_path / "report.json")
    markdown = markdown_path.read_text(encoding="utf-8")
    data = json.loads(json_path.read_text(encoding="utf-8"))

    assert "Policy: command 'git' is denied by policy" in markdown
    assert data["check_results"][0]["results"][0]["policy_allowed"] is False


def test_reports_include_checkpoint_metadata(tmp_path: Path) -> None:
    loop = LoopDefinition(
        name="checkpoint-report",
        description="Report checkpoint metadata.",
        goal="Capture checkpoint metadata.",
        provider="manual",
        inputs={},
        steps=[StepDefinition(name="agent", prompt="Run.")],
        checks=[],
        max_iterations=1,
        output=OutputConfig(report_path=Path("report.md"), json_report_path=Path("report.json")),
    )
    state = RunState(loop_name=loop.name)
    state.checkpoint_path = tmp_path / ".runbraid" / "checkpoints" / "run.json"
    state.resumed = True
    state.resumed_from = tmp_path / "old.json"
    state.finish("success", "all checks passed")

    markdown_path = write_report(loop, state, tmp_path / "report.md")
    json_path = write_json_report(loop, state, tmp_path / "report.json")
    markdown = markdown_path.read_text(encoding="utf-8")
    data = json.loads(json_path.read_text(encoding="utf-8"))

    assert "Checkpoint:" in markdown
    assert "Resumed: yes" in markdown
    assert data["checkpoint_path"] == str(state.checkpoint_path)
    assert data["resumed"] is True
    assert data["resumed_from"] == str(state.resumed_from)
