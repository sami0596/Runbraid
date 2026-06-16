# Providers

Providers are the boundary between Runbraid and a coding agent.

Runbraid v0.4 ships two providers:

- `manual`: prints the prompt and waits for the user to continue
- `command`: runs a configured local command and sends the rendered prompt through stdin

The command provider is intentionally generic. It can run local tools such as Codex, Claude Code, Aider, scripts, or other CLIs if the loop file configures the right command for the user's machine.

## Interface

A provider receives:

- loop name
- iteration number
- step name
- rendered prompt
- previous check failures

It returns:

- status
- optional message
- optional metadata

Provider results are stored in checkpoints after each completed step. When a run is resumed, Runbraid skips provider steps already recorded for the current iteration.

## Manual Provider

The manual provider is the safest starting point. It prints the prompt that would be sent to an agent and waits for the user to press Enter.

```yaml
provider: manual
```

## Command Provider

The command provider executes a local command and passes the rendered Runbraid prompt through stdin by default.

```yaml
provider: command
provider_config:
  command:
    - python
    - examples/fake_agent.py
  timeout_seconds: 300
```

The provider captures stdout, stderr, exit code, start time, end time, duration, and timeout status. Non-zero exits are recorded as provider failures and stop the run cleanly after writing reports.

Provider command policy is configured under `safety`. For example:

```yaml
safety:
  allowed_provider_commands:
    - python
    - codex
    - aider
  denied_provider_commands:
    - git
    - rm
    - del
    - powershell
```

Policy matching uses the executable name only. Deny rules win over allow rules.

Example commands for real tools are user-adjustable:

```yaml
provider_config:
  command:
    - codex
    - exec
  timeout_seconds: 600
```

Do not assume that example is correct for your installed Codex CLI. Check the command syntax for Codex, Claude Code, Aider, or any other tool before running it.

## Future Providers

The provider interface can support first-class adapters later, such as:

- Codex
- Claude Code
- Aider
- hosted agent services

Those adapters should live behind the provider boundary and avoid leaking vendor-specific behavior into the loop runner.
