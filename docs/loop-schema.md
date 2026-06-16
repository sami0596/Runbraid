# Loop Schema

Loop files are YAML. Run `runbraid schema` to print a machine-readable description of the supported fields.

Runbraid v0.2 supports one provider: `manual`.

## Field Reference

| Field | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- |
| `name` | yes | string | none | Human-readable loop name. |
| `description` | no | string | `""` | Short explanation of what the loop is for. |
| `goal` | yes | string | none | Outcome the loop is trying to reach. |
| `provider` | yes | string | none | Must be `manual` in v0.2. |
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

`retry.on_check_failure`
: Boolean. Defaults to `true`. When true, failed checks feed into the next iteration until `max_iterations`.

`safety.max_prompt_chars`
: Positive integer. Defaults to `12000`.

`safety.max_check_seconds`
: Positive integer. Defaults to `300`.

`safety.confirm_checks`
: Boolean. Defaults to `false`. When true, Runbraid asks before each shell check. Declined checks are recorded as skipped and failed.

`output.report_path`
: Markdown report path. Defaults to `.runbraid/report.md`.

`output.json_report_path`
: Optional JSON report path. Defaults to unset.

## Example

```yaml
name: feature-development
description: Build a feature with a repeatable agent loop.
goal: Implement the requested feature and keep tests passing.
provider: manual
inputs:
  task: Add a --version flag.
steps:
  - name: plan
    prompt: Create a concise implementation plan.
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
