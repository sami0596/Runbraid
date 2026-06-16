# Architecture

Runbraid v0.4.1 is a small Python CLI package.

## Modules

- `cli.py` parses command-line arguments and starts a run.
- `models.py` contains dataclasses for loop configuration and check results.
- `loader.py` loads and validates YAML loop files.
- `runner.py` owns the iteration flow.
- `state.py` records provider actions, check results, status, and timing.
- `checkpoint.py` writes and loads readable JSON run checkpoints.
- `checks.py` runs local shell commands and captures output.
- `guards.py` enforces safety limits.
- `policy.py` evaluates provider and check command allow/deny policies.
- `reports.py` writes final markdown and JSON reports.
- `schema.py` exports a machine-readable loop schema description.
- `providers/base.py` defines the provider interface.
- `providers/manual.py` implements the local manual provider.
- `providers/command.py` implements the generic local command provider.

## Run Flow

1. The CLI receives a loop YAML path.
2. The loader parses and validates the loop.
3. The runner creates a `RunState` or restores one from a checkpoint.
4. Each iteration sends step prompts to the configured provider.
5. Provider and check commands are evaluated against safety policy before execution.
6. The runner writes a checkpoint after each provider step.
7. The runner executes configured checks and writes another checkpoint.
8. Failed checks are recorded and included in the next iteration prompt.
9. The run stops when all checks pass or `max_iterations` is reached.
10. Markdown and optional JSON reports are written.

Dry-run mode stops after validation and preview output. It does not call providers, run checks, write reports, or write checkpoints.

The `schema` command prints the supported loop-file shape as JSON. It is documentation for tools and users; `loader.py` remains the runtime validator.

## Provider Boundary

Providers receive a `ProviderRequest` and return a `ProviderResult`. The runner does not know whether the provider is manual, local, or backed by an external coding-agent tool. This keeps future Codex, Claude Code, Aider, or other adapters out of the core loop engine.

The command provider uses that same boundary. It receives the rendered prompt, passes it to the configured command through stdin, and returns captured command metadata in `ProviderResult.metadata`.

## Checkpoint Boundary

Checkpoints are runtime state, not loop schema. They include the run id, loop name, loop file path, working directory, provider, current iteration, completed steps, check results, status, timestamps, and failure reason.

Resume validates the checkpoint against the selected loop name and provider before continuing. Completed provider steps and completed check phases are not re-run when the checkpoint contains enough state to continue safely.
