from __future__ import annotations

import argparse
import sys
from pathlib import Path

from runbraid import __version__
from runbraid.loader import LoopValidationError
from runbraid.runner import LoopRunner


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        return _run(args)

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
    return parser


def _run(args: argparse.Namespace) -> int:
    try:
        task_input = _read_task_input(args.task, args.input_file)
        state = LoopRunner().run(args.loop_file, task_input=task_input, cwd=args.cwd)
    except (LoopValidationError, ValueError, OSError) as exc:
        print(f"runbraid: {exc}", file=sys.stderr)
        return 1

    print(f"Runbraid loop: {state.loop_name}")
    print(f"Status: {state.status}")
    print(f"Reason: {state.reason}")
    if state.report_path:
        print(f"Report: {state.report_path}")
    return 0 if state.status == "success" else 2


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
