from __future__ import annotations

from pathlib import Path
from typing import Mapping

from runbraid.checks import run_checks
from runbraid.guards import enforce_prompt_limit
from runbraid.loader import load_loop
from runbraid.models import LoopDefinition, StepDefinition
from runbraid.providers.base import AgentProvider, ProviderRequest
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
    ) -> RunState:
        loop = load_loop(loop_file)
        provider = self._provider_for(loop.provider)
        workdir = Path(cwd) if cwd is not None else Path.cwd()
        state = RunState(loop_name=loop.name)

        for _ in range(loop.max_iterations):
            state.start_iteration()
            self._run_steps(loop, provider, state, task_input)
            results = run_checks(
                loop.checks,
                cwd=workdir,
                timeout_seconds=loop.safety.max_check_seconds,
                confirm=loop.safety.confirm_checks,
            )
            state.record_check_results(results)

            if state.checks_passed():
                state.finish("success", "all checks passed")
                self._write_report(loop, state, workdir)
                return state

            if not loop.retry.on_check_failure:
                state.finish("failed", "check failure and retry disabled")
                self._write_report(loop, state, workdir)
                return state

        state.finish("max_iterations", "reached max iterations")
        self._write_report(loop, state, workdir)
        return state

    def _run_steps(
        self,
        loop: LoopDefinition,
        provider: AgentProvider,
        state: RunState,
        task_input: str | None,
    ) -> None:
        for step in loop.steps:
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

    def _provider_for(self, name: str) -> AgentProvider:
        try:
            return self.providers[name]
        except KeyError as exc:
            known = ", ".join(sorted(self.providers)) or "none"
            raise ValueError(f"Unknown provider '{name}'. Available providers: {known}") from exc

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
