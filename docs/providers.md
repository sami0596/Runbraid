# Providers

Providers are the boundary between Runbraid and a coding agent.

Runbraid v0.1 ships only one provider:

- `manual`: prints the prompt and waits for the user to continue

This is intentional. v0.1 should prove the loop engine without pretending to integrate with tools it does not actually call.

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

## Future Providers

The provider interface is meant to support real adapters later, such as:

- Codex
- Claude Code
- Aider
- local scripts
- hosted agent services

Those adapters should live behind the provider boundary and avoid leaking vendor-specific behavior into the loop runner.
