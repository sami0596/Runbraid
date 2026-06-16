# Architecture

Runbraid v0.3.1 is a small Python CLI package.

## Modules

- `cli.py` parses command-line arguments and starts a run.
- `models.py` contains dataclasses for loop configuration and check results.
- `loader.py` loads and validates YAML loop files.
- `runner.py` owns the iteration flow.
- `state.py` records provider actions, check results, status, and timing.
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
3. The runner creates a `RunState`.
4. Each iteration sends step prompts to the configured provider.
5. Provider and check commands are evaluated against safety policy before execution.
6. The runner executes configured checks.
7. Failed checks are recorded and included in the next iteration prompt.
8. The run stops when all checks pass or `max_iterations` is reached.
9. Markdown and optional JSON reports are written.

Dry-run mode stops after validation and preview output. It does not call providers, run checks, or write reports.

The `schema` command prints the supported loop-file shape as JSON. It is documentation for tools and users; `loader.py` remains the runtime validator.

## Provider Boundary

Providers receive a `ProviderRequest` and return a `ProviderResult`. The runner does not know whether the provider is manual, local, or backed by an external coding-agent tool. This keeps future Codex, Claude Code, Aider, or other adapters out of the core loop engine.

The command provider uses that same boundary. It receives the rendered prompt, passes it to the configured command through stdin, and returns captured command metadata in `ProviderResult.metadata`.
