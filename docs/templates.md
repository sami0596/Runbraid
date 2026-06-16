# Templates

Runbraid loops are small enough to copy and adapt. Start with the closest pattern, then tune prompts, checks, and iteration limits for the project.

## Feature Loop

Use for adding new behavior. Common steps are `plan`, `implement`, and `review`. Keep checks broad enough to catch regressions, usually tests plus lint or build when available.

## Bugfix Loop

Use for reproducing and fixing a reported issue. Common steps are `reproduce`, `fix`, and `verify`. The best bugfix loops include a focused regression check before the fix.

## Test-Writer Loop

Use when the next useful change is better test coverage. Common steps are `understand`, `write-test`, and `review-test`. This loop should help capture expected behavior before production code changes.

## Refactor Loop

Use for structure changes where behavior should stay the same. Common steps are `scope`, `refactor`, and `review`. Keep `max_iterations` low and rely on existing checks.

## Docs Loop

Use for documentation improvements. Common steps are `outline`, `write`, and `verify`. Checks can include link checks, docs builds, or a simple project test command if docs are close to code.

## Template Guidance

- Use one clear goal.
- Keep step prompts reusable.
- Prefer checks that already exist in the project.
- Set `max_iterations` low at first.
- Add `json_report_path` when another tool will consume results.
- Set `safety.confirm_checks: true` for loops with commands a user should approve every time.
