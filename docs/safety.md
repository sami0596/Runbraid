# Safety

Runbraid runs local commands. Treat loop files as executable workflow definitions.

## v0.4.1 Safety Controls

`max_iterations`
: Prevents unbounded retry loops.

`max_prompt_chars`
: Prevents oversized prompts from being sent to providers.

`max_check_seconds`
: Limits each local check command.

`confirm_checks`
: When true, asks before each shell check. If a check is declined, Runbraid records it as skipped and failed.

`confirm_provider`
: When true, asks before running a provider command. This is separate from check confirmation.

`allowed_provider_commands`
: Optional list of provider command executables that may run.

`denied_provider_commands`
: Optional list of provider command executables that must never run.

`allowed_check_commands`
: Optional list of check command executables that may run.

`denied_check_commands`
: Optional list of check command executables that must never run.

## Policy Behavior

If an allowed list is configured, only commands whose executable matches that list may run. If a denied list is configured, matching commands are blocked. Deny rules win over allow rules.

Runbraid matches only the executable, not the full command. It normalizes common executable shapes so `python`, `python.exe`, `/usr/bin/python`, and `C:\Tools\Python\python.exe` are treated as `python`.

No commands are blocked by default. Dry-run warns when command execution has no allow/deny policy.

## Checkpoint And Resume Safety

Normal runs write checkpoint JSON under `.runbraid/checkpoints/`. Checkpoints are intended to be readable so you can inspect what Runbraid believes has already happened.

Resume validates the checkpoint loop name and provider against the selected loop file. If they do not match, Runbraid stops with a clear error instead of continuing from the wrong state.

## Local Command Risk

Checks run through the local shell in the selected working directory. The command provider runs local commands directly and passes prompts through stdin. Do not run loops you do not trust. Review provider commands, check commands, and policies before running them.

The command provider can invoke powerful tools such as coding-agent CLIs. Those tools may edit files, run commands, or consume credentials depending on their own behavior. Runbraid does not sandbox provider commands and does not run `git commit`.

## Future Safety Work

- workspace change summaries
- stronger report metadata
- optional sandbox execution
- explicit confirmation for risky commands
