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
