# Runbraid

![Version](https://img.shields.io/badge/version-0.3.1-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

**Stop prompting coding agents manually. Start designing loops that prompt them.**

Runbraid is a CLI-first loop engine for coding agents. You define a repeatable loop once; Runbraid renders prompts, calls a provider, runs checks, feeds failures back into the next iteration, and writes reports.

Runbraid is not another coding agent. It is the local workflow layer around coding agents.

```text
loop.yaml -> Runbraid -> provider -> checks -> retry or report
```

## What It Does

- loads and validates loop YAML
- renders step prompts with task input and prior failures
- runs either the `manual` provider or a configured local `command` provider
- sends command-provider prompts through stdin by default
- runs local checks such as tests, lint, or build commands
- supports allow/deny command policies for providers and checks
- writes markdown and optional JSON reports
- supports dry-run previews and schema export

## Current Status

Runbraid v0.3.1 is local-first. It ships:

- `manual`: prints prompts and waits for you to continue
- `command`: runs a configured local command, such as a coding-agent CLI

There are no hardcoded Codex, Claude Code, or Aider integrations yet. The command provider is the first real provider step and is intentionally generic. Users should adjust command examples for the tools installed on their machine.

## Who This Is For

Runbraid is for developers who already use coding agents and want repeatable workflows instead of one-off prompt sessions. It is also useful for teams experimenting with shared loops for feature work, bugfixes, tests, refactors, and docs.

## Install

From this repository:

```bash
python -m pip install -e ".[dev]"
```

Runtime only:

```bash
python -m pip install -e .
```

## Quickstart

Preview a loop without running a provider or checks:

```bash
runbraid run ./examples/loops/feature.yaml --dry-run
```

Run the manual provider loop:

```bash
runbraid run ./examples/loops/feature.yaml
```

Run the command-provider demo:

```bash
runbraid run ./examples/loops/command-provider.yaml
```

Preview the safety-hardened command-provider demo:

```bash
runbraid run ./examples/loops/safe-command-provider.yaml --dry-run
```

Print the supported loop schema description:

```bash
runbraid schema
```

## Compact Example

```yaml
name: command-provider-demo
goal: Demonstrate a local coding-agent command.
provider: command
provider_config:
  command:
    - python
    - examples/fake_agent.py
  timeout_seconds: 300
steps:
  - name: agent
    prompt: Read the task and explain what you would do next.
checks:
  - name: tests
    command: python -m pytest -q
max_iterations: 1
safety:
  confirm_provider: false
  confirm_checks: false
  allowed_provider_commands:
    - python
  denied_provider_commands:
    - git
    - rm
    - del
    - powershell
  allowed_check_commands:
    - python
  denied_check_commands:
    - git
    - rm
    - del
    - powershell
output:
  report_path: .runbraid/reports/command-provider.md
  json_report_path: .runbraid/reports/command-provider.json
```

For a real local agent CLI, adjust the command for your installation:

```yaml
provider: command
provider_config:
  command:
    - codex
    - exec
  timeout_seconds: 600
```

That example is illustrative. Confirm the correct CLI syntax for your installed tool before running it.

## CLI Usage

```bash
runbraid run LOOP_FILE [--task TEXT] [--input-file PATH] [--cwd PATH]
runbraid run LOOP_FILE --dry-run
runbraid schema
runbraid --version
```

Relative report paths are written under the selected working directory.

## Safety Notes

The command provider is powerful and risky: it runs local commands with your user permissions and passes the rendered prompt through stdin. Review loop files before running them.

Use `safety.confirm_provider: true` to ask before running a provider command. Use `safety.confirm_checks: true` to ask before each shell check. Runbraid does not sandbox commands and never auto-commits changes.

Use allow/deny policies to make command execution explicit. Deny rules win over allow rules, and matching is based on the executable name only:

```yaml
safety:
  allowed_provider_commands: [python, codex, aider]
  denied_provider_commands: [git, rm, del, powershell]
  allowed_check_commands: [python, pytest, npm]
  denied_check_commands: [git, rm, del, powershell]
```

Dry-run shows whether provider and check commands pass policy and warns when no allow/deny policy is configured.

## Roadmap

- checkpoint and resume support
- structured step outputs
- richer failure summaries
- optional first-class adapters once the generic provider boundary has proven stable
- more reusable loop templates and examples
