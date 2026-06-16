# Architecture

Runbraid v0.1 is a small Python CLI package.

## Modules

- `cli.py` parses command-line arguments and starts a run.
- `models.py` contains dataclasses for loop configuration and check results.
- `loader.py` loads and validates YAML loop files.
- `runner.py` owns the iteration flow.
- `state.py` records provider actions, check results, status, and timing.
- `checks.py` runs local shell commands and captures output.
- `guards.py` enforces safety limits.
- `reports.py` writes a final markdown report.
- `providers/base.py` defines the provider interface.
- `providers/manual.py` implements the local manual provider.

## Run Flow

1. The CLI receives a loop YAML path.
2. The loader parses and validates the loop.
3. The runner creates a `RunState`.
4. Each iteration sends step prompts to the configured provider.
5. The runner executes configured checks.
6. Failed checks are recorded and included in the next iteration prompt.
7. The run stops when all checks pass or `max_iterations` is reached.
8. A markdown report is written.

## Provider Boundary

Providers receive a `ProviderRequest` and return a `ProviderResult`. The runner does not know whether the provider is manual, local, or backed by an external coding-agent tool. This keeps future Codex, Claude Code, Aider, or other adapters out of the core loop engine.
