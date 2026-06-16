from __future__ import annotations

from pathlib import Path
from collections.abc import Callable
from typing import Mapping

from runbraid.checkpoint import (
    default_checkpoint_path,
    load_checkpoint,
    save_checkpoint,
    state_from_checkpoint,
    validate_checkpoint,
)
from runbraid.checks import run_checks
from runbraid.guards import enforce_prompt_limit
from runbraid.loader import load_loop
from runbraid.models import LoopDefinition, StepDefinition
from runbraid.providers.base import AgentProvider, ProviderRequest
from runbraid.providers.command import CommandProvider
from runbraid.providers.manual import ManualProvider
from runbraid.reports import write_json_report, write_report
from runbraid.state import RunState


class LoopRunner:
    def __init__(self, providers: Mapping[str, AgentProvider] | None = None) -> None:
        self.providers = dict(providers or {"manual": ManualProvider()})

    def run(
        self,
        loop_file: str | Path,
        task_input: str | None = None,
        cwd: str | Path | None = None,
        checkpoint_enabled: bool = True,
        checkpoint_path: str | Path | None = None,
        resume_checkpoint: str | Path | None = None,
    ) -> RunState:
        loop = load_loop(loop_file)
        workdir = Path(cwd) if cwd is not None else Path.cwd()
        provider = self._provider_for(loop, workdir)
        state = self._initial_state(loop, resume_checkpoint)
        selected_checkpoint = self._checkpoint_path(
            state=state,
            workdir=workdir,
            checkpoint_enabled=checkpoint_enabled,
            checkpoint_path=checkpoint_path,
            resume_checkpoint=resume_checkpoint,
        )

        if state.status != "running":
            self._write_report(loop, state, workdir)
            return state

        while True:
            if state.iteration == 0:
                state.start_iteration()
            if not self._run_steps(
                loop,
                provider,
                state,
                task_input,
                on_checkpoint=lambda: self._save_checkpoint(
                    loop, state, loop_file, workdir, selected_checkpoint
                ),
            ):
                state.finish("failed", f"provider step '{state.step_records[-1].step_name}' failed")
                self._save_checkpoint(loop, state, loop_file, workdir, selected_checkpoint)
                self._write_report(loop, state, workdir)
                return state
            if not self._has_check_run(state, state.iteration):
                results = run_checks(
                    loop.checks,
                    cwd=workdir,
                    timeout_seconds=loop.safety.max_check_seconds,
                    confirm=loop.safety.confirm_checks,
                    allowed_commands=loop.safety.allowed_check_commands,
                    denied_commands=loop.safety.denied_check_commands,
                )
                state.record_check_results(results)
                self._save_checkpoint(loop, state, loop_file, workdir, selected_checkpoint)

            if state.checks_passed():
                state.finish("success", "all checks passed")
                self._save_checkpoint(loop, state, loop_file, workdir, selected_checkpoint)
                self._write_report(loop, state, workdir)
                return state

            if not loop.retry.on_check_failure:
                state.finish("failed", "check failure and retry disabled")
                self._save_checkpoint(loop, state, loop_file, workdir, selected_checkpoint)
                self._write_report(loop, state, workdir)
                return state

            if state.iteration >= loop.max_iterations:
                state.finish("max_iterations", "reached max iterations")
                self._save_checkpoint(loop, state, loop_file, workdir, selected_checkpoint)
                self._write_report(loop, state, workdir)
                return state

            state.start_iteration()

    def _run_steps(
        self,
        loop: LoopDefinition,
        provider: AgentProvider,
        state: RunState,
        task_input: str | None,
        on_checkpoint: Callable[[], None] | None = None,
    ) -> bool:
        completed_steps = set(self._completed_step_names(state, state.iteration))
        for step in loop.steps:
            if step.name in completed_steps:
                continue
            prompt = render_prompt(loop, step, state, task_input)
            enforce_prompt_limit(prompt, loop.safety)
            result = provider.next_action(
                ProviderRequest(
                    loop_name=loop.name,
                    iteration=state.iteration,
                    step_name=step.name,
                    prompt=prompt,
                    failures=list(state.failures),
                )
            )
            state.record_provider_result(step.name, result)
            if on_checkpoint is not None:
                on_checkpoint()
            if result.status == "failed":
                return False
        return True

    def _initial_state(
        self,
        loop: LoopDefinition,
        resume_checkpoint: str | Path | None,
    ) -> RunState:
        if resume_checkpoint is None:
            return RunState(loop_name=loop.name)
        data = load_checkpoint(resume_checkpoint)
        validate_checkpoint(loop, data)
        return state_from_checkpoint(data, resume_checkpoint)

    def _checkpoint_path(
        self,
        state: RunState,
        workdir: Path,
        checkpoint_enabled: bool,
        checkpoint_path: str | Path | None,
        resume_checkpoint: str | Path | None,
    ) -> Path | None:
        if not checkpoint_enabled:
            state.checkpoint_path = None
            return None
        if checkpoint_path is not None:
            state.checkpoint_path = Path(checkpoint_path)
            return Path(checkpoint_path)
        if resume_checkpoint is not None:
            state.checkpoint_path = Path(resume_checkpoint)
            return Path(resume_checkpoint)
        path = default_checkpoint_path(workdir, state.run_id)
        state.checkpoint_path = path
        return path

    def _save_checkpoint(
        self,
        loop: LoopDefinition,
        state: RunState,
        loop_file: str | Path,
        workdir: Path,
        checkpoint_path: Path | None,
    ) -> None:
        if checkpoint_path is None:
            return
        save_checkpoint(loop, state, loop_file, workdir, checkpoint_path)

    def _completed_step_names(self, state: RunState, iteration: int) -> list[str]:
        return [
            record.step_name
            for record in state.step_records
            if record.iteration == iteration
        ]

    def _has_check_run(self, state: RunState, iteration: int) -> bool:
        return any(check_run.iteration == iteration for check_run in state.check_runs)

    def _provider_for(self, loop: LoopDefinition, cwd: Path) -> AgentProvider:
        if loop.provider == "command":
            return CommandProvider(
                command=loop.provider_config.command,
                timeout_seconds=loop.provider_config.timeout_seconds,
                cwd=cwd,
                confirm=loop.safety.confirm_provider,
                allowed_commands=loop.safety.allowed_provider_commands,
                denied_commands=loop.safety.denied_provider_commands,
            )
        try:
            return self.providers[loop.provider]
        except KeyError as exc:
            known = ", ".join(sorted(self.providers)) or "none"
            raise ValueError(
                f"Unknown provider '{loop.provider}'. Available providers: {known}"
            ) from exc

    def _write_report(self, loop: LoopDefinition, state: RunState, cwd: Path) -> None:
        write_report(loop, state, resolve_output_path(loop.output.report_path, cwd))
        if loop.output.json_report_path:
            write_json_report(
                loop,
                state,
                resolve_output_path(loop.output.json_report_path, cwd),
            )


def render_prompt(
    loop: LoopDefinition,
    step: StepDefinition,
    state: RunState,
    task_input: str | None = None,
) -> str:
    sections = [
        "You are being prompted by Runbraid, a loop engine for coding agents.",
        f"Loop: {loop.name}",
        f"Goal: {loop.goal}",
    ]
    if loop.description:
        sections.append(f"Description: {loop.description}")
    sections.append(_render_inputs(loop, task_input))
    if state.failures:
        sections.append(_render_failures(state.failures))
    sections.append(f"Current step: {step.name}\n{step.prompt}")
    return "\n\n".join(section for section in sections if section)


def _render_inputs(loop: LoopDefinition, task_input: str | None) -> str:
    values = dict(loop.inputs)
    if task_input:
        values["task"] = task_input
    if not values:
        return ""
    lines = ["Inputs:"]
    for key, value in values.items():
        lines.append(f"- {key}: {value}")
    return "\n".join(lines)


def _render_failures(failures: list[str]) -> str:
    lines = ["Previous failures:"]
    lines.extend(f"- {failure}" for failure in failures)
    return "\n".join(lines)


def resolve_output_path(path: Path, cwd: Path) -> Path:
    return path if path.is_absolute() else cwd / path
