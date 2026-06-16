# Contributing

Thanks for helping improve Runbraid.

## Development Setup

```bash
python -m pip install -e ".[dev]"
```

## Run Tests

```bash
python -m pytest -q
```

## Try Examples

Preview without running providers or checks:

```bash
runbraid run ./examples/loops/feature.yaml --dry-run
runbraid run ./examples/loops/safe-command-provider.yaml --dry-run
```

Run the safe local command-provider example:

```bash
runbraid run ./examples/loops/safe-command-provider.yaml
```

## Generated Files

Runbraid writes reports and checkpoints under `.runbraid/` by default. Do not commit generated `.runbraid` artifacts, pytest caches, bytecode caches, or local virtual environments.

## Style

- Keep functions small and typed.
- Prefer clear names over long comments.
- Avoid fake integrations.
- Keep examples safe and runnable without external AI tools.
