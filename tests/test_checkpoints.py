from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from runbraid.checkpoint import CheckpointError, load_checkpoint
from runbraid.providers.base import AgentProvider, ProviderRequest, ProviderResult
from runbraid.runner import LoopRunner


class RecordingProvider(AgentProvider):
    def __init__(self) -> None:
        self.requests: list[ProviderRequest] = []

    def next_action(self, request: ProviderRequest) -> ProviderResult:
        self.requests.append(request)
        return ProviderResult(status="continued", message="recorded")


def write_loop(path: Path, *, name: str = "checkpoint-loop", provider: str = "manual") -> None:
    path.write_text(
        f"""
name: {name}
goal: Exercise checkpoint behavior.
provider: {provider}
steps:
  - name: first
    prompt: First step.
  - name: second
    prompt: Second step.
checks:
  - name: tests
    command: {sys.executable} -c "raise SystemExit(0)"
max_iterations: 1
output:
  report_path: report.md
  json_report_path: report.json
""".strip(),
        encoding="utf-8",
    )


def test_default_checkpoint_is_written(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    write_loop(loop_file)

    state = LoopRunner(providers={"manual": RecordingProvider()}).run(loop_file, cwd=tmp_path)

    assert state.checkpoint_path is not None
    assert state.checkpoint_path.parent == tmp_path / ".runbraid" / "checkpoints"
    data = json.loads(state.checkpoint_path.read_text(encoding="utf-8"))
    assert data["run_id"] == state.run_id
    assert data["loop_name"] == "checkpoint-loop"
    assert data["current_iteration"] == 1
    assert data["completed_steps"][0]["step_name"] == "first"
    assert data["check_results"][0]["results"][0]["name"] == "tests"


def test_no_checkpoint_disables_checkpoint_writing(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    write_loop(loop_file)

    state = LoopRunner(providers={"manual": RecordingProvider()}).run(
        loop_file,
        cwd=tmp_path,
        checkpoint_enabled=False,
    )

    assert state.checkpoint_path is None
    assert not (tmp_path / ".runbraid" / "checkpoints").exists()


def test_checkpoint_path_writes_selected_file(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    checkpoint_path = tmp_path / "state" / "selected.json"
    write_loop(loop_file)

    state = LoopRunner(providers={"manual": RecordingProvider()}).run(
        loop_file,
        cwd=tmp_path,
        checkpoint_path=checkpoint_path,
    )

    assert state.checkpoint_path == checkpoint_path
    assert checkpoint_path.exists()


def test_resume_skips_completed_provider_steps(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    checkpoint_path = tmp_path / "resume.json"
    write_loop(loop_file)
    provider = RecordingProvider()
    first_state = LoopRunner(providers={"manual": provider}).run(
        loop_file,
        cwd=tmp_path,
        checkpoint_path=checkpoint_path,
    )
    data = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    data["completed_steps"] = data["completed_steps"][:1]
    data["check_results"] = []
    data["status"] = "running"
    data["failure_reason"] = ""
    checkpoint_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    resumed_provider = RecordingProvider()

    resumed = LoopRunner(providers={"manual": resumed_provider}).run(
        loop_file,
        cwd=tmp_path,
        resume_checkpoint=checkpoint_path,
    )

    assert first_state.run_id == resumed.run_id
    assert resumed.resumed is True
    assert resumed.resumed_from == checkpoint_path
    assert [request.step_name for request in resumed_provider.requests] == ["second"]
    assert resumed.status == "success"


def test_resume_rejects_mismatched_loop(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    checkpoint_path = tmp_path / "resume.json"
    write_loop(loop_file, name="expected-loop")
    LoopRunner(providers={"manual": RecordingProvider()}).run(
        loop_file,
        cwd=tmp_path,
        checkpoint_path=checkpoint_path,
    )
    data = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    data["loop_name"] = "other-loop"
    checkpoint_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(CheckpointError, match="does not match loop"):
        LoopRunner(providers={"manual": RecordingProvider()}).run(
            loop_file,
            cwd=tmp_path,
            resume_checkpoint=checkpoint_path,
        )


def test_resume_rejects_mismatched_provider(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    checkpoint_path = tmp_path / "resume.json"
    write_loop(loop_file)
    LoopRunner(providers={"manual": RecordingProvider()}).run(
        loop_file,
        cwd=tmp_path,
        checkpoint_path=checkpoint_path,
    )
    data = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    data["provider"] = "command"
    checkpoint_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(CheckpointError, match="does not match provider"):
        LoopRunner(providers={"manual": RecordingProvider()}).run(
            loop_file,
            cwd=tmp_path,
            resume_checkpoint=checkpoint_path,
        )


def test_load_checkpoint_returns_readable_data(tmp_path: Path) -> None:
    loop_file = tmp_path / "loop.yaml"
    checkpoint_path = tmp_path / "resume.json"
    write_loop(loop_file)
    LoopRunner(providers={"manual": RecordingProvider()}).run(
        loop_file,
        cwd=tmp_path,
        checkpoint_path=checkpoint_path,
    )

    checkpoint = load_checkpoint(checkpoint_path)

    assert checkpoint["loop_name"] == "checkpoint-loop"
    assert checkpoint["checkpoint_format"] == 1
