# Checkpoints

Runbraid writes checkpoint JSON during normal runs so a stopped loop can continue without repeating completed provider steps or check phases.

## Default Behavior

```bash
runbraid run ./examples/loops/feature.yaml
```

By default, checkpoints are written under:

```text
.runbraid/checkpoints/
```

Each checkpoint includes:

- run id
- loop name
- loop file path
- working directory
- provider
- current iteration
- completed provider steps
- check results
- status
- started and updated timestamps
- failure reason, if any

## Resume

```bash
runbraid run ./examples/loops/feature.yaml --resume .runbraid/checkpoints/some-run.json
```

Resume validates that the checkpoint loop name and provider match the selected loop file. If they do not match, Runbraid stops with a clear error.

## Custom Path

```bash
runbraid run ./examples/loops/feature.yaml --checkpoint-path .runbraid/checkpoints/feature-run.json
```

Use a custom path when you want a predictable checkpoint filename.

## Disable Checkpoints

```bash
runbraid run ./examples/loops/feature.yaml --no-checkpoint
```

Dry-run mode never writes checkpoints.
