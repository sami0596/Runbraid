import sys
from pathlib import Path

from runbraid.providers.base import AgentProvider, ProviderRequest, ProviderResult
from runbraid.runner import LoopRunner


class RecordingProvider(AgentProvider):
    def __init__(self) -> None:
        self.requests: list[ProviderRequest] = []

    def next_action(self, request: ProviderRequest) -> ProviderResult:
        self.requests.append(request)
        return ProviderResult(status="continued", message="recorded")


def test_runner_stops_at_max_iterations(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: stuck-loop
description: A loop that cannot pass.
goal: Show max iteration behavior.
provider: manual
inputs:
  task: Try once.
steps:
  - name: attempt
    prompt: Try to fix the issue.
checks:
  - name: failing check
    command: {sys.executable} -c "import sys; sys.exit(2)"
retry:
  on_check_failure: true
exit:
  success: all_checks_pass
  failure: max_iterations
max_iterations: 1
safety:
  max_prompt_chars: 12000
  max_check_seconds: 60
output:
  report_path: report.md
""".strip(),
        encoding="utf-8",
    )
    provider = RecordingProvider()

    state = LoopRunner(providers={"manual": provider}).run(loop_file, cwd=tmp_path)

    assert state.status == "max_iterations"
    assert state.iteration == 1
    assert len(provider.requests) == 1
    assert provider.requests[0].failures == []
    assert state.last_check_results[0].passed is False


def test_runner_writes_json_report_when_configured(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: json-run
description: A loop with JSON output.
goal: Write both reports.
provider: manual
steps:
  - name: attempt
    prompt: Try.
checks:
  - name: passing check
    command: {sys.executable} -c "import sys; sys.exit(0)"
max_iterations: 1
output:
  report_path: report.md
  json_report_path: report.json
""".strip(),
        encoding="utf-8",
    )

    state = LoopRunner(providers={"manual": RecordingProvider()}).run(loop_file, cwd=tmp_path)

    assert state.status == "success"
    assert state.report_path == tmp_path / "report.md"
    assert state.json_report_path == tmp_path / "report.json"
    assert (tmp_path / "report.json").exists()
