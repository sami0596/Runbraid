# Safety

Runbraid runs local commands. Treat loop files as executable workflow definitions.

## v0.1 Limits

`max_iterations`
: Prevents unbounded retry loops.

`max_prompt_chars`
: Prevents oversized prompts from being sent to providers.

`max_check_seconds`
: Limits each local check command.

## Local Command Risk

Checks run through the local shell in the selected working directory. Do not run loops you do not trust. Review check commands before running them.

## Future Safety Work

- allowlisted commands
- workspace change summaries
- dry-run mode
- stronger report metadata
- optional sandbox execution
- explicit confirmation for risky commands
