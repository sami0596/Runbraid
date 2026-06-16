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


def test_runner_uses_configured_command_provider(tmp_path: Path) -> None:
    marker = tmp_path / "prompt.txt"
    script = tmp_path / "agent.py"
    script.write_text(
        f"import sys\nfrom pathlib import Path\nPath(r'{marker}').write_text(sys.stdin.read())\nprint('agent ok')\n",
        encoding="utf-8",
    )
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: command-run
goal: Run a command provider.
provider: command
provider_config:
  command:
    - {sys.executable}
    - {script}
  timeout_seconds: 5
steps:
  - name: agent
    prompt: Do the command-provider work.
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

    state = LoopRunner().run(loop_file, cwd=tmp_path)

    assert state.status == "success"
    assert "Do the command-provider work." in marker.read_text(encoding="utf-8")
    assert state.step_records[0].provider_status == "succeeded"
    assert state.step_records[0].provider_metadata["stdout"] == "agent ok\n"


def test_runner_stops_when_command_provider_fails(tmp_path: Path) -> None:
    script = tmp_path / "agent.py"
    script.write_text("import sys\nprint('provider failed', file=sys.stderr)\nsys.exit(5)\n", encoding="utf-8")
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: command-fail
goal: Stop on provider failure.
provider: command
provider_config:
  command:
    - {sys.executable}
    - {script}
steps:
  - name: agent
    prompt: Fail cleanly.
checks:
  - name: should not run
    command: {sys.executable} -c "raise SystemExit(0)"
max_iterations: 1
output:
  report_path: report.md
""".strip(),
        encoding="utf-8",
    )

    state = LoopRunner().run(loop_file, cwd=tmp_path)

    assert state.status == "failed"
    assert "provider step 'agent' failed" in state.reason
    assert state.check_runs == []
    assert "provider failed" in state.step_records[0].provider_metadata["stderr"]


def test_runner_blocks_command_provider_by_policy(tmp_path: Path) -> None:
    executable = Path(sys.executable).name
    loop_file = tmp_path / "loop.yaml"
    loop_file.write_text(
        f"""
name: command-policy
goal: Block denied provider command.
provider: command
provider_config:
  command:
    - {sys.executable}
    - -c
    - "print('should not run')"
steps:
  - name: agent
    prompt: Block this.
max_iterations: 1
safety:
  allowed_provider_commands:
    - {executable}
  denied_provider_commands:
    - {executable}
output:
  report_path: report.md
  json_report_path: report.json
""".strip(),
        encoding="utf-8",
    )

    state = LoopRunner().run(loop_file, cwd=tmp_path)

    assert state.status == "failed"
    assert state.step_records[0].provider_metadata["policy_allowed"] is False
    assert "denied by policy" in state.step_records[0].provider_metadata["policy_reason"]
