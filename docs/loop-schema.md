# Loop Schema

Loop files are YAML. Run `runbraid schema` to print a machine-readable description of the supported fields.

Runbraid v0.4.1 supports `manual` and `command`.

Checkpoint paths are CLI/runtime options, not loop YAML fields. Use `--checkpoint-path`, `--resume`, or `--no-checkpoint` when invoking `runbraid run`.

## Field Reference

| Field | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- |
| `name` | yes | string | none | Human-readable loop name. |
| `description` | no | string | `""` | Short explanation of what the loop is for. |
| `goal` | yes | string | none | Outcome the loop is trying to reach. |
| `provider` | yes | string | none | `manual` or `command`. |
| `provider_config` | required for `command` | mapping | `{}` | Provider-specific settings. |
| `inputs` | no | mapping | `{}` | Free-form values rendered into prompts. |
| `steps` | yes | list | none | Ordered provider prompt steps. Must contain at least one item. |
| `checks` | no | list | `[]` | Shell commands run after each iteration. |
| `retry` | no | mapping | `on_check_failure: true` | Retry behavior after failed checks. |
| `exit` | no | mapping | `success: all_checks_pass`, `failure: max_iterations` | Exit condition labels. |
| `max_iterations` | yes | integer | none | Positive maximum loop iteration count. |
| `safety` | no | mapping | see below | Prompt, check, and confirmation limits. |
| `output` | no | mapping | see below | Report output paths. |

## Nested Fields

`steps[]`
: Each step requires `name` and `prompt`.

`checks[]`
: Each check requires `name` and `command`.

`provider_config.command`
: Required for `provider: command`. Non-empty list of strings. Runbraid executes this argv list and passes the rendered prompt through stdin.

`provider_config.timeout_seconds`
: Positive integer. Defaults to `300`.

`retry.on_check_failure`
: Boolean. Defaults to `true`. When true, failed checks feed into the next iteration until `max_iterations`.

`safety.max_prompt_chars`
: Positive integer. Defaults to `12000`.

`safety.max_check_seconds`
: Positive integer. Defaults to `300`.

`safety.confirm_checks`
: Boolean. Defaults to `false`. When true, Runbraid asks before each shell check. Declined checks are recorded as skipped and failed.

`safety.confirm_provider`
: Boolean. Defaults to `false`. When true, Runbraid asks before running a provider command.

`safety.allowed_provider_commands`
: Optional list of provider command executables that may run.

`safety.denied_provider_commands`
: Optional list of provider command executables that must never run.

`safety.allowed_check_commands`
: Optional list of check command executables that may run.

`safety.denied_check_commands`
: Optional list of check command executables that must never run.

`output.report_path`
: Markdown report path. Defaults to `.runbraid/report.md`.

`output.json_report_path`
: Optional JSON report path. Defaults to unset.

## Example

```yaml
name: command-provider-demo
description: Run a local command provider using the safe fake agent.
goal: Demonstrate passing a Runbraid prompt to a local agent-like command.
provider: command
provider_config:
  command:
    - python
    - examples/fake_agent.py
  timeout_seconds: 300
inputs:
  task: Show how a local coding-agent command receives a rendered prompt.
steps:
  - name: agent
    prompt: Read the task and explain what you would do next.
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
