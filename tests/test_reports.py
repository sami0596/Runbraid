from pathlib import Path

from runbraid.models import CheckResult, LoopDefinition, OutputConfig, StepDefinition
from runbraid.reports import write_report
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
