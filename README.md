# Runbraid

"Stop prompting coding agents manually. Start designing loops that prompt them."

Runbraid is a CLI-first framework for designing and running repeatable loops around coding agents.

It is not another coding agent. It is a loop engine for coding agents.

Developers define a loop once. Runbraid runs that loop around an agent through planning, coding, testing, reviewing, fixing, retrying, and reporting.

## Why It Exists

Most coding-agent workflows are still manual: write a prompt, wait, inspect output, run tests, paste failures back, ask for a fix, repeat.

That is prompt engineering. It improves one-shot instructions.

Runbraid is for loop engineering. It treats the repeatable system around the agent as the thing you design:

- what goal the agent is working toward
- what steps happen each iteration
- which checks must pass
- how failures are fed back
- when the loop retries
- when the loop stops
- what report is written

## Install

From this repository:

```bash
python -m pip install -e ".[dev]"
```

For runtime-only use:

```bash
python -m pip install -e .
```

## Quickstart

Run the example feature loop:

```bash
runbraid run ./examples/loops/feature.yaml
```

The v0.1 provider is manual. It prints the prompt that would be sent to a coding agent, waits for you to act, runs the configured checks, and writes a report.

You can provide task input from the command line:

```bash
runbraid run ./examples/loops/feature.yaml --task "Add a --version flag"
```

Or from a file:

```bash
runbraid run ./examples/loops/feature.yaml --input-file task.md
```

## Example Loop YAML

```yaml
name: feature-development
description: Build a feature with a repeatable agent loop.
goal: Implement the requested feature and keep tests passing.
provider: manual
inputs:
  task: Describe the feature here, or pass --task at runtime.
steps:
  - name: plan
    prompt: Create a short implementation plan.
  - name: implement
    prompt: Make the smallest useful code change.
  - name: review
    prompt: Review the change and fix obvious issues.
checks:
  - name: tests
    command: python -m pytest -q
retry:
  on_check_failure: true
exit:
  success: all_checks_pass
  failure: max_iterations
max_iterations: 3
safety:
  max_prompt_chars: 12000
  max_check_seconds: 300
output:
  report_path: .runbraid/reports/feature.md
```

## CLI Usage

```bash
runbraid run LOOP_FILE [--task TEXT] [--input-file PATH] [--cwd PATH]
runbraid --version
```

`LOOP_FILE` is a YAML loop definition. Relative report paths are written under the working directory.

## What v0.1 Does

- loads and validates loop YAML
- creates local run state
- executes loop steps through a provider interface
- supports a manual/local provider
- runs checks as local shell commands
- feeds check failures into the next iteration prompt
- stops when all checks pass
- stops safely at `max_iterations`
- writes a final markdown report

## Limitations

- no real AI API integrations
- no workspace mutation tracking
- no built-in git operations
- no parallel checks
- no remote execution or sandboxing
- local check commands run with your shell permissions

## Roadmap

- provider adapters for Codex, Claude Code, Aider, and other coding agents
- richer loop schema validation
- structured step outputs
- machine-readable reports
- safer command execution policies
- checkpoint and resume support
- reusable loop templates
- better failure summarization
