# Runbraid

"Stop prompting coding agents manually. Start designing loops that prompt them."

Runbraid is a CLI-first loop engine for coding agents. Developers define a repeatable loop once; Runbraid runs that loop around an agent workflow through planning, coding, testing, reviewing, fixing, retrying, and reporting.

Runbraid is not another coding agent. It is the local workflow layer around coding agents.

## Current Status

Runbraid v0.2 is local/manual only. The `manual` provider prints the prompt that would be sent to a coding agent and waits for you to continue. It does not call Codex, Claude Code, Aider, or any hosted AI API yet.

Real provider adapters are planned after the loop engine, schema, reports, and safety basics are stable.

## Who This Is For

Runbraid is for developers who already use coding agents and want repeatable workflows instead of one-off prompt sessions. It is also useful for teams experimenting with shared agent loops for feature work, bugfixes, tests, refactors, and docs.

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
- what reports are written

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

Preview the example feature loop:

```bash
runbraid run ./examples/loops/feature.yaml --dry-run
```

Run it with the manual provider:

```bash
runbraid run ./examples/loops/feature.yaml
```

Provide task input from the command line:

```bash
runbraid run ./examples/loops/feature.yaml --task "Add a --version flag"
```

Or from a file:

```bash
runbraid run ./examples/loops/feature.yaml --input-file task.md
```

Print the supported loop schema description:

```bash
runbraid schema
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
  confirm_checks: false
output:
  report_path: .runbraid/reports/feature.md
  json_report_path: .runbraid/reports/feature.json
```

## CLI Usage

```bash
runbraid run LOOP_FILE [--task TEXT] [--input-file PATH] [--cwd PATH]
runbraid run LOOP_FILE --dry-run
runbraid schema
runbraid --version
```

`LOOP_FILE` is a YAML loop definition. Relative report paths are written under the working directory.

## What v0.2 Does

- loads and validates loop YAML
- creates local run state
- executes loop steps through a provider interface
- supports a manual/local provider
- runs checks as local shell commands
- optionally asks before running checks
- feeds check failures into the next iteration prompt
- stops when all checks pass
- stops safely at `max_iterations`
- writes markdown and optional JSON reports
- supports dry-run validation and preview output
- exports a machine-readable loop schema description

## Limitations

- no real AI API integrations
- no Codex, Claude Code, or Aider adapters yet
- no workspace mutation tracking
- no built-in git operations
- no parallel checks
- no remote execution or sandboxing
- local check commands run with your shell permissions
- declined checks are treated as failed checks so they cannot create false success

## Roadmap

- real provider adapters behind the existing provider interface
- stronger command safety policies
- checkpoint and resume support
- structured step outputs
- richer failure summaries
- reusable loop templates and more examples
