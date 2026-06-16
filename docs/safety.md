# Safety

Runbraid runs local commands. Treat loop files as executable workflow definitions.

## v0.2 Safety Controls

`max_iterations`
: Prevents unbounded retry loops.

`max_prompt_chars`
: Prevents oversized prompts from being sent to providers.

`max_check_seconds`
: Limits each local check command.

`confirm_checks`
: When true, asks before each shell check. If a check is declined, Runbraid records it as skipped and failed.

## Local Command Risk

Checks run through the local shell in the selected working directory. Do not run loops you do not trust. Review check commands before running them.

## Future Safety Work

- allowlisted commands
- workspace change summaries
- stronger report metadata
- optional sandbox execution
- explicit confirmation for risky commands
