# Loop Schema

Loop files are YAML.

## Fields

`name`
: Human-readable loop name. Required.

`description`
: Short explanation of what the loop is for.

`goal`
: The outcome the loop is trying to reach. Required.

`provider`
: Provider name. v0.1 supports `manual`. Required.

`inputs`
: Free-form mapping passed into prompts. Common keys are `task`, `context`, and `constraints`.

`steps`
: Ordered list of step prompts. Each step needs `name` and `prompt`. Required.

`checks`
: Local shell commands to run after each iteration. Each check needs `name` and `command`.

`retry`
: Retry behavior. v0.1 supports `on_check_failure`.

`exit`
: Exit labels. v0.1 supports `success: all_checks_pass` and `failure: max_iterations`.

`max_iterations`
: Maximum loop iterations before safe stop. Required.

`safety`
: Safety limits. v0.1 supports `max_prompt_chars` and `max_check_seconds`.

`output`
: Report settings. v0.1 supports `report_path`.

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
output:
  report_path: .runbraid/reports/feature.md
```
