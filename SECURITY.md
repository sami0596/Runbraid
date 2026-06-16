# Security

Runbraid executes local commands from loop files. Treat loop YAML as executable workflow configuration.

Before running a loop:

- Review `provider`, `provider_config.command`, and `checks`.
- Prefer `--dry-run` first.
- Use `safety.allowed_provider_commands` and `safety.allowed_check_commands`.
- Use deny lists for commands that should never run.
- Remember that Runbraid does not sandbox commands.

Runbraid never runs `git commit` automatically.

## Reporting Issues

For now, report security concerns through a private maintainer channel if one is available. If not, open a GitHub issue with minimal public detail and ask for a private contact path.
