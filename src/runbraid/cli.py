from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from runbraid import __version__
from runbraid.checkpoint import CheckpointError
from runbraid.loader import LoopValidationError
from runbraid.loader import load_loop
from runbraid.policy import evaluate_command_policy
from runbraid.runner import LoopRunner, resolve_output_path
from runbraid.schema import loop_schema


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        return _run(args)
    if args.command == "schema":
        return _schema()

    parser.print_help()
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="runbraid",
        description="Run repeatable loops around coding agents.",
    )
    parser.add_argument("--version", action="version", version=f"runbraid {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="run a loop YAML file")
    run_parser.add_argument("loop_file", type=Path)
    run_parser.add_argument("--task", help="task input to include in the loop prompt")
    run_parser.add_argument("--input-file", type=Path, help="file containing task input")
    run_parser.add_argument("--cwd", type=Path, default=Path.cwd(), help="working directory")
    run_parser.add_argument("--resume", type=Path, help="resume from a checkpoint JSON file")
    run_parser.add_argument(
        "--checkpoint-path",
        type=Path,
        help="write checkpoint state to a specific JSON file",
    )
    run_parser.add_argument(
        "--no-checkpoint",
        action="store_true",
        help="disable checkpoint writing for this run",
    )
    run_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate and show the planned loop without running providers or checks",
    )
    subparsers.add_parser("schema", help="print the supported loop schema as JSON")
    return parser


def _schema() -> int:
    print(json.dumps(loop_schema(), indent=2))
    return 0


def _run(args: argparse.Namespace) -> int:
    try:
        task_input = _read_task_input(args.task, args.input_file)
        if args.dry_run:
            _dry_run(args.loop_file, task_input=task_input, cwd=args.cwd)
            return 0
        state = LoopRunner().run(
            args.loop_file,
            task_input=task_input,
            cwd=args.cwd,
            checkpoint_enabled=not args.no_checkpoint,
            checkpoint_path=args.checkpoint_path,
            resume_checkpoint=args.resume,
        )
    except LoopValidationError as exc:
        print(f"Loop validation failed: {exc}", file=sys.stderr)
        return 1
    except CheckpointError as exc:
        print(f"Checkpoint failed: {exc}", file=sys.stderr)
        return 1
    except (ValueError, OSError) as exc:
        print(f"Run failed: {exc}", file=sys.stderr)
        return 1

    print(f"Runbraid: {state.loop_name}")
    print(f"Status: {state.status}")
    print(f"Reason: {state.reason}")
    if state.checkpoint_path:
        print(f"Checkpoint: {state.checkpoint_path}")
    if state.resumed_from:
        print(f"Resumed from: {state.resumed_from}")
    if state.report_path:
        print(f"Markdown report: {state.report_path}")
    if state.json_report_path:
        print(f"JSON report: {state.json_report_path}")
    return 0 if state.status == "success" else 2


def _dry_run(loop_file: Path, task_input: str | None, cwd: Path) -> None:
    loop = load_loop(loop_file)
    print(f"Dry run: {loop.name}")
    print(f"Provider: {loop.provider}")
    if loop.provider == "command":
        provider_policy = evaluate_command_policy(
            loop.provider_config.command,
            allowed=loop.safety.allowed_provider_commands,
            denied=loop.safety.denied_provider_commands,
        )
        print(f"Provider command: {' '.join(loop.provider_config.command)}")
        print(f"Provider command policy: {provider_policy.reason}")
        if provider_policy.warning:
            print(f"Provider command policy warning: {provider_policy.warning}")
    print(f"Goal: {loop.goal}")
    if task_input:
        print("Task input: provided")
    print(f"Max iterations: {loop.max_iterations}")
    print("Steps:")
    for step in loop.steps:
        print(f"  - {step.name}: {step.prompt}")
    print("Checks:")
    if loop.checks:
        for check in loop.checks:
            print(f"  - {check.name}: {check.command}")
            policy = evaluate_command_policy(
                check.command,
                allowed=loop.safety.allowed_check_commands,
                denied=loop.safety.denied_check_commands,
            )
            print(f"    Policy: {policy.reason}")
            if policy.warning:
                print(f"    Check policy warning: {policy.warning}")
    else:
        print("  - none")
    print("Reports:")
    print(f"  - Markdown: {resolve_output_path(loop.output.report_path, cwd)}")
    if loop.output.json_report_path:
        print(f"  - JSON: {resolve_output_path(loop.output.json_report_path, cwd)}")


def _read_task_input(task: str | None, input_file: Path | None) -> str | None:
    parts = []
    if task:
        parts.append(task)
    if input_file:
        parts.append(input_file.read_text(encoding="utf-8").strip())
    if not parts:
        return None
    return "\n\n".join(part for part in parts if part)


if __name__ == "__main__":
    raise SystemExit(main())
